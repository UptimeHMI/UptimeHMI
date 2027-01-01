import hashlib
import json
import sqlite3
import threading

import pytest

from station.core import wire
from station.runtime.app import create_station_app
from station.server.config import accounts_from
from station.storage.audit import GENESIS, append_entries, entry_hash
from station.storage.journal import Journal
from tests.station.conftest import cookie_of, password_in, serve


@pytest.fixture
def journal():
    store = Journal(":memory:")
    yield store
    store.close()


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = wire.now()

    monkeypatch.setattr(wire, "now", lambda: Clock.now)
    return Clock


def test_history_returns_newest_snapshots_in_order_even_on_ties(clock):
    clock.now = 1000
    journal = Journal(":memory:")
    try:
        journal.sample({"level": 30})
        clock.now = 2000
        journal.sample({"level": 40})
        journal.sample({"level": 50, "pump": False})
        clock.now = 3000
        journal.sample({"level": 60, "pump": True})
        assert journal.history(0, 2) == [
            {"at": 2000, "values": {"level": 50, "pump": False}},
            {"at": 3000, "values": {"level": 60, "pump": True}},
        ]
        assert len(journal.history(2000, 10)) == 3
        assert journal.history(0, 0) == []
    finally:
        journal.close()


def test_level_alarms_latch_clear_inside_hysteresis_and_rearm(journal):
    def level(value):
        journal.sample({"level": value})

    level(84)
    assert journal.alarms() == []
    level(85)
    high = journal.alarms()[0]
    assert "high" in high["label"].lower()
    assert high["clearedAt"] is None
    level(90)
    level(81)
    assert journal.alarms() == [high]
    level(80)
    assert journal.alarms()[0]["clearedAt"] is not None

    level(20)
    level(19)
    level(24)
    low = journal.alarms()[0]
    assert "low" in low["label"].lower()
    assert low["clearedAt"] is None
    assert len(journal.alarms()) == 2
    level(25)
    assert journal.alarms()[0]["clearedAt"] is not None
    level(85)
    assert journal.alarms()[0]["id"] != high["id"]
    level(20)
    assert [a["label"] for a in journal.alarms() if a["clearedAt"] is None] == [low["label"]]


def test_acknowledgement_is_audited_once_and_does_not_clear(journal):
    journal.log("system", "Start", "Ready")
    journal.sample({"level": 95})
    alarm = journal.alarms()[0]
    with pytest.raises(ValueError):
        journal.acknowledge(999, "Alex")
    with pytest.raises(ValueError):
        journal.acknowledge(alarm["id"], " ")
    journal.acknowledge(alarm["id"], "Alex")
    with pytest.raises(ValueError):
        journal.acknowledge(alarm["id"], "Sam")
    acked = journal.alarms()[0]
    assert acked["ackBy"] == "Alex"
    assert acked["ackAt"] is not None and acked["ackAt"] >= alarm["raisedAt"]
    assert acked["clearedAt"] is None
    entries = journal.entries()
    assert [e["actor"] for e in entries] == ["Alex", "system"]
    assert "ack" in entries[0]["action"].lower()
    assert alarm["label"] in entries[0]["detail"]


def test_acknowledgement_records_first_operator_time_and_identifies_the_occurrence(journal, clock):
    clock.now = 5000
    journal.sample({"level": 95})
    alarm = journal.alarms()[0]
    clock.now = 7000
    journal.acknowledge(alarm["id"], "Xavier")
    clock.now = 9000
    with pytest.raises(ValueError, match="already acknowledged by Xavier"):
        journal.acknowledge(alarm["id"], "Yasmin")
    with pytest.raises(ValueError, match="Unknown alarm"):
        journal.acknowledge(alarm["id"] + 1, "Yasmin")
    acked = journal.alarms()[0]
    assert (acked["ackBy"], acked["ackAt"]) == ("Xavier", 7000)
    [entry] = journal.entries()
    assert entry == {
        "at": 7000,
        "actor": "Xavier",
        "action": "Acknowledge alarm",
        "detail": f"High tank level (#{alarm['id']}) · warning · rule tank-high · level · active",
    }


def test_ended_alarm_can_still_be_acknowledged_and_says_so(journal):
    journal.sample({"level": 95})
    journal.sample({"level": 70})
    alarm = journal.alarms()[0]
    assert alarm["clearedAt"] is not None
    journal.acknowledge(alarm["id"], "Alex")
    assert journal.entries()[0]["detail"].endswith("· ended")


def test_reopening_closes_stale_alarms_and_preserves_history_audit_and_settings(tmp_path):
    path = str(tmp_path / "demo.sqlite")
    layout = {"tags": ["pump", "level"], "enabled": False}
    first = Journal(path)
    try:
        assert first.read("layout") is None
        first.save("layout", None)
        assert first.read("layout") is None
        first.save("layout", layout)
        first.sample({"level": 10})
        first.log("Sam", "Save", "Layout")
    finally:
        first.close()

    second = Journal(path)
    try:
        assert second.read("layout") == layout
        assert second.history(0, 10)[0]["values"] == {"level": 10}
        assert second.entries()[0]["actor"] == "Sam"
        assert second.alarms()[0]["clearedAt"] is not None
        second.sample({"level": 10})
        assert len(second.alarms()) == 2
        assert second.alarms()[0]["clearedAt"] is None
    finally:
        second.close()


def test_retention_prunes_history_and_cleared_alarms_but_keeps_active_alarms_and_the_audit_trail(
    clock,
):
    journal = Journal(":memory:")
    try:
        journal.sample({"level": 10})
        journal.sample({"level": 95})
        active = journal.alarms()[0]
        journal.log("system", "Start", "Ready")
        started = clock.now
        clock.now += 8 * 24 * 60 * 60 * 1000
        journal.sample({"level": 83})
        journal.log("system", "Later", "Still here")
        assert journal.history(0, 10) == [{"at": clock.now, "values": {"level": 83}}]
        assert [(e["at"], e["action"]) for e in journal.entries()] == [
            (clock.now, "Later"),
            (started, "Start"),
        ]
        assert journal.alarms() == [active]
        assert journal.verify()["intact"] is True
    finally:
        journal.close()


def _rows(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in db.execute("SELECT * FROM entries ORDER BY seq")]
    finally:
        db.close()


def test_audit_entries_form_a_hash_chain_from_32_zero_bytes(tmp_path):
    path = str(tmp_path / "chain.sqlite")
    journal = Journal(path)
    try:
        journal.log("Sam", "Save", "Layout")
        journal.log("Alex", "Acknowledge alarm", "High tank level · ünïcode")
        report = journal.verify()
    finally:
        journal.close()
    append_entries(
        path, [{"actor": "PC-1", "action": "Sequence started", "detail": "Rinse", "at": 5}]
    )
    rows = _rows(path)
    assert [row["seq"] for row in rows] == list(range(1, len(rows) + 1))
    assert rows[0]["prev_hash"] == GENESIS.hex() == "0" * 64
    for before, row in zip([None, *rows], rows, strict=False):
        if before is not None:
            assert row["prev_hash"] == before["hash"]
        fields = {key: row[key] for key in ("seq", "at", "actor", "action", "detail")}
        canonical = json.dumps(
            fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
        assert (
            row["hash"] == hashlib.sha256(bytes.fromhex(row["prev_hash"]) + canonical).hexdigest()
        )
    assert report == {
        "intact": True,
        "entries": len(rows) - 1,
        "firstBroken": None,
        "head": rows[-2]["hash"],
    }
    reopened = Journal(path)
    try:
        report = reopened.verify()
        assert report == {
            "intact": True,
            "entries": len(rows),
            "firstBroken": None,
            "head": rows[-1]["hash"],
        }
    finally:
        reopened.close()


def test_audit_entries_cannot_be_updated_or_deleted(journal):
    journal.log("Sam", "Save", "Layout")
    for statement in ("UPDATE entries SET actor = 'Eve'", "DELETE FROM entries"):
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            journal._db.execute(statement)
    assert journal.entries()[0]["actor"] == "Sam"


@pytest.mark.parametrize(
    ("tamper", "broken"),
    [
        ("UPDATE entries SET detail = 'Nothing happened' WHERE seq = 3", 3),
        ("UPDATE entries SET at = at + 1 WHERE seq = 2", 2),
        ("DELETE FROM entries WHERE seq = 2", 3),
        ("DELETE FROM entries WHERE seq = 1", 2),
        ("UPDATE entries SET hash = '{zero}' WHERE seq = 4", 4),
    ],
)
def test_verification_reports_the_first_tampered_entry(tmp_path, tamper, broken):
    path = str(tmp_path / "tamper.sqlite")
    journal = Journal(path)
    try:
        for index in range(5):
            journal.log("Sam", "Step", f"#{index}")
        assert journal.verify()["intact"] is True
        # Someone with file access can drop the triggers; the chain still exposes the edit.
        raw = sqlite3.connect(path, isolation_level=None)
        raw.execute("DROP TRIGGER entries_no_update")
        raw.execute("DROP TRIGGER entries_no_delete")
        raw.execute(tamper.format(zero="0" * 64))
        raw.close()
        report = journal.verify()
        assert report["intact"] is False
        assert report["firstBroken"] == broken
    finally:
        journal.close()


def test_migration_chains_an_existing_unchained_audit_trail_in_order(tmp_path):
    path = str(tmp_path / "legacy.sqlite")
    legacy = sqlite3.connect(path, isolation_level=None)
    legacy.executescript("""
        CREATE TABLE entries (at INTEGER NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL);
        CREATE INDEX entry_time ON entries(at);
        INSERT INTO entries VALUES (300, 'Sam', 'Signed in', 'engineer');
        INSERT INTO entries VALUES (100, 'Alex', 'Acknowledge alarm', 'High tank level');
        INSERT INTO entries VALUES (200, 'Server', 'Simulator started', 'Tank reset');
    """)
    legacy.close()
    journal = Journal(path)
    try:
        journal.log("Server", "Simulator started", "After migration")
        rows = _rows(path)
        assert [(row["seq"], row["at"], row["actor"]) for row in rows[:3]] == [
            (1, 300, "Sam"),
            (2, 100, "Alex"),
            (3, 200, "Server"),
        ]
        assert rows[0]["prev_hash"] == GENESIS.hex()
        assert rows[0]["hash"] == entry_hash(GENESIS, 1, 300, "Sam", "Signed in", "engineer").hex()
        assert rows[3]["detail"] == "After migration" and rows[3]["prev_hash"] == rows[2]["hash"]
        assert journal.verify() == {
            "intact": True,
            "entries": 4,
            "firstBroken": None,
            "head": rows[3]["hash"],
        }
        with pytest.raises(sqlite3.IntegrityError):
            journal._db.execute("DELETE FROM entries")
    finally:
        journal.close()
    again = Journal(path)
    try:
        assert [row["hash"] for row in _rows(path)][:4] == [row["hash"] for row in rows]
    finally:
        again.close()


def test_audit_verification_endpoint_is_admin_only():
    listed = (
        '{"boss": {"role": "admin", "password": "example-admin-only"},'
        ' "eng": {"role": "engineer", "password": "example-engineer-only"}}'
    )
    accounts = accounts_from(listed)
    with serve(create_station_app(":memory:", accounts=accounts)) as host:

        def cookie(name):
            login = host.post("/api/login", {"name": name, "password": password_in(listed, name)})
            assert login.status_code == 200
            return cookie_of(login)

        assert host.get("/api/audit/verify").status_code == 401
        assert host.get("/api/audit/verify", cookie("eng")).status_code == 403
        report = host.get("/api/audit/verify", cookie("boss")).json()
        assert report["intact"] is True and report["firstBroken"] is None and report["entries"] >= 2


def test_deleting_the_audit_tail_breaks_verification(tmp_path):
    path = str(tmp_path / "tail.sqlite")
    journal = Journal(path)
    try:
        for index in range(6):
            journal.log("Sam", "Step", f"#{index}")
        assert journal.verify()["intact"] is True
        before = journal.verify()["entries"]
        raw = sqlite3.connect(path, isolation_level=None)
        raw.execute("DROP TRIGGER entries_no_update")
        raw.execute("DROP TRIGGER entries_no_delete")
        raw.execute("DELETE FROM entries WHERE seq > ?", (before - 2,))
        raw.close()
        report = journal.verify()
        assert report["intact"] is False
        assert report["firstBroken"] == before - 1
        assert report["entries"] == before - 2
    finally:
        journal.close()


def test_opening_a_chained_database_without_a_head_records_the_current_tail(tmp_path):
    path = str(tmp_path / "phase1.sqlite")
    journal = Journal(path)
    try:
        journal.log("Sam", "Save", "Layout")
        rows_before = journal.verify()["entries"]
    finally:
        journal.close()
    raw = sqlite3.connect(path, isolation_level=None)
    raw.execute("DROP TABLE audit_head")
    raw.close()
    sidecar = tmp_path / "phase1.sqlite.audit-head"
    if sidecar.exists():
        sidecar.unlink()
    reopened = Journal(path)
    try:
        report = reopened.verify()
        assert report == {
            "intact": True,
            "entries": rows_before,
            "firstBroken": None,
            "head": report["head"],
        }
        assert report["head"]
    finally:
        reopened.close()


def test_two_writers_do_not_lock_each_other_out_of_the_sidecar(tmp_path):
    """The projects server appends entries while the station of the same project is writing."""
    path = str(tmp_path / "shared.sqlite")
    # Another process may still have its temporary file open; that must not stop this one.
    (tmp_path / "shared.sqlite.audit-head.tmp").mkdir()
    station = Journal(path)
    failures = []

    def supervise():
        try:
            for index in range(40):
                append_entries(path, [{"actor": "PC-1", "action": "Step", "detail": f"#{index}"}])
        except Exception as error:
            failures.append(error)

    worker = threading.Thread(target=supervise)
    try:
        worker.start()
        for index in range(40):
            station.log("Sam", "Step", f"#{index}")
        worker.join()
        assert failures == []
        report = station.verify()
        assert report["intact"] is True and report["entries"] == 80
        assert [file.name for file in tmp_path.glob("*.tmp") if file.is_file()] == []
    finally:
        worker.join()
        station.close()
