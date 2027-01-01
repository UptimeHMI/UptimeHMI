import asyncio
import copy
from datetime import UTC, datetime, timedelta, timezone

import pytest

from station.core import wire
from station.core.project import DEMO_PROJECT, parse_project
from station.core.tags import TAGS
from station.core.wire import dumps
from station.historian import SqliteHistorian
from station.reports import (
    MAX_RANGE,
    Reports,
    check_range,
    compute,
    next_run,
    parse_reports,
    render_csv,
    render_html,
    scheduled_range,
    sparkline,
)
from station.runtime.app import create_station_app
from station.server.config import accounts_from
from station.storage.audit import append_entry
from station.storage.journal import Journal
from tests.station.conftest import cookie_of, password_in, serve

HOUR = 3600_000
ZONE = timezone(timedelta(hours=1))
SHIFT = {
    "id": "shift",
    "name": "Shift report",
    "tags": ["level", "flow"],
    "period": "shift-8h",
    "sections": ["summary", "alarms", "trend", "activity"],
    "schedule": "shift",
    "at": "06:00",
    "retention": 2,
}
PRESSURE = {
    "id": "ua_pressure",
    "node": "ns=1;s=P",
    "type": "number",
    "label": "<b>Pressure</b>",
    "unit": "bar",
    "min": 0,
    "max": 10,
    "writable": False,
}


def at(text: str) -> int:
    return int(datetime.fromisoformat(text).replace(tzinfo=ZONE).timestamp() * 1000)


def project(**changes):
    return parse_project({**copy.deepcopy(DEMO_PROJECT), **changes})


def test_old_projects_parse_with_no_reports_and_definitions_round_trip():
    assert "reports" not in DEMO_PROJECT
    assert parse_project(DEMO_PROJECT)["reports"] == []
    parsed = project(
        reports=[{**SHIFT, "name": " Shift report ", "sections": ["trend", "summary"]}]
    )
    assert parsed["reports"] == [{**SHIFT, "sections": ["summary", "trend"]}]
    assert parse_project(parsed) == parsed


@pytest.mark.parametrize(
    "change, message",
    [
        ({"id": "two words"}, "IDs"),
        ({"name": " "}, "names"),
        ({"name": "x" * 49}, "names"),
        ({"tags": ["pump"]}, "numeric"),
        ({"tags": ["unknown"]}, "numeric"),
        ({"tags": ["level", "level"]}, "distinct"),
        ({"tags": ["level"] * 33}, "up to 32"),
        ({"period": "month"}, "period"),
        ({"sections": []}, "section"),
        ({"sections": ["summary", "summary"]}, "section"),
        ({"sections": ["charts"]}, "section"),
        ({"schedule": "hourly"}, "schedule"),
        ({"at": "24:00"}, "HH:MM"),
        ({"at": "6:00"}, "HH:MM"),
        ({"retention": 0}, "Keep"),
        ({"retention": 101}, "Keep"),
        ({"retention": 1.5}, "Keep"),
        ({"retention": True}, "Keep"),
        ({"period": "custom"}, "on demand"),
        ({"extra": 1}, "Unexpected"),
    ],
)
def test_invalid_definitions_are_rejected(change, message):
    with pytest.raises(ValueError, match=message):
        parse_reports([{**SHIFT, **change}], TAGS)


def test_definition_limits_and_mapped_numeric_signals():
    with pytest.raises(ValueError, match="unique"):
        parse_reports([SHIFT, SHIFT], TAGS)
    with pytest.raises(ValueError, match="up to 16"):
        parse_reports([{**SHIFT, "id": f"r{i}"} for i in range(17)], TAGS)
    opc = {"endpoint": "opc.tcp://127.0.0.1:4840", "tags": [PRESSURE]}
    assert project(opc=opc, reports=[{**SHIFT, "tags": ["ua_pressure"]}])["reports"][0]["tags"] == [
        "ua_pressure"
    ]
    with pytest.raises(ValueError, match="numeric"):
        project(reports=[{**SHIFT, "tags": ["ua_pressure"]}])
    custom = {**SHIFT, "period": "custom", "schedule": "none"}
    assert parse_reports([custom], TAGS)[0]["period"] == "custom"


def test_daily_and_shift_schedules_follow_the_wall_clock():
    daily = {**SHIFT, "schedule": "daily", "at": "06:00"}
    assert next_run(daily, at("2026-12-21T05:59:00"), ZONE) == at("2026-12-21T06:00:00")
    assert next_run(daily, at("2026-12-21T06:00:00"), ZONE) == at("2026-12-22T06:00:00")
    shift = {**SHIFT, "at": "22:00"}
    assert next_run(shift, at("2026-12-21T02:00:00"), ZONE) == at("2026-12-21T06:00:00")
    assert next_run(shift, at("2026-12-21T07:00:00"), ZONE) == at("2026-12-21T14:00:00")
    assert next_run(shift, at("2026-12-21T14:00:00"), ZONE) == at("2026-12-21T22:00:00")
    assert next_run(shift, at("2026-12-21T23:00:00"), ZONE) == at("2026-12-22T06:00:00")
    assert next_run({**SHIFT, "schedule": "none"}, 0, ZONE) is None
    assert scheduled_range(SHIFT, at("2026-12-21T14:00:00")) == (
        at("2026-12-21T06:00:00"),
        at("2026-12-21T14:00:00"),
    )
    assert scheduled_range({**SHIFT, "period": "week"}, 8 * 24 * HOUR) == (HOUR * 24, 8 * 24 * HOUR)


def test_ranges_are_bounded_to_the_stored_week():
    assert check_range(0, MAX_RANGE) == (0, MAX_RANGE)
    for start, end in ((5, 5), (6, 5), (0, MAX_RANGE + 1), (None, 5), (1.5, 5), (True, 5)):
        with pytest.raises(ValueError):
            check_range(start, end)


@pytest.fixture
def journal():
    instance = Journal(":memory:")
    db = instance._db
    base = at("2026-12-21T06:00:00")
    for second in range(0, 8 * 3600, 60):
        db.execute(
            "INSERT INTO samples (at, payload) VALUES (?, ?)",
            (base + second * 1000, dumps({"level": 40 + second // 3600, "flow": 10, "pump": True})),
        )
    db.execute(
        "INSERT INTO samples (at, payload) VALUES (?, ?)", (base - HOUR, dumps({"level": 99}))
    )
    rows = [
        ("tank-high", "High <level>", base - HOUR, base + HOUR, "normal", "Ann", base + 60_000),
        ("tank-high", "High <level>", base + 2 * HOUR, base + 3 * HOUR, "normal", None, None),
        ("tank-low", "Low level", base + 7 * HOUR, None, None, None, None),
        ("tank-low", "Low level", base - 3 * HOUR, base - 2 * HOUR, "normal", None, None),
    ]
    for rule, label, raised, cleared, reason, ack_by, ack_at in rows:
        db.execute(
            "INSERT INTO alarms (ruleId, label, tag, severity, raisedAt, clearedAt, clearReason, ackBy, ackAt) "
            "VALUES (?, ?, 'level', 'warning', ?, ?, ?, ?, ?)",
            (rule, label, raised, cleared, reason, ack_by, ack_at),
        )
    append_entry(db, base + HOUR, "Ann", "Tag write", '=HYPERLINK("x") <script>alert(1)</script>')
    append_entry(db, base - HOUR, "Bob", "Signed in", "x")
    yield instance
    instance.close()


def test_statistics_alarm_time_and_activity_cover_exactly_the_period(journal):
    base = at("2026-12-21T06:00:00")
    end = base + 8 * HOUR
    result = compute(journal._db, SHIFT, project(), base, end, now=end)
    level, flow = result["tags"]
    assert (level["min"], level["max"], level["last"], level["count"]) == (40, 47, 47, 480)
    assert level["avg"] == 43.5
    assert (flow["min"], flow["avg"], flow["count"]) == (10, 10, 480)
    assert level["label"] == "Tank level" and level["unit"] == "%"
    assert 100 <= len(level["points"]) <= 120
    summary = {item["ruleId"]: item for item in result["alarms"]["summary"]}
    assert summary["tank-high"]["count"] == 2 and summary["tank-high"]["activeMs"] == 2 * HOUR
    assert summary["tank-low"]["count"] == 1 and summary["tank-low"]["activeMs"] == HOUR
    assert len(result["alarms"]["events"]) == 3
    assert [entry["actor"] for entry in result["activity"]["entries"]] == ["Ann"]
    only = compute(journal._db, {**SHIFT, "sections": ["alarms"]}, project(), base, end, now=end)
    assert only["tags"] == [] and only["activity"] is None
    empty = compute(journal._db, SHIFT, project(), end + HOUR, end + 2 * HOUR, now=end)
    assert empty["tags"][0]["count"] == 0 and empty["tags"][0]["min"] is None


def test_week_report_pages_the_sample_window(journal):
    class Pages:
        def __init__(self, inner):
            self.inner = inner
            self.spans: list[int] = []

        def window(self, start, end):
            self.spans.append(end - start)
            return self.inner.window(start, end)

    base = at("2026-12-21T06:00:00")
    pages = Pages(SqliteHistorian(journal._db))
    result = compute(
        journal._db, SHIFT, project(), base, base + MAX_RANGE, now=base + MAX_RANGE, historian=pages
    )
    assert result["tags"][0]["count"] == 480
    assert pages.spans and max(pages.spans) < HOUR


def test_html_is_self_contained_escaped_and_printable_and_csv_guards_formulas(journal):
    base = at("2026-12-21T06:00:00")
    opc = {"endpoint": "opc.tcp://127.0.0.1:4840", "tags": [PRESSURE]}
    definition = {**SHIFT, "name": "A & <B>", "tags": ["level", "ua_pressure"]}
    source = project(name="Plant <1>", opc=opc, reports=[definition])
    result = compute(
        journal._db, source["reports"][0], source, base, base + 8 * HOUR, now=base + 8 * HOUR
    )
    page = render_html(result, ZONE)
    assert "<b>Pressure</b>" not in page and "&lt;b&gt;Pressure&lt;/b&gt;" in page
    assert "<script>" not in page and "&lt;script&gt;" in page
    assert (
        "High &lt;level&gt;" in page and "A &amp; &lt;B&gt;" in page and "Plant &lt;1&gt;" in page
    )
    assert "@media print" in page and "<svg" in page and "<link" not in page and " src=" not in page
    assert "2026-12-21 06:00:00 +0100" in page
    assert "No samples" in page
    sheet = render_csv(result)
    assert sheet.endswith("\r\n")
    assert '"\'=HYPERLINK(""x"") <script>alert(1)</script>"' in sheet
    assert "level,Tank level,%,40,47,43.5,47,480" in sheet
    assert "High <level>,tank-high,warning,2,7200" in sheet
    assert datetime.fromtimestamp(base / 1000, UTC).strftime("%Y-%m-%dT%H:%M:%S") in sheet


def test_sparkline_breaks_at_gaps_and_handles_flat_lines():
    assert "No samples" in sparkline([], None, None)
    assert sparkline([(0, 1), (1, 2), (5, 3)], 1, 3).count("<polyline") == 1
    assert "<circle" in sparkline([(0, 1), (1, 2), (5, 3)], 1, 3)
    assert 'cy="22.0"' in sparkline([(0, 5)], 5, 5)


def test_scheduled_runs_are_stored_and_pruned_to_retention(journal, tmp_path):
    source = project(reports=[SHIFT, {**SHIFT, "id": "manual", "schedule": "none"}])
    clock = [at("2026-12-21T05:00:00")]
    reports = Reports(":memory:", journal._db, lambda: source, tmp_path, ZONE, lambda: clock[0])
    asyncio.run(reports.run_due())
    assert reports.due == {"shift": at("2026-12-21T06:00:00")} and reports.generated() == []
    for now in ("2026-12-21T06:00:01", "2026-12-21T14:00:05", "2026-12-21T22:30:00"):
        clock[0] = at(now)
        asyncio.run(reports.run_due())
    generated = reports.generated()
    assert [item["to"] for item in generated] == [
        at("2026-12-21T22:00:00"),
        at("2026-12-21T14:00:00"),
    ]
    assert generated[1]["from"] == at("2026-12-21T06:00:00") and generated[1]["formats"] == [
        "html",
        "csv",
    ]
    assert reports.due["shift"] == at("2026-12-22T06:00:00")
    assert len(list(tmp_path.iterdir())) == 4
    path, media = reports.file(f"{generated[1]['file']}.html")
    assert "Tank level" in path.read_text(encoding="utf-8") and media.startswith("text/html")
    for name in ("../x.html", "shift--1_2.html", "shift--1_2.exe"):
        with pytest.raises(LookupError):
            reports.file(name)
    changed = project(reports=[{**SHIFT, "schedule": "daily"}])
    reports._project = lambda: changed
    reports.plan(clock[0])
    assert reports.due["shift"] == at("2026-12-22T06:00:00")
    reports._project = lambda: project()
    reports.plan(clock[0])
    assert reports.due == {}


def test_a_file_station_is_read_on_a_separate_read_only_connection(tmp_path):
    path = str(tmp_path / "station.sqlite")
    journal = Journal(path)
    try:
        journal.sample({"level": 12, "flow": 3})
        journal.flush_samples()
        journal.log("Ann", "Tag write", "speed: 70 → 40")
        reports = Reports(path, None, project, tmp_path / "reports")
        now = wire.now()
        result = asyncio.run(reports.build(SHIFT, now - HOUR, now + 1000))
        assert (
            result["tags"][0]["last"] == 12 and result["activity"]["entries"][0]["actor"] == "Ann"
        )
    finally:
        journal.close()


def test_a_restarted_station_resumes_the_timetable_without_replaying(journal, tmp_path):
    source = project(reports=[SHIFT])
    restarted = Reports(
        ":memory:", journal._db, lambda: source, tmp_path, ZONE, lambda: at("2026-12-21T15:00:00")
    )
    asyncio.run(restarted.run_due())
    assert restarted.generated() == []
    assert restarted.due["shift"] == at("2026-12-21T22:00:00")


def test_report_endpoints_let_any_user_run_and_only_engineers_edit(tmp_path):
    listed = (
        '{"pat": {"role": "viewer", "password": "example-viewer-only"},'
        ' "eng": {"role": "engineer", "password": "example-engineer-only"}}'
    )
    accounts = accounts_from(listed)
    app = create_station_app(":memory:", accounts=accounts, reports=tmp_path)
    runtime = app.state.runtime
    with serve(app) as host:

        def login(name):
            return cookie_of(
                host.post("/api/login", {"name": name, "password": password_in(listed, name)})
            )

        viewer, engineer = login("pat"), login("eng")
        assert host.get("/api/reports").status_code == 401
        station = runtime.station
        save = {
            "kind": "save",
            "revision": station.config["revision"],
            "project": {**station.project, "reports": [SHIFT]},
        }
        assert host.post("/api/command", save, viewer).status_code == 400
        assert (
            host.post(
                "/api/command",
                {**save, "project": {**station.project, "reports": [{**SHIFT, "at": "x"}]}},
                engineer,
            ).json()
            == "Enter the schedule time as HH:MM"
        )
        assert host.post("/api/command", save, engineer).status_code == 200
        assert station.project["reports"] == [SHIFT]
        now = wire.now()
        query = f"from={now - HOUR}&to={now}"
        page = host.get(f"/api/reports/run/shift?{query}", viewer)
        assert page.status_code == 200 and page.headers["content-type"].startswith("text/html")
        assert "Shift report" in page.text and "Tank level" in page.text
        sheet = host.get(f"/api/reports/run/shift?{query}&format=csv", viewer)
        assert (
            sheet.headers["content-type"].startswith("text/csv")
            and "Published project" in sheet.text
        )
        assert host.get(f"/api/reports/run/nope?{query}", viewer).status_code == 404
        for bad in (
            "from=5&to=5",
            f"from=0&to={MAX_RANGE + 1}",
            "from=-1&to=5",
            "from=x&to=5",
            f"{query}&format=pdf",
        ):
            assert host.get(f"/api/reports/run/shift?{bad}", viewer).status_code == 400
        listing = host.get("/api/reports", viewer).json()
        assert listing["generated"] == [] and set(listing["next"]) == {"shift"}
        runtime.reports.store(
            SHIFT, compute(station.journal._db, SHIFT, station.project, now - HOUR, now)
        )
        item = host.get("/api/reports", viewer).json()["generated"][0]
        assert item["name"] == "Shift report"
        download = host.get(f"/api/reports/files/{item['file']}.csv", viewer)
        assert download.status_code == 200 and download.text.startswith("Report,Shift report")
        assert host.get("/api/reports/files/..%2Fstation.sqlite", viewer).status_code == 404
        assert host.get("/api/reports/files/shift--1_2.html", viewer).status_code == 404
