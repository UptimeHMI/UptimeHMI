"""Accounts keep only the hash of a password, also for files an older version wrote."""

import json

import pytest

from station import cli
from station.client import server_setup
from station.server import account_file
from station.server.account_file import hash_passwords
from station.server.config import accounts_from, web_config
from station.server.passwords import check_value, matches
from station.server.projects import create_projects_app
from station.support.private import scrubber
from tests.station.conftest import Served

OLD = "an-old-plain-password"
OTHER = "another-long-password"


@pytest.fixture
def file(tmp_path):
    """Settings as an older version left them."""
    accounts = {
        "ana": {"role": "admin", "password": OLD},
        "ben": {"role": "operator", "password": OTHER, "projects": ["line"]},
    }
    path = tmp_path / "server" / "server.json"
    path.parent.mkdir()
    path.write_text(
        json.dumps({"host": "127.0.0.1", "port": 4188, "accounts": accounts}), encoding="utf-8"
    )
    return path


def _held(file):
    return json.loads(file.read_text(encoding="utf-8"))


def test_an_old_file_is_converted_once_and_everyone_can_still_sign_in(file, tmp_path):
    hash_passwords(file)
    text, held = file.read_text(encoding="utf-8"), _held(file)
    assert OLD not in text and OTHER not in text
    assert (held["host"], held["port"]) == ("127.0.0.1", 4188)
    assert set(held["accounts"]["ben"]) == {"role", "passwordHash", "projects"}
    hash_passwords(file)
    assert file.read_text(encoding="utf-8") == text
    assert [path.name for path in file.parent.iterdir()] == ["server.json"]

    accounts = accounts_from(json.dumps(held["accounts"]))
    served = Served(create_projects_app(tmp_path / "projects", accounts=accounts))
    try:
        for name, password in (("ana", OLD), ("ben", OTHER)):
            user = {"name": name, "password": password}
            assert served.post("/api/login", user).status_code == 200
        # Whoever reads the file cannot sign in with what it holds.
        stored = {"name": "ana", "password": held["accounts"]["ana"]["passwordHash"]}
        assert served.post("/api/login", stored).status_code == 401
    finally:
        served.close()


def test_a_password_typed_into_the_file_replaces_the_forgotten_one(file):
    hash_passwords(file)
    settings = _held(file)
    before = settings["accounts"]["ben"]["passwordHash"]
    settings["accounts"]["ana"]["password"] = "typed-in-by-the-admin"
    file.write_text(json.dumps(settings), encoding="utf-8")
    hash_passwords(file)
    held = _held(file)["accounts"]
    assert set(held["ana"]) == {"role", "passwordHash"}
    assert matches(held["ana"]["passwordHash"], "typed-in-by-the-admin")
    assert held["ben"]["passwordHash"] == before


@pytest.mark.parametrize("password", ["too-short", 12345678901234, ""])
def test_a_file_with_a_mistake_is_left_alone_and_the_server_says_so(file, password):
    settings = _held(file)
    settings["accounts"]["ben"]["password"] = password
    file.write_text(json.dumps(settings), encoding="utf-8")
    hash_passwords(file)
    assert _held(file) == settings
    with pytest.raises(ValueError, match="Invalid account"):
        accounts_from(json.dumps(settings["accounts"]))


def test_a_file_that_cannot_be_written_does_not_stop_the_server(file, monkeypatch, caplog):
    def refuse(*_):
        raise PermissionError("read-only")

    monkeypatch.setattr(account_file, "save_json", refuse)
    hash_passwords(file)
    assert "still in plain text" in caplog.text and OLD not in caplog.text


def test_the_environment_takes_a_password_or_a_hash():
    check = check_value(OLD)
    listed = {
        "ana": {"role": "admin", "password": OTHER},
        "ben": {"role": "viewer", "passwordHash": check},
    }
    accounts = web_config({"UPTIME_HMI_ACCOUNTS": json.dumps(listed)}).accounts
    assert matches(accounts["ana"].check, OTHER) and accounts["ben"].check == check
    for wrong in ("", "no-hash-but-long-enough", OLD, None, 7):
        with pytest.raises(ValueError, match="Invalid account"):
            accounts_from(json.dumps({"ana": {"role": "admin", "passwordHash": wrong}}))


@pytest.fixture
def started(monkeypatch):
    """Starts a server up to the point where it would listen; holds the accounts it got."""
    seen = {}

    class Listens:
        def __init__(self, app, config, before_exit):
            seen["accounts"] = config.accounts

        def run(self):
            """Nothing listens in this test."""

    monkeypatch.setattr(cli, "Service", Listens)
    monkeypatch.setattr(cli, "sync_shared", lambda: None)
    monkeypatch.setenv("UPTIME_HMI_USAGE_PING", "0")
    monkeypatch.setenv("UPTIME_HMI_DEMO_PROJECT", "0")
    for name in ("HOST", "PROJECTS_PORT", "ACCOUNTS", "CERT", "KEY"):
        # Set first, so that what the server sets itself is undone too.
        monkeypatch.setenv(f"UPTIME_HMI_{name}", "")
    return seen


def test_a_server_from_the_start_window_converts_its_file(file, tmp_path, started, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(server_setup.pairing, "serve_discovery", lambda _: None)
    server_setup.run_server(tmp_path)
    assert OLD not in file.read_text(encoding="utf-8")
    assert matches(started["accounts"]["ana"].check, OLD)


def test_a_server_started_by_hand_converts_its_file(file, tmp_path, started, monkeypatch):
    monkeypatch.chdir(tmp_path)
    own = tmp_path / "data" / "accounts.json"
    own.parent.mkdir()
    own.write_text(json.dumps({"accounts": _held(file)["accounts"]}), encoding="utf-8")
    cli.projects()
    assert OLD not in own.read_text(encoding="utf-8")
    assert matches(started["accounts"]["ben"].check, OTHER)


def test_a_problem_report_hides_the_hash(file, tmp_path):
    hash_passwords(file)
    check = _held(file)["accounts"]["ana"]["passwordHash"]
    assert check not in scrubber(tmp_path)(f"ana {check}")
