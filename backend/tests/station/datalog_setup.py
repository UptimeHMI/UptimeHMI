"""Readings, settings and stand-in links for the data logging tests."""

import json

from station.client.logger import (
    LinkError,
)
from station.server.config import accounts_from
from station.server.projects import create_projects_app
from tests.station.conftest import Served, cookie_of, password_in

LISTED = json.dumps(
    {
        "admin": {"role": "admin", "password": "example-admin-password"},
        "op": {"role": "operator", "projects": ["north"], "password": "example-operator-pass"},
        "viewer": {"role": "viewer", "password": "example-viewer-password"},
    }
)
ACCOUNTS = accounts_from(LISTED)


def settings(directory, **changes):
    return {
        "enabled": True,
        "tags": ["level", "pump"],
        "rate": 1,
        "formats": ["csv"],
        "rotation": 15,
        "directory": str(directory),
        "sync": False,
        **changes,
    }


def update(seq, moment, values, sources):
    return {"seq": seq, "at": moment, "values": values, "sources": sources}


def text(path) -> str:
    return path.read_bytes().decode()


def ensure(condition, message=""):
    assert condition, message


class Host(Served):
    def __init__(self, directory) -> None:
        super().__init__(create_projects_app(directory, accounts=ACCOUNTS))

    def login(self, name):
        return cookie_of(
            self.post("/api/login", {"name": name, "password": password_in(LISTED, name)})
        )

    def grant(self, cookie, project="north", client="pc-1"):
        return self.post("/api/datalog/grants", {"project": project, "client": client}, cookie)


def create_logged_projects(host):
    admin = host.login("admin")
    for project in ("north", "south"):
        created = host.post(
            "/api/projects", {"action": "create", "id": project, "name": project}, admin
        )
        assert created.status_code == 200
    return admin


class AllowLink:
    denied = False
    client = ""

    def check(self):
        if self.denied:
            raise LinkError("Operator access required to log data", denied=True)
        return {"client": self.client}

    def samples(self, since, rate, epoch):
        raise LinkError("Cannot reach the UptimeHMI server")

    def close(self):
        pass
