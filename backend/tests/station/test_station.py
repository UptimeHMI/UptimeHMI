import asyncio
import copy
import json
import socket
from urllib.parse import urlparse

import pytest

from station.core.wire import SAVE_LIMIT
from station.runtime.app import Panel, create_station_app
from station.runtime.station import Station
from station.server.config import accounts_from
from station.widgets.screens import DEFAULT_STYLE
from tests.station.conftest import ENGINEER, OPERATOR, VIEWER, cookie_of, password_in, serve


@pytest.fixture
def station():
    instance = Station(":memory:")
    yield instance
    instance.journal.close()


def test_project_changes_are_permission_checked_validated_and_revision_guarded(station):
    revision, project = station.config["revision"], station.project
    publish = {"kind": "save", "revision": revision, "project": project}
    with pytest.raises(ValueError, match="Engineer"):
        station.command(OPERATOR, publish)
    with pytest.raises(ValueError, match="between"):
        station.command(
            ENGINEER,
            {
                **publish,
                "project": {**project, "recipes": [{"name": "bad", "speed": -1, "target": 40}]},
            },
        )
    station.command(ENGINEER, publish)
    with pytest.raises(ValueError, match="changed"):
        station.command(ENGINEER, publish)
    with pytest.raises(ValueError, match="changed"):
        station.command(OPERATOR, {"kind": "start", "revision": revision})
    with pytest.raises(ValueError, match="read-only"):
        station.command(OPERATOR, {"kind": "write", "id": "level", "expected": 65, "value": 80})


def test_alarm_ack_is_attributed_to_the_signed_in_operator_once_even_while_a_sequence_runs(station):
    station.skid.values["level"] = 95
    station.journal.sample(station.skid.values, station.project["alarms"])
    alarm = next(a for a in station.journal.alarms() if a["clearedAt"] is None)
    station.command(OPERATOR, {"kind": "start", "revision": station.config["revision"]})
    with pytest.raises(ValueError, match="Read-only"):
        station.command(VIEWER, {"kind": "ack", "id": alarm["id"]})
    station.command(OPERATOR, {"kind": "ack", "id": alarm["id"]})
    with pytest.raises(ValueError, match=f"already acknowledged by {OPERATOR['name']}"):
        station.command(ENGINEER, {"kind": "ack", "id": alarm["id"]})
    acked = next(a for a in station.journal.alarms() if a["id"] == alarm["id"])
    assert acked["ackBy"] == OPERATOR["name"] and acked["ackAt"] is not None
    acks = [e for e in station.journal.entries() if e["action"] == "Acknowledge alarm"]
    assert [e["actor"] for e in acks] == [OPERATOR["name"]]
    assert acks[0]["at"] >= acked["ackAt"]
    assert f"(#{alarm['id']})" in acks[0]["detail"]


def test_rinse_runs_without_panels_writes_cannot_race_it_and_stop_resets_outputs(station):
    revision = station.config["revision"]
    station.command(OPERATOR, {"kind": "start", "revision": revision})
    with pytest.raises(ValueError, match="Stop"):
        station.command(ENGINEER, {"kind": "apply", "index": 1, "revision": revision})
    with pytest.raises(ValueError, match="Stop"):
        station.command(ENGINEER, {"kind": "write", "id": "pump", "value": False, "expected": True})
    for _ in range(150):
        station.tick()
    assert station.runner.state["status"] == "completed"
    assert station.skid.values["level"] == 68
    assert len([e for e in station.journal.entries() if e["detail"] == "drain → true"]) == 2
    station.command(OPERATOR, {"kind": "start", "revision": revision})
    station.command(OPERATOR, {"kind": "stop"})
    station.tick()
    assert station.skid.values["pump"] is False
    assert station.skid.values["drain"] is False


def test_designer_edits_survive_restart_reject_stale_saves_and_stay_isolated(tmp_path):
    path = str(tmp_path / "one.sqlite")
    first = Station(path)
    engineer = {"role": "engineer", "name": "Designer", "local": True}
    revision, project = first.config["revision"], first.project
    page = copy.deepcopy(project["layout"]["pages"][0])
    page["id"], page["name"] = "copy", "Copy"
    for index, widget in enumerate(page["widgets"]):
        widget["id"] = f"copy-{index}"
    page["widgets"].insert(
        1,
        {
            "id": "plot",
            "kind": "trend",
            "tag": "level",
            "label": "Level",
            "layer": "process",
            "x": 20,
            "y": 580,
            "w": 820,
            "h": 200,
            "minutes": 5,
            "style": dict(DEFAULT_STYLE),
        },
    )
    layout = {**project["layout"], "pages": [page, *project["layout"]["pages"]]}
    try:
        first.command(
            engineer,
            {"kind": "save", "revision": revision, "project": {**project, "layout": layout}},
        )
        with pytest.raises(ValueError, match="changed"):
            first.command(engineer, {"kind": "save", "revision": revision, "project": project})
    finally:
        first.journal.close()
    reopened = Station(path)
    second = Station(str(tmp_path / "two.sqlite"))
    try:
        assert reopened.project == {**project, "layout": layout}
        assert second.project == project
    finally:
        reopened.journal.close()
        second.journal.close()


def test_two_clients_share_readings_and_writes_and_only_authorized_users_write():
    listed = (
        '{"watch": {"role": "viewer", "password": "example-viewer-only"},'
        ' "change": {"role": "operator", "password": "example-operator-only"}}'
    )
    accounts = accounts_from(listed)
    with serve(create_station_app(":memory:", accounts=accounts)) as host:

        def connect(name):
            login = host.post("/api/login", {"name": name, "password": password_in(listed, name)})
            assert login.status_code == 200
            cookie = cookie_of(login)
            return cookie, host.events("/api/stream", cookie)

        a_cookie, a = connect("watch")
        b_cookie, b = connect("change")
        revision = a.read("config")["revision"]
        assert revision == b.read("config")["revision"]
        for cookie in (a_cookie, b_cookie):
            for path in ("endpoints", "browse?node=i%3D85"):
                assert host.get(f"/api/opc/{path}", cookie).status_code == 403
            assert (
                host.post(
                    "/api/command", {"kind": "opc", "revision": revision, "connect": False}, cookie
                ).status_code
                == 400
            )
        command = {"kind": "write", "id": "speed", "expected": 70, "value": 44}
        assert host.post("/api/command", command, a_cookie).status_code == 400
        assert host.post("/api/command", command, b_cookie).status_code == 200
        for client in (a, b):
            feed = client.read("feed", lambda frame: frame["values"]["speed"] == 44)
            assert feed["clients"] == 2
            assert feed["opc"]["state"] == "off"
        assert host.post("/api/command", command, b_cookie).status_code == 400
        host.post("/api/logout", {}, b_cookie)
        assert host.post("/api/command", command, b_cookie).status_code == 401
        a.close()
        b.close()


def test_a_scoped_panel_gets_its_tags_once_then_only_changes():
    panel = Panel(lambda: True)
    frames = []

    def feed(values):
        frame = panel.scoped_feed(
            {"at": 1, "values": values, "clients": 1, "quality": {}}, panel.scope
        )
        frames.append(json.loads(frame.split("data: ", 1)[1]))
        return frames[-1]

    panel.narrow(frozenset({"a", "b", "c"}))
    assert feed({"a": 1, "b": True, "z": 9}) == {
        "at": 1,
        "values": {"a": 1, "b": True},
        "clients": 1,
        "quality": {},
    }
    assert feed({"a": 1, "b": True, "z": 10})["values"] == {}
    assert feed({"a": 2, "b": True}) == {
        "at": 1,
        "values": {"a": 2},
        "clients": 1,
        "quality": {},
        "delta": True,
    }
    assert feed({"a": 2, "c": 0})["values"] == {"b": None, "c": 0}
    assert feed({"a": True, "c": 0})["values"] == {"a": True}
    panel.narrow(frozenset({"z"}))
    assert feed({"a": True, "z": 11}) == {"at": 1, "values": {"z": 11}, "clients": 1, "quality": {}}


def test_panels_scope_their_stream_and_unscoped_panels_still_get_everything():
    listed = (
        '{"watch": {"role": "viewer", "password": "example-viewer-only"},'
        ' "change": {"role": "operator", "password": "example-operator-only"}}'
    )
    accounts = accounts_from(listed)
    with serve(create_station_app(":memory:", accounts=accounts)) as host:

        def connect(name):
            login = host.post("/api/login", {"name": name, "password": password_in(listed, name)})
            cookie = cookie_of(login)
            stream = host.events("/api/stream", cookie)
            return cookie, stream, stream.read("stream")["id"]

        a_cookie, a, a_id = connect("watch")
        b_cookie, b, _ = connect("change")

        def scope(body, cookie=a_cookie):
            return host.post("/api/stream/scope", body, cookie)

        assert scope({"stream": "nope", "tags": ["flow"]}).status_code == 400
        assert scope({"stream": a_id, "tags": ["flow"]}, b_cookie).status_code == 400
        assert scope({"stream": a_id, "tags": "flow"}).status_code == 400
        assert scope({"stream": a_id, "tags": [""]}).status_code == 400
        assert scope({"stream": a_id, "tags": ["flow", "pump", "calc_missing"]}).status_code == 200

        first = a.read("feed", lambda f: "delta" not in f and set(f["values"]) == {"flow", "pump"})
        assert (
            first["values"]["pump"] is True
            and first["opc"]["state"] == "off"
            and first["clients"] == 2
        )
        for _ in range(3):
            later = a.read("feed")
            assert later["delta"] is True
            assert set(later["values"]) <= {"flow"}
        full = b.read("feed")
        assert "delta" not in full and {"flow", "pump", "level", "speed"} <= set(full["values"])
        assert (
            full["quality"]["level"]["good"] is True
            and full["quality"]["level"]["status"] == "Good"
        )
        assert isinstance(full["quality"]["level"]["sourceAt"], int)
        history = host.get("/api/history", a_cookie).json()
        assert history[-1]["quality"]["level"]["good"] is True

        command = {"kind": "write", "id": "pump", "expected": True, "value": False}
        assert host.post("/api/command", command, b_cookie).status_code == 200
        changed = a.read("feed", lambda f: "pump" in f["values"])
        assert changed["delta"] is True and changed["values"]["pump"] is False

        assert scope({"stream": a_id, "tags": None}).status_code == 200
        everything = a.read("feed", lambda f: "level" in f["values"])
        assert "delta" not in everything and everything["values"]["pump"] is False
        a.close()
        b.close()


def test_network_guards_login_lockout_and_security_headers():
    accounts = accounts_from('{"op": {"role": "operator", "password": "example-operator-only"}}')
    with serve(create_station_app(":memory:", accounts=accounts)) as host:
        me = host.get("/api/me")
        assert me.status_code == 401
        assert me.json() == "Sign in required"
        assert me.headers["cache-control"] == "no-store"
        assert me.headers["x-content-type-options"] == "nosniff"
        assert "frame-ancestors 'none'" in me.headers["content-security-policy"]
        assert host.get("/api/me", host="evil.example").status_code == 403
        assert host.get("/api/me", **{"sec-fetch-site": "cross-site"}).status_code == 403
        assert host.post("/api/login", {}, origin="http://localhost:1").status_code == 403
        wrong = host.http.post(
            "/api/login",
            content='{"name":"op"}',
            headers={"origin": host.origin, "content-type": "text/plain"},
        )
        assert wrong.json() == "Expected same-origin JSON"
        assert host.post("/api/login", {"name": "op", "password": "nope"}).status_code == 401
        assert (
            host.post("/api/login", {"name": "op", "password": "example-operator-only"}).status_code
            == 429
        )
        bad = host.http.post(
            "/api/login",
            content="{",
            headers={"origin": host.origin, "content-type": "application/json"},
        )
        assert bad.status_code == 400
        assert host.get("/api/unknown").json() == "Not found"
        assert host.get("/api/history?end=abc", cookie="").status_code == 401


def test_websocket_live_feed_sends_scoped_values_and_sse_still_works():
    import websockets

    with serve(create_station_app(":memory:")) as host:
        feed = host.events("/api/stream")
        first = feed.read("feed")
        assert "level" in first["values"]

        async def talk():
            uri = host.origin.replace("http", "ws") + "/api/live"
            async with websockets.connect(uri) as socket:
                hello = json.loads(await socket.recv())
                assert hello["event"] == "stream"
                await socket.send(json.dumps({"kind": "scope", "tags": ["level"]}))
                for _ in range(30):
                    message = json.loads(await asyncio.wait_for(socket.recv(), 2))
                    values = message["data"].get("values", {}) if message["event"] == "feed" else {}
                    if (
                        message["event"] == "feed"
                        and set(values) <= {"level"}
                        and ("level" in values or message["data"].get("delta"))
                    ):
                        assert "quality" in message["data"]
                        # The stream and the socket belong to one browser panel.
                        assert message["data"]["clients"] == 1
                        return
                raise AssertionError("no scoped websocket feed")

        host.loop.run(talk())
        feed.close()


def test_oversized_json_is_rejected_from_content_length_and_from_the_stream():
    with serve(create_station_app(":memory:")) as host:
        parsed = urlparse(host.origin)
        request = (
            f"POST /api/command HTTP/1.1\r\n"
            f"Host: {parsed.hostname}:{parsed.port}\r\n"
            f"Origin: {host.origin}\r\n"
            "Content-Type: application/json\r\n"
            f"Content-Length: {SAVE_LIMIT + 1}\r\n"
            "\r\n"
        ).encode()
        with socket.create_connection((parsed.hostname, parsed.port), timeout=5) as sock:
            sock.sendall(request)
            declared = b""
            while b"Request body is too large" not in declared:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                declared += chunk
        assert b"400" in declared
        assert b"Request body is too large" in declared

        def chunks():
            yield b'{"kind":"save","pad":"'
            yield b"x" * (SAVE_LIMIT + 8)
            yield b'"}'

        streamed = host.http.post(
            "/api/command",
            content=chunks(),
            headers={"origin": host.origin, "content-type": "application/json"},
        )
        assert streamed.status_code == 400
        assert streamed.json() == "Request body is too large"
