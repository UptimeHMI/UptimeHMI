import json

import pytest

from station.core.wire import InputError
from station.runtime.station import Station
from station.server.config import accounts_from
from station.server.passwords import matches
from station.server.projects import create_projects_app
from station.server.sessions import can_engineer
from tests.station.conftest import Served, cookie_of

PASSWORDS = {
    "root": "example-admin-password",
    "design": "example-design-password",
    "panel": "example-panel-password",
}


class Host(Served):
    def __init__(self, directory, accounts, accounts_file=None) -> None:
        super().__init__(
            create_projects_app(directory, accounts=accounts, accounts_file=accounts_file)
        )

    def login(self, name, password=None):
        return cookie_of(
            self.post("/api/login", {"name": name, "password": password or PASSWORDS[name]})
        )

    def delete(self, path, cookie=""):
        return self.http.delete(path, headers={"origin": self.origin, "cookie": cookie})


@pytest.fixture
def host(tmp_path):
    settings = tmp_path / "server.json"
    settings.write_text(
        json.dumps({"host": "127.0.0.1", "port": 4188, "accounts": {}}), encoding="utf-8"
    )
    accounts = accounts_from(
        json.dumps(
            {
                "root": {"role": "admin", "password": PASSWORDS["root"]},
                "design": {"role": "engineer", "password": PASSWORDS["design"]},
                "panel": {
                    "role": "operator",
                    "projects": ["north"],
                    "password": PASSWORDS["panel"],
                },
            }
        )
    )
    served = Host(tmp_path / "projects", accounts, settings)
    served.settings = settings
    try:
        yield served
    finally:
        served.close()


def test_admin_holds_every_engineer_permission():
    assert can_engineer({"role": "admin"}) and can_engineer({"role": "engineer"})
    assert not can_engineer({"role": "operator"}) and not can_engineer({"role": "viewer"})
    station = Station(":memory:")
    try:
        revision = station.config["revision"]
        save = {"kind": "save", "revision": revision, "project": station.project}
        with pytest.raises(InputError, match="Engineer"):
            station.command({"role": "operator", "name": "B"}, save)
        station.command({"role": "admin", "name": "Root"}, save)
        assert station.config["revision"] != revision
    finally:
        station.journal.close()


def test_admin_lists_creates_updates_and_deletes_accounts_live(host):
    root = host.login("root")
    assert host.get("/api/projects", root).status_code == 200
    listing = host.get("/api/accounts", root).json()
    assert [a["name"] for a in listing] == ["design", "panel", "root"]
    assert all("password" not in a for a in listing)
    assert next(a for a in listing if a["name"] == "panel")["projects"] == ["north"]

    created = host.post(
        "/api/accounts",
        {
            "name": "watch",
            "role": "viewer",
            "password": "example-viewer-password",
            "projects": ["north", "south"],
        },
        root,
    )
    assert created.status_code == 200
    assert {"name": "watch", "role": "viewer", "projects": ["north", "south"]} in created.json()
    watch = host.login("watch", "example-viewer-password")
    assert host.get("/api/me", watch).json()["projects"] == ["north", "south"]
    saved = json.loads(host.settings.read_text(encoding="utf-8"))
    assert saved["host"] == "127.0.0.1"
    check = saved["accounts"]["watch"].pop("passwordHash")
    assert matches(check, "example-viewer-password")
    assert saved["accounts"]["watch"] == {"role": "viewer", "projects": ["north", "south"]}

    # Updating without a password keeps it; the changed user signs in again with the new role.
    assert (
        host.post("/api/accounts", {"name": "watch", "role": "engineer"}, root).status_code == 200
    )
    assert host.get("/api/me", watch).status_code == 401
    watch = host.login("watch", "example-viewer-password")
    assert host.get("/api/me", watch).json() == {
        "name": "watch",
        "role": "engineer",
        "local": False,
    }
    assert host.get("/api/projects", watch).status_code == 200

    assert host.delete("/api/accounts/watch", root).status_code == 200
    assert host.get("/api/me", watch).status_code == 401
    assert (
        host.post(
            "/api/login", {"name": "watch", "password": "example-viewer-password"}
        ).status_code
        == 401
    )
    assert "watch" not in json.loads(host.settings.read_text(encoding="utf-8"))["accounts"]
    assert host.delete("/api/accounts/watch", root).status_code == 404


def test_accounts_reject_invalid_input_self_removal_and_the_last_admin(host):
    root = host.login("root")
    for body in (
        {"name": "new", "role": "viewer"},
        {"name": "new", "role": "viewer", "password": "too-short"},
        {"name": "new", "role": "superuser", "password": "example-long-password"},
        {"name": "../x", "role": "viewer", "password": "example-long-password"},
        {
            "name": "new",
            "role": "viewer",
            "password": "example-long-password",
            "projects": ["../x"],
        },
        {"name": "new", "role": "viewer", "password": "example-long-password", "projects": "north"},
        {"name": "root", "role": "engineer"},
        {"name": "root", "role": "admin", "projects": ["north"]},
    ):
        assert host.post("/api/accounts", body, root).status_code == 400, body
    assert (
        host.post(
            "/api/accounts", {"name": "design", "role": "engineer", "password": "short"}, root
        ).status_code
        == 400
    )
    assert host.delete("/api/accounts/root", root).status_code == 400
    assert [a["role"] for a in host.get("/api/accounts", root).json()] == [
        "engineer",
        "operator",
        "admin",
    ]

    assert host.post("/api/accounts", {"name": "design", "role": "admin"}, root).status_code == 200
    design = host.login("design")
    assert host.delete("/api/accounts/root", design).status_code == 200
    assert (
        host.post("/api/accounts", {"name": "design", "role": "operator"}, design).status_code
        == 400
    )
    assert host.get("/api/accounts", root).status_code == 401


def test_non_admins_cannot_manage_accounts(host):
    for name in ("design", "panel"):
        cookie = host.login(name)
        assert host.get("/api/accounts", cookie).status_code == 403
        assert (
            host.post(
                "/api/accounts",
                {"name": "x", "role": "admin", "password": "example-long-password"},
                cookie,
            ).status_code
            == 403
        )
        assert host.delete("/api/accounts/root", cookie).status_code == 403
    assert host.get("/api/accounts").status_code == 401
