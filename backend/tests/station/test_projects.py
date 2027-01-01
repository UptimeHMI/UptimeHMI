"""Projects."""

import asyncio
import copy
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import websockets

from station.core.wire import SAVE_LIMIT
from station.server.config import accounts_from, web_config
from station.server.manager import Manager
from station.server.projects import create_projects_app
from station.widgets.custom import INSTALL_LIMIT
from station.widgets.screens import LIMITS
from tests.station.conftest import cookie_of, equal, password_in, wait_for
from tests.station.projects_setup import Host


def test_ten_live_stations_isolate_designs_commands_and_sequences_across_restart(tmp_path):
    host = Host(tmp_path)
    try:
        with pytest.raises(RuntimeError, match="already in use"):
            create_projects_app(tmp_path)
        ids = [f"line-{i + 1}" for i in range(10)]

        def open_station(project_id):
            assert host.manage("create", project_id, f"Project {project_id}").status_code == 200
            read = host.connect(project_id)
            config = read.read("config")
            assert config["project"]["name"] == f"Project {project_id}"
            assert read.read("feed")["clients"] == 1
            return config, read

        with ThreadPoolExecutor(10) as pool:
            clients = list(pool.map(open_station, ids))
        listing = host.list()
        assert len(listing) == 10
        assert all(
            p["state"] == "running" and p["panels"] == 1 and p["opc"] == "off" for p in listing
        )
        (a_config, a), (b_config, b) = clients[0], clients[1]
        project, revision = copy.deepcopy(a_config["project"]), a_config["revision"]
        project["layout"]["pages"][0]["name"] = "Packing controls"
        project["name"] = "Packing line"
        project["opc"]["tags"].append(
            {
                "id": "ua_line",
                "label": "Counter",
                "type": "number",
                "unit": "",
                "min": 0,
                "max": 100,
                "node": "ns=1;s=BoxCount",
                "writable": False,
            }
        )
        save = {"kind": "save", "revision": revision, "project": project}
        assert host.command(ids[1], save).status_code == 400
        assert host.command(ids[0], save).status_code == 200
        assert a.read("config")["project"] == project
        assert (
            host.command(
                ids[0], {"kind": "write", "id": "speed", "expected": 70, "value": 20}
            ).status_code
            == 200
        )
        a.read("feed", lambda feed: feed["values"]["speed"] == 20)
        assert b.read("feed")["values"]["speed"] == 70
        second = host.connect(ids[1])
        assert second.read("config") == b_config
        second.close()
        assert (
            host.command(ids[1], {"kind": "start", "revision": b_config["revision"]}).status_code
            == 200
        )
        try:
            assert host.manage("stop", ids[1]).status_code == 409
            with pytest.raises(RuntimeError, match="active sequences"):
                host.loop.run(host.manager.close())
            assert host.manage("stop", ids[0]).status_code == 200
            a.read("stopped")
            assert host.command(ids[0], save).status_code == 409
            assert len([p for p in host.list() if p["state"] == "running"]) == 9
            b.read("feed", lambda feed: feed["run"]["status"] == "running")
        finally:
            assert host.command(ids[1], {"kind": "stop"}).status_code == 200
        wait_for(
            lambda: equal(next(p for p in host.list() if p["id"] == ids[0])["state"], "stopped")
        )
        assert host.manage("start", ids[0]).status_code == 200
        resumed = host.connect(ids[0])
        current = resumed.read("config")
        assert current["revision"] != revision
        assert current["project"] == project
        assert resumed.read("feed")["values"]["speed"] == 70
        assert len(host.get("/projects/line-1/api/history").json()) >= 2
        for _, client in clients:
            client.close()
        resumed.close()
        host.close()

        host = Host(tmp_path)
        restored = host.list()
        assert len(restored) == 10
        # The projects that ran come back by themselves; none had a PLC connection to reopen.
        wait_for(lambda: equal({p["state"] for p in host.list()}, {"running"}), timeout=60)
        assert next(p for p in restored if p["id"] == ids[0])["name"] == "Packing line"
        restarted = host.connect(ids[0])
        assert restarted.read("config")["project"] == project
        assert restarted.read("feed")["opc"]["state"] == "off"
        restarted.close()
    finally:
        host.close()


def test_administration_rejects_invalid_ids_duplicates_cross_origin_and_unknown_stations(tmp_path):
    host = Host(tmp_path)
    try:
        for project_id in ("..", "line/1", "con", "A", "x" * 41):
            assert host.manage("create", project_id, "Demo").status_code == 400
        assert host.manage("create", "a", "\n").status_code == 400
        assert host.manage("stop", "unknown").status_code == 404
        assert host.manage("create", "a", "Demo").status_code == 200
        assert host.manage("create", "a", "Demo").status_code == 409
        assert host.manage("start", "a").status_code == 409
        assert host.manage("erase", "a").status_code == 400
        blocked = host.http.post(
            "/api/projects",
            content=json.dumps({"action": "stop", "id": "a"}),
            headers={"origin": "http://localhost:1234", "content-type": "application/json"},
        )
        assert blocked.status_code == 403
        assert host.list()[0]["state"] == "running"
        assert host.get("/api/history").status_code == 404
        assert host.get("/").headers.get("location") == "/projects"
        stopped = host.manage("stop", "a")
        assert stopped.status_code == 200
        wait_for(lambda: equal(host.list()[0]["state"], "stopped"))
        stream = host.get("/projects/a/api/stream")
        assert stream.text == "retry: 2500\nevent: stopped\ndata: {}\n\n"
        assert host.get("/projects/a/api/history").json() == "Project is not running."
    finally:
        host.close()


def test_server_engineers_administer_and_scoped_engineers_design_assigned_stations(tmp_path):
    listed = json.dumps(
        {
            "admin": {"role": "engineer", "password": "example-server-password"},
            "design": {
                "role": "engineer",
                "projects": ["north"],
                "password": "example-design-password",
            },
            "panel": {
                "role": "operator",
                "projects": ["north"],
                "password": "example-panel-password",
            },
        }
    )
    accounts = accounts_from(listed)
    north = "opc.tcp://north.example.test:4840/line"
    south = "opc.tcp://south.example.test:4840/line"
    host = Host(tmp_path, accounts, json.dumps({"north": north, "south": south}))

    def login(name):
        return cookie_of(
            host.post("/api/login", {"name": name, "password": password_in(listed, name)})
        )

    try:
        assert host.get("/api/projects").status_code == 401
        admin = login("admin")
        for project_id in ("north", "south"):
            assert host.manage("create", project_id, project_id, cookie=admin).status_code == 200
        design, panel = login("design"), login("panel")
        targets = host.get("/projects/north/api/opc/endpoints", design).json()
        assert north in targets and south not in targets
        assert host.get("/api/me", design).json()["projects"] == ["north"]
        for cookie in (design, panel):
            assert host.get("/api/projects", cookie).status_code == 403
            assert host.manage("stop", "north", cookie=cookie).status_code == 403
            assert host.get("/projects/south/api/history", cookie).status_code == 403
            assert host.get("/projects/north/api/history", cookie).status_code == 200
        read = host.connect("north", design)
        save = {"kind": "save", **read.read("config")}
        read.close()
        assert host.command("north", save, panel).status_code == 400
        assert host.command("north", save, design).status_code == 200
        assert host.command("south", save, design).status_code == 403
    finally:
        host.close()


def test_each_project_runs_in_its_own_process_and_a_crash_restarts_only_that_project(tmp_path):
    host = Host(tmp_path)
    try:
        for project_id in ("north", "south"):
            assert host.manage("create", project_id, project_id).status_code == 200
        north, south = host.manager.entries["north"], host.manager.entries["south"]
        first, neighbour = north.worker.process.pid, south.worker.process.pid
        assert first != neighbour
        read = host.connect("south")
        read.read("config")

        host.loop.call(north.worker.kill)
        wait_for(lambda: _assert_restarted(north, first), timeout=30)
        assert south.worker.process.pid == neighbour
        read.read("feed")
        assert all(p["state"] == "running" for p in host.list())

        # A worker whose supervisor goes away (stdin closes) shuts itself down.
        second = north.worker.process.pid
        host.loop.call(north.worker.process.stdin.close)
        wait_for(lambda: _assert_restarted(north, second), timeout=30)
        resumed = host.connect("north")
        assert resumed.read("config")["project"]["name"] == "north"
        resumed.close()
        read.close()
    finally:
        host.close()


def _assert_restarted(entry, old_pid):
    assert entry.worker is not None and entry.worker.process.pid != old_pid and entry.error is None


def test_projects_use_a_separate_listener_and_enforce_network_protections():
    assert web_config({"UPTIME_HMI_PORT": "9000"}, True).port == 4188
    assert web_config({"UPTIME_HMI_PROJECTS_PORT": "9000"}, True).port == 9000
    with pytest.raises(ValueError):
        web_config({"UPTIME_HMI_PROJECTS_PORT": "70000"}, True)
    with pytest.raises(ValueError, match="LAN"):
        web_config({"UPTIME_HMI_HOST": "192.168.1.20"}, True)
    with pytest.raises(ValueError):
        accounts_from(
            json.dumps(
                {"user": {"role": "viewer", "password": "example-password", "projects": ["../x"]}}
            )
        )
    with pytest.raises(ValueError, match="projects server"):
        web_config(
            {
                "UPTIME_HMI_ACCOUNTS": json.dumps(
                    {"user": {"role": "viewer", "password": "example-password", "projects": ["x"]}}
                )
            }
        )


def test_projects_server_forwards_a_widget_install_over_128kb(tmp_path):
    host = Host(tmp_path)
    try:
        assert host.manage("create", "line-1", "Line 1").status_code == 200
        manifest = {
            "id": "big-meter",
            "title": "Fill meter",
            "description": "Shows a tank fill as a labelled bar",
            "size": [220, 88],
            "bind": "number",
            "entry": "widget.js",
            "fields": [],
            "tags": ["level"],
        }
        body = {
            "files": {
                "manifest.json": json.dumps(manifest),
                "widget.js": "window.ok = 1\n//" + ("x" * 150_000),
            }
        }
        size = len(json.dumps(body))
        assert 128 * 1024 < size < INSTALL_LIMIT
        installed = host.post("/projects/line-1/api/custom-widgets", body)
        assert installed.status_code == 200
        assert installed.json()["id"] == "big-meter"
        listed = host.get("/projects/line-1/api/custom-widgets")
        assert listed.status_code == 200 and [item["id"] for item in listed.json()] == ["big-meter"]
    finally:
        host.close()


def test_projects_server_forwards_a_save_over_128kb(tmp_path):
    host = Host(tmp_path)
    try:
        assert host.manage("create", "line-1", "Line 1").status_code == 200
        read = host.connect("line-1")
        config = read.read("config")
        read.close()
        project = copy.deepcopy(config["project"])
        prefix = '<svg viewBox="0 0 10 10"><text>'
        suffix = "</text></svg>"
        markup = prefix + ("A" * (LIMITS["svgMarkup"] - len(prefix) - len(suffix))) + suffix
        page = project["layout"]["pages"][0]
        drawing = {
            "id": "svg1",
            "kind": "svg",
            "label": "Drawing",
            "tag": "",
            "layer": page["layers"][0]["id"],
            "x": 20,
            "y": 20,
            "w": 320,
            "h": 240,
            "style": {
                "fill": "",
                "stroke": "",
                "text": "",
                "radius": 10,
                "hideHeader": False,
                "valueMap": "",
                "expression": "",
                "variant": "card",
                "size": "md",
                "accent": "",
                "showState": True,
            },
            "markup": markup,
            "fit": "contain",
            "bindings": [],
        }
        project["layout"]["pages"] = [
            {**page, "id": f"p{i}", "name": f"Page {i}", "widgets": [drawing]}
            for i in range(LIMITS["pages"])
        ]
        body = {"kind": "save", "revision": config["revision"], "project": project}
        size = len(json.dumps(body))
        assert 4 * 1024 * 1024 < size <= SAVE_LIMIT
        saved = host.command("line-1", body)
        assert saved.status_code == 200
    finally:
        host.close()


def test_projects_live_websocket_ends_when_the_session_is_revoked(tmp_path):
    listed = json.dumps({"admin": {"role": "engineer", "password": "example-server-password"}})
    accounts = accounts_from(listed)
    host = Host(tmp_path, accounts)

    def login():
        return cookie_of(
            host.post("/api/login", {"name": "admin", "password": password_in(listed, "admin")})
        )

    try:
        cookie = login()
        assert host.manage("create", "north", "North", cookie=cookie).status_code == 200

        async def talk():
            uri = host.origin.replace("http", "ws") + "/projects/north/api/live"
            async with websockets.connect(uri, additional_headers={"cookie": cookie}) as socket:
                hello = json.loads(await asyncio.wait_for(socket.recv(), 5))
                assert hello["event"] == "stream"
                assert host.post("/api/logout", {}, cookie).status_code == 200
                deadline = asyncio.get_running_loop().time() + 5
                try:
                    while True:
                        remaining = deadline - asyncio.get_running_loop().time()
                        if remaining <= 0:
                            raise AssertionError(
                                "live socket stayed open after the session was revoked"
                            )
                        await asyncio.wait_for(socket.recv(), remaining)
                except TimeoutError:
                    raise AssertionError(
                        "live socket stayed open after the session was revoked"
                    ) from None
                except websockets.exceptions.ConnectionClosed:
                    return

        asyncio.run(talk())
    finally:
        host.close()


def test_a_virus_scanner_in_the_new_folder_only_delays_a_project(tmp_path, monkeypatch):
    refusals = [PermissionError(5, "Access is denied")] * 2
    rename = Path.rename

    def busy(self, target):
        if refusals:
            raise refusals.pop()
        return rename(self, target)

    monkeypatch.setattr(Path, "rename", busy)
    manager = Manager(tmp_path / "projects", None)
    try:
        manager.create("line", "Line")
        assert not refusals and manager.entries["line"].saved["name"] == "Line"
    finally:
        asyncio.run(manager.close())
