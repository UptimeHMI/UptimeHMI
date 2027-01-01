import copy
import json

import httpx
import pytest

from station.alarms import notify
from station.alarms.notify import (
    DEFAULT_SETTINGS,
    REPEAT_MS,
    Notifier,
    parse_settings,
    public,
    render,
)
from station.core import wire
from station.runtime.app import create_station_app
from station.server.config import accounts_from
from station.storage.journal import Journal
from tests.station.conftest import cookie_of, password_in, serve, wait_for

PUMP = {
    "id": "pump-on",
    "label": "Pump running",
    "tag": "pump",
    "severity": "critical",
    "enabled": True,
    "kind": "state",
    "state": True,
    "notify": True,
}
SETTINGS = {
    "minSeverity": "warning",
    "onClear": False,
    "email": {
        "enabled": True,
        "host": "smtp.example.com",
        "port": 587,
        "security": "starttls",
        "username": "hmi",
        "from": "hmi@example.com",
        "to": ["ops@example.com", "lead@example.com"],
        "password": "secret-pass",
    },
    "webhook": {
        "enabled": True,
        "urls": ["https://hooks.example.com/services/T0/B0/XYZ"],
        "template": '{"text": "{{text}}", "extra": ["{{severity}}", 1]}',
    },
}


class Clock:
    def __init__(self) -> None:
        self.at = wire.now()

    def __call__(self) -> int:
        return self.at


class Fakes:
    def __init__(self) -> None:
        self.mails: list = []
        self.posts: list = []
        self.fail_post = False

    def mail(self, email, subject, text) -> None:
        self.mails.append((email["to"], subject, text))

    def post(self, url, payload) -> None:
        if self.fail_post:
            request = httpx.Request("POST", url)
            raise httpx.HTTPStatusError(
                "bad", request=request, response=httpx.Response(404, request=request)
            )
        self.posts.append((url, payload))


@pytest.fixture
def rig():
    clock, fakes = Clock(), Fakes()
    journal = Journal(":memory:", clock=clock)
    notifier = Notifier(journal, lambda: "Skid", clock, fakes.mail, fakes.post)
    journal.on_alarm = notifier.alarm
    yield journal, notifier, clock, fakes
    journal.close()


def test_settings_validate_keep_the_stored_password_and_never_return_it():
    stored = copy.deepcopy(DEFAULT_SETTINGS)
    browser = {**SETTINGS, "email": {k: v for k, v in SETTINGS["email"].items() if k != "password"}}
    assert (
        parse_settings(browser, {**stored, "email": {**stored["email"], "password": "kept"}})[
            "email"
        ]["password"]
        == "kept"
    )
    parsed = parse_settings(SETTINGS, stored)
    assert parsed == SETTINGS
    shown = public(parsed)
    assert "password" not in shown["email"] and shown["email"]["passwordSet"] is True
    assert "secret-pass" not in json.dumps(shown)
    assert parse_settings(DEFAULT_SETTINGS, stored) == DEFAULT_SETTINGS
    email, hook = SETTINGS["email"], SETTINGS["webhook"]
    for invalid, message in (
        ({"minSeverity": "debug"}, "minimum severity"),
        ({"email": {**email, "port": 0}}, "port"),
        ({"email": {**email, "security": "ssl"}}, "security"),
        ({"email": {**email, "to": ["not-an-address"]}}, "email addresses"),
        ({"email": {**email, "to": ["user@localhost"]}}, "email addresses"),
        ({"email": {**email, "to": ["a@b.co\r\nBcc: x@y.z"]}}, "email addresses"),
        ({"email": {**email, "to": []}}, "recipient"),
        ({"email": {**email, "to": ["a@b.co"] * 17}}, "16"),
        ({"email": {**email, "host": ""}}, "SMTP host"),
        ({"webhook": {**hook, "urls": ["ftp://x.example"]}}, "http"),
        ({"webhook": {**hook, "urls": ["https://"]}}, "http"),
        ({"webhook": {**hook, "urls": []}}, "webhook URL"),
        ({"webhook": {**hook, "template": "{nope"}}, "JSON"),
        ({"webhook": {**hook, "template": "3"}}, "JSON"),
        ({"onClear": "yes"}, "Invalid notification"),
        ({"email": None}, "Expected"),
    ):
        with pytest.raises(ValueError, match=message):
            parse_settings({**SETTINGS, **invalid}, stored)


def test_templates_fill_placeholders_with_json_escaped_values():
    fields = {"text": 'Tank "A" high', "severity": "critical"}
    assert render("", fields) == {"text": 'Tank "A" high'}
    assert render(SETTINGS["webhook"]["template"], fields) == {
        "text": 'Tank "A" high',
        "extra": ["critical", 1],
    }
    assert render('{"x": "{{unknown}}"}', fields) == {"x": "{{unknown}}"}


def test_raises_notify_off_thread_filtered_rate_limited_and_logged(rig):
    journal, notifier, clock, fakes = rig
    journal.save(notify.SETTINGS_KEY, SETTINGS)
    quiet = {**PUMP, "id": "quiet", "notify": False}
    info = {**PUMP, "id": "info", "severity": "info"}
    rules = [PUMP, quiet, info]

    def cycle(minutes=0):
        clock.at += minutes * 60_000
        journal.sample({"pump": True}, rules)
        journal.sample({"pump": False}, rules)

    cycle()
    wait_for(lambda: assert_count(fakes, 1))
    [(to, subject, text)] = fakes.mails
    assert (
        to == SETTINGS["email"]["to"]
        and "Pump running" in subject
        and "CRITICAL alarm raised" in text
    )
    url, payload = fakes.posts[0]
    assert url == SETTINGS["webhook"]["urls"][0] and payload["extra"] == ["critical", 1]
    cycle(1)
    cycle(REPEAT_MS // 60_000 - 2)
    fakes.fail_post = True
    cycle(2)
    wait_for(lambda: assert_count(fakes, 2))
    wait_for(lambda: assert_drained(notifier, journal, 4))
    entries = journal.entries()
    sent = [e for e in entries if e["action"] == "Alarm notification sent"]
    failed = [e for e in entries if e["action"] == "Alarm notification failed"]
    assert len(sent) == 3 and len(failed) == 1
    assert failed[0]["detail"].endswith("webhook hooks.example.com · HTTP 404")
    assert all("XYZ" not in e["detail"] and "secret-pass" not in e["detail"] for e in entries)

    journal.save(notify.SETTINGS_KEY, {**SETTINGS, "onClear": True, "minSeverity": "info"})
    fakes.fail_post = False
    cycle(10)
    wait_for(lambda: assert_count(fakes, 6))
    assert sum("alarm cleared" in text for _, _, text in fakes.mails) == 2


def assert_count(fakes, mails):
    assert len(fakes.mails) == mails


def assert_drained(notifier, journal, count):
    notifier.drain()
    assert (
        len([e for e in journal.entries() if e["action"].startswith("Alarm notification")]) == count
    )


def test_notify_endpoints_are_admin_only_and_test_sends_through_both_channels(tmp_path):
    listed = (
        '{"root": {"role": "admin", "password": "example-admin-password"},'
        ' "eng": {"role": "engineer", "password": "example-engineer-only"}}'
    )
    accounts = accounts_from(listed)
    app = create_station_app(":memory:", accounts=accounts)
    runtime = app.state.runtime
    fakes = Fakes()
    runtime.station.notifier.mail, runtime.station.notifier.post = fakes.mail, fakes.post
    with serve(app) as host:

        def login(name):
            return cookie_of(
                host.post("/api/login", {"name": name, "password": password_in(listed, name)})
            )

        root, eng = login("root"), login("eng")
        assert host.get("/api/notify", eng).status_code == 403
        assert host.post("/api/notify", SETTINGS, eng).status_code == 403
        assert host.post("/api/notify/test", {}, eng).status_code == 403
        assert host.get("/api/notify", root).json() == public(DEFAULT_SETTINGS)
        assert host.post("/api/notify/test", {}, root).status_code == 400
        assert host.post("/api/notify", {**SETTINGS, "minSeverity": "x"}, root).status_code == 400
        saved = host.post("/api/notify", SETTINGS, root)
        assert saved.status_code == 200 and saved.json() == public(SETTINGS)
        assert "secret-pass" not in host.get("/api/notify", root).text
        tested = host.post("/api/notify/test", {}, root).json()
        assert [r["error"] for r in tested] == [None, None]
        assert len(fakes.mails) == 1 and "Test notification sent by root" in fakes.mails[0][2]
        actions = [e["action"] for e in runtime.journal.entries()]
        assert (
            "Changed notification settings" in actions
            and actions.count("Test notification sent") == 2
        )
