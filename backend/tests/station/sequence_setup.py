"""Accounts, programs and a projects server for the sequence host tests."""

import json
import sqlite3

from station.client.logger import LinkError
from station.sequences.host import SequenceHost
from station.sequences.host_link import HostLink
from station.server.config import accounts_from
from station.server.projects import create_projects_app
from tests.station.conftest import (
    Loop,
    Served,
    cookie_of,
    password_in,
)
from tests.station.plc_tags import COMMAND, SETPOINT, TANK, FakeLink

LISTED = json.dumps(
    {
        "admin": {"role": "admin", "password": "example-admin-password"},
        "eng": {"role": "engineer", "password": "example-engineer-pass"},
        "op": {"role": "operator", "password": "example-operator-pass"},
        "viewer": {"role": "viewer", "password": "example-viewer-password"},
    }
)
ACCOUNTS = accounts_from(LISTED)


MAPPINGS = [SETPOINT, TANK, COMMAND]


READINGS = {"ua_setpoint": 10, "ua_tank": 2, "ua_command": False}


def program(*steps, name="Fill"):
    return {"name": name, "steps": list(steps)}


def write(tag, value):
    return {"kind": "write", "tag": tag, "value": value}


def wait(seconds):
    return {"kind": "wait", "seconds": seconds}


HOLD = program(write("ua_setpoint", 30), wait(120), name="Hold")


def online_link():
    link = FakeLink()
    link.sample = dict(READINGS)
    return link


class Host(Served):
    def __init__(self, directory, endpoints=None) -> None:
        super().__init__(create_projects_app(directory, accounts=ACCOUNTS, endpoints=endpoints))

    def login(self, name):
        return cookie_of(
            self.post("/api/login", {"name": name, "password": password_in(LISTED, name)})
        )

    def config(self, cookie, project="north"):
        feed = self.events(f"/projects/{project}/api/stream", cookie)
        try:
            return feed.read("config")
        finally:
            feed.close()

    def command(self, cookie, body, project="north"):
        return self.post(f"/projects/{project}/api/command", body, cookie)

    def save(self, cookie, **changes):
        config = self.config(cookie)
        return self.command(
            cookie,
            {
                "kind": "save",
                "revision": config["revision"],
                "project": {**config["project"], **changes},
            },
        )

    def publish(self, cookie, **changes):
        response = self.save(cookie, **changes)
        assert response.status_code == 200, response.text

    def start(self, cookie):
        return self.command(cookie, {"kind": "start", "revision": self.config(cookie)["revision"]})

    def status(self, cookie, project="north"):
        return self.get(f"/api/sequence-hosts/{project}", cookie).json()

    def assign(self, cookie, target, project="north"):
        return self.post(f"/api/sequence-hosts/{project}/assign", {"host": target}, cookie)

    def grant(self, cookie, client, project="north"):
        return self.post(f"/api/sequence-hosts/{project}/grants", {"client": client}, cookie)


class Switch:
    """Builds HostLinks that can be cut off, like pulling the network cable."""

    def __init__(self, origin) -> None:
        self.origin = origin
        self.offline = False
        self.asked = 0

    def __call__(self, token):
        switch = self

        class Link(HostLink):
            async def _post(self, path, body):
                switch.asked += 1
                if switch.offline:
                    raise LinkError("Cannot reach the UptimeHMI server")
                return await super()._post(path, body)

        return Link(self.origin, True, token)


def journal_rows(directory, project="north"):
    db = sqlite3.connect(directory / project / "station.sqlite")
    try:
        return list(db.execute("SELECT actor, action, detail FROM entries ORDER BY rowid"))
    finally:
        db.close()


def served_project(tmp_path):
    """A projects server with the project "north", for a `plant` fixture."""
    host = Host(tmp_path / "projects")
    loop = Loop()
    try:
        admin = host.login("admin")
        created = host.post(
            "/api/projects", {"action": "create", "id": "north", "name": "North"}, admin
        )
        assert created.status_code == 200
        yield host, loop, tmp_path
    finally:
        loop.close()
        host.close()


def pair_pc(host, loop, folder, switch, link, client="pc-1", name="Line PC"):
    pc = SequenceHost(
        folder, host.origin, client, link=switch, opc=lambda endpoints: link, name=name
    )
    token = host.post(
        "/api/sequence-hosts/clients", {"client": client, "name": name}, host.login("eng")
    )
    assert token.status_code == 200, token.text
    assert loop.run(pc.pair(token.json()["token"])) == {"client": client, "name": name}
    return pc
