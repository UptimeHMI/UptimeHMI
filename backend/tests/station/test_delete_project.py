import json
import sys

import pytest

from station.server.config import Account
from station.server.passwords import check_value
from station.storage.files import load_json
from tests.station.conftest import cookie_of, wait_for
from tests.station.projects_setup import Host

PASSWORD = "a-long-test-password"


def delete(host, project, confirm, cookie=""):
    body = {"action": "delete", "id": project, "confirm": confirm}
    return host.post("/api/projects", body, cookie)


def stopped(host, project):
    assert host.manage("stop", project).status_code == 200
    wait_for(lambda: _is_stopped(host, project))


def _is_stopped(host, project, cookie=""):
    listed = host.get("/api/projects", cookie).json()
    assert next(p for p in listed if p["id"] == project)["state"] == "stopped"


@pytest.fixture
def host(tmp_path):
    served = Host(tmp_path / "projects")
    try:
        assert served.manage("create", "a", "Line A").status_code == 200
        assert served.manage("create", "b", "Line B").status_code == 200
        yield served
    finally:
        served.close()


def test_only_a_stopped_project_goes_and_only_after_its_name_is_typed(host):
    folder = host.manager.directory
    assert delete(host, "a", "delete/Line A").status_code == 409
    stopped(host, "a")
    for typed in (None, "", "Line A", "delete/line a", "delete/Line B", "delete/a"):
        reply = delete(host, "a", typed)
        assert reply.status_code == 400
        assert "delete/Line A" in reply.json()
    assert (folder / "a" / "station.sqlite").is_file()
    assert delete(host, "a", "delete/Line A").status_code == 200
    assert not (folder / "a").exists()
    assert not list(folder.glob(".deleting-*"))
    assert [p["id"] for p in host.list()] == ["b"]
    assert host.list()[0]["state"] == "running"
    assert delete(host, "a", "delete/Line A").status_code == 404


def test_a_new_project_with_the_same_id_inherits_nothing(host, tmp_path):
    manager, folder = host.manager, host.manager.directory
    git = tmp_path / "git"
    assert (
        host.post("/api/project-folder/a", {"action": "set", "folder": str(git)}).status_code == 200
    )
    config = {
        "enabled": True,
        "tags": ["level"],
        "rate": 1,
        "formats": ["csv"],
        "rotation": 60,
    }
    logs = host.app.state.server_logs
    logs.configure("a", {**config, "directory": ""})
    manager.set_addresses("a", ["opc.tcp://10.0.0.5:4840"])
    registry = host.app.state.sequence_hosts
    registry.clients["pc-1"] = {"name": "Line PC", "token": "x", "at": 0}
    registry.assign("a", "pc-1", None)
    stopped(host, "a")

    assert delete(host, "a", "delete/Line A").status_code == 200
    assert "a" not in logs.loggers and "a" not in load_json(logs.file)
    assert manager.approved("a") == manager.approved("never-made")
    assert "a" not in load_json(folder / ".plc-addresses.json")
    assert "a" not in json.loads(registry.file.read_text(encoding="utf-8"))["projects"]
    assert host.get("/api/clients").status_code == 200
    # The folder belongs to the people who track it with Git.
    assert (git / "project.json").is_file()
    assert host.manage("create", "a", "Second").status_code == 200
    assert host.get("/api/project-folder/a").json()["folder"] is None
    assert not (folder / "a" / "datalog-server").exists()


def test_a_client_pc_that_may_be_running_the_plant_keeps_its_project(host):
    registry = host.app.state.sequence_hosts
    registry.clients["pc-1"] = {"name": "Line PC", "token": "x", "at": 0}
    registry.assign("a", "pc-1", None)
    stopped(host, "a")
    registry.seen["pc-1"] = 2**60
    reply = delete(host, "a", "delete/Line A")
    assert reply.status_code == 409 and "Line PC" in reply.json()
    assert (host.manager.directory / "a" / "station.sqlite").is_file()


@pytest.mark.skipif(sys.platform != "win32", reason="Only Windows refuses to move a file in use")
def test_a_file_in_use_leaves_the_whole_project(host):
    stopped(host, "a")
    folder = host.manager.directory / "a"
    with (folder / "open.txt").open("w"):
        assert delete(host, "a", "delete/Line A").status_code == 409
        assert (folder / "station.sqlite").is_file()
    assert host.manage("start", "a").json()["state"] == "running"


def test_only_an_admin_deletes_and_the_log_says_who(tmp_path):
    host = Host(
        tmp_path / "projects",
        {
            "boss": Account(check_value(PASSWORD), "admin"),
            "sam": Account(check_value(PASSWORD), "engineer"),
        },
    )
    try:
        boss, sam = (
            cookie_of(host.post("/api/login", {"name": name, "password": PASSWORD}))
            for name in ("boss", "sam")
        )
        assert host.manage("create", "a", "Line A", cookie=sam).status_code == 200
        assert host.manage("stop", "a", cookie=sam).status_code == 200
        wait_for(lambda: _is_stopped(host, "a", sam))
        assert delete(host, "a", "delete/Line A", sam).status_code == 403
        assert delete(host, "a", "delete/Line A", boss).status_code == 200
        entry = host.get("/api/sign-ins", cookie=boss).json()["entries"][0]
        assert (entry["event"], entry["user"], entry["project"]) == ("project-deleted", "boss", "a")
    finally:
        host.close()


def test_a_deletion_cut_off_by_a_power_failure_is_finished_at_the_next_start(tmp_path):
    left = tmp_path / ".deleting-0123"
    left.mkdir()
    (left / "station.sqlite").write_text("x")
    host = Host(tmp_path)
    try:
        assert not left.exists()
    finally:
        host.close()
