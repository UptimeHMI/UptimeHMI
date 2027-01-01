"""What a client PC needs to run a project by itself: the project, its custom widgets, and who may
use the screens there while the server is off."""

import hashlib
import json
from pathlib import Path
from typing import Any

from station.core import wire
from station.sequences.visits import Visits
from station.server.folder_files import read_widgets, widgets_mark
from station.server.sessions import Sessions


class Documents:
    """The copies this server hands out. A PC asks for one when the digest it is told changed."""

    def __init__(self, manager: Any, sessions: Sessions, visits: Visits) -> None:
        self._manager = manager
        self._sessions = sessions
        self._visits = visits

    def _widgets(self, project: str) -> Path:
        return self._manager.directory / project / "widgets"

    def _users(self, project: str, client: str) -> list[dict[str, str]] | None:
        """The people who used this project on that PC, None while the server asks nobody to sign in.
        Only the check value of a password leaves the server, and only for them."""
        accounts = self._sessions.accounts
        if not accounts:
            return None
        return [
            {"name": name, "role": held.role, "check": held.check}
            for name in self._visits.known(client)
            if (held := accounts.get(name)) and (not held.projects or project in held.projects)
        ]

    def digest(self, project: str, client: str) -> str | None:
        """Changes with anything in the copy; None while the project does not run here."""
        live = self._manager.entries[project].live
        if not live:
            return None
        parts = [
            live["revision"],
            widgets_mark(self._widgets(project)),
            self._users(project, client),
        ]
        return hashlib.sha256(json.dumps(parts).encode()).hexdigest()

    def copy(self, project: str, client: str) -> dict[str, Any] | None:
        digest = self.digest(project, client)
        if digest is None:
            return None
        return {
            "digest": digest,
            "project": self._manager.entries[project].live["project"],
            "widgets": read_widgets(self._widgets(project)),
            "users": self._users(project, client),
            "at": wire.now(),
        }
