"""What is private in this installation: read from its settings, only to take it out of a report."""

import contextlib
import json
import os
import socket
import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from station.opc.identity import logins
from station.storage.files import load_json
from station.support.scrub import Scrubber

_ADDRESS_KEYS = {"address", "endpoint", "host", "url"}


def _strings(value: Any, keys: set[str], wanted: bool = False) -> Iterator[str]:
    """The texts under one of `keys` in a JSON value."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _strings(item, keys, key in keys)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item, keys, wanted)
    elif isinstance(value, str) and wanted:
        yield value


def _saved_project(folder: Path) -> dict[str, Any]:
    file = (folder / "station.sqlite").resolve()
    with contextlib.suppress(sqlite3.Error, ValueError, OSError):
        with contextlib.closing(
            sqlite3.connect(f"{file.as_uri()}?mode=ro", uri=True, timeout=1)
        ) as db:
            row = db.execute("SELECT payload FROM settings WHERE key = 'project'").fetchone()
        project = json.loads(row[0]) if row else {}
        return project if isinstance(project, dict) else {}
    return {}


def project_folders(base: Path) -> list[Path]:
    projects = base / "data" / "projects"
    if not projects.is_dir():
        return []
    return sorted(p for p in projects.iterdir() if p.is_dir() and not p.name.startswith("."))


def scrubber(base: Path) -> Scrubber:
    users, passwords = {os.environ.get("USERNAME", "")}, set()
    for file in (base / "server" / "server.json", base / "data" / "accounts.json"):
        accounts = load_json(file).get("accounts")
        for name, account in accounts.items() if isinstance(accounts, dict) else ():
            users.add(name)
            for key in ("password", "passwordHash"):
                if isinstance(account, dict) and isinstance(account.get(key), str):
                    passwords.add(account[key])
    projects, plcs = set(), set()
    for folder in project_folders(base):
        projects.add(folder.name)
        saved = _saved_project(folder)
        if isinstance(saved.get("name"), str):
            projects.add(saved["name"])
        # Host names. Addresses in numbers and URLs are recognised anyway.
        for text in _strings(saved, _ADDRESS_KEYS):
            host = text.split("://")[-1].split("/")[0].split(":")[0]
            if host and " " not in host and any(c.isalpha() for c in host):
                plcs.add(host)
        for login in logins(folder / "opc-client").values():
            users.add(login["name"])
            passwords.add(login["password"])
    client = load_json(base / "client" / "client.json")
    machine = client.get("machine")
    names = {
        "user": users,
        "pc": {os.environ.get("COMPUTERNAME", ""), socket.gethostname()},
        "project": projects | ({machine} if isinstance(machine, str) else set()),
        "address": plcs - {"localhost"},
    }
    return Scrubber(names, passwords)
