"""Who may use this PC's own screens while the server is off.

People who used the project here before. They go on without signing in when their window moves over
from the server, or sign in with the password they have there. Setting up a project needs the
server, so an engineer works here as an operator."""

import secrets
from typing import Any

from station.core import wire
from station.server.config import Account
from station.server.sessions import Sessions

_KEY_MS = 8 * 3600_000
# Without any known person nobody can sign in, which is not the same as asking nobody to.
_NOBODY = {"\0": Account("", "viewer")}
_ANYONE = "Local operator"


def _role(role: str) -> str:
    return "operator" if role in ("engineer", "admin") else role


class People(Sessions):
    def __init__(self) -> None:
        super().__init__(_NOBODY, tls=False, managed=True)
        # This PC may run a projects server too; the two must not end each other's sessions.
        self.cookie = "uptime_hmi-this-pc"
        self._open: list[str] = []
        self._keys: dict[str, tuple[dict[str, Any], int]] = {}

    def follow(self, copies: dict[str, list[dict[str, str]] | None]) -> None:
        """Take over the people of each project; None means the server asks nobody to sign in."""
        self._open = [project for project, users in copies.items() if users is None]
        found: dict[str, Account] = {}
        for project, users in copies.items():
            for user in users or []:
                held = found.get(user["name"])
                projects = [*(held.projects or [] if held else []), project]
                found[user["name"]] = Account(user["check"], _role(user["role"]), projects)
        self.accounts = found or _NOBODY
        for token, (user, _) in list(self._sessions.items()):
            if user["name"] != _ANYONE and user["name"] not in found:
                del self._sessions[token]

    def user(self, token: str) -> dict[str, Any] | None:
        found = super().user(token)
        if found is None and self._open:
            found = {"name": _ANYONE, "role": "operator", "projects": self._open}
        return {**found, "local": False, "thisPc": True} if found else None

    def key(self, user: dict[str, Any], project: str) -> str:
        """Lets the window of someone the server knows go on here without a password."""
        now = wire.now()
        self._keys = {key: held for key, held in self._keys.items() if held[1] > now}
        key = secrets.token_urlsafe(32)
        going_on = {"name": user["name"], "role": _role(user["role"]), "projects": [project]}
        self._keys[key] = (going_on, now + _KEY_MS)
        return key

    def go_on(self, key: Any) -> str | None:
        """The session cookie for a key, None when it is not valid."""
        held = self._keys.get(key) if isinstance(key, str) else None
        if held is None or held[1] < wire.now():
            return None
        return self.open_session(held[0])
