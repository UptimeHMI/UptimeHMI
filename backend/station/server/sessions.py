"""Signing in and out, and who a request comes from."""

import re
import secrets
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import Response

from station.core import wire
from station.server.config import Account
from station.server.passwords import NO_PASSWORD, matches
from station.server.replies import Json, Reply, json_body

SESSION_MS = 8 * 3600_000


def can_engineer(user: Mapping[str, Any]) -> bool:
    """Admins hold every engineer permission on top of user management."""
    return user["role"] in ("engineer", "admin")


def is_admin(user: Mapping[str, Any]) -> bool:
    """An administrator, or the person at a server without accounts."""
    return user["role"] == "admin" or bool(user.get("local"))


@dataclass(frozen=True)
class Identity:
    user: dict[str, Any]
    valid: Callable[[], bool]


LOCAL_USER = {"name": "Local engineer", "role": "engineer", "local": True}


class Sessions:
    def __init__(
        self,
        accounts: dict[str, Account] | None,
        tls: bool,
        managed: bool,
        on_login: Callable[[dict[str, Any]], None] | None = None,
        on_logout: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.accounts = accounts
        self.managed = managed
        self.on_login = on_login
        self.on_logout = on_logout
        # Receives every sign-in, refused sign-in and sign-out, see `signin_log.py`.
        self.record: Callable[..., None] | None = None
        self.cookie = ("__Host-uptime_hmi" if tls else "uptime_hmi") + (
            "-projects" if managed else ""
        )
        self._flags = "; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if tls else "")
        self._sessions: dict[str, tuple[dict[str, Any], int]] = {}
        self._next_login = 0

    def open_session(self, user: dict[str, Any]) -> str:
        """Start a session; returns its cookie."""
        now = wire.now()
        self._sessions = {
            key: session for key, session in self._sessions.items() if session[1] > now
        }
        key = secrets.token_hex(32)
        self._sessions[key] = (user, now + SESSION_MS)
        return f"{self.cookie}={key}{self._flags}"

    def user(self, token: str) -> dict[str, Any] | None:
        if not self.accounts:
            return LOCAL_USER
        session = self._sessions.get(token)
        return session[0] if session and session[1] > wire.now() else None

    def revoke(self, name: str, keep: str = "") -> None:
        """End every session of `name` except the token `keep`, so changed access applies at once."""
        self._sessions = {
            key: session
            for key, session in self._sessions.items()
            if key == keep or session[0]["name"] != name
        }

    def token(self, request: Request) -> str:
        return self.token_from(request.headers.get("cookie", ""))

    def token_from(self, cookie: str) -> str:
        for part in re.split(r";\s*", cookie):
            if part.startswith(f"{self.cookie}="):
                return part.split("=")[1]
        return ""

    def identify_cookie(self, cookie: str) -> Identity:
        token = self.token_from(cookie)
        user = self.user(token)
        if user is None:
            raise Reply(401, "Sign in required")
        return Identity(user, lambda: self.user(token) is not None)

    def identify(self, request: Request) -> Identity:
        token = self.token(request)
        user = self.user(token)
        if user is None:
            raise Reply(401, "Sign in required")
        return Identity(user, lambda: self.user(token) is not None)

    def administrator(self, request: Request) -> Identity:
        """An admin, or the local engineer of a server without users."""
        identity = self.identify(request)
        if not is_admin(identity.user):
            raise Reply(403, "Admin access required")
        return identity

    def _record(self, event: str, request: Request, user: str | None, role: str | None) -> None:
        if self.record:
            address = request.client.host if request.client else None
            self.record(event, user=user, role=role, address=address)

    def routes(self, app: FastAPI) -> None:
        @app.post("/api/login")
        async def login(request: Request) -> Response:
            if not self.accounts:
                raise Reply(404, "Not found")
            body = await json_body(request)
            name, password = wire.field(body, "name"), wire.field(body, "password")
            if wire.now() < self._next_login:
                raise Reply(429, "Wait a moment before trying again")
            account = self.accounts.get(name) if isinstance(name, str) else None
            if (
                not isinstance(password, str)
                or not matches(account.check if account else NO_PASSWORD, password)
                or account is None
            ):
                self._next_login = wire.now() + 1500
                # An unknown name is not kept: people type their password there by mistake.
                known = name if account else None
                self._record("refused", request, known, account.role if account else None)
                raise Reply(401, "Invalid credentials")
            user: dict[str, Any] = {"name": name, "role": account.role, "local": False}
            if self.managed and account.projects:
                user["projects"] = account.projects
            cookie = self.open_session(user)
            if self.on_login:
                self.on_login(user)
            self._record("signed-in", request, name, account.role)
            return Json(self.user(self.token_from(cookie)), headers={"Set-Cookie": cookie})

        @app.post("/api/logout")
        async def logout(request: Request) -> Response:
            identity = self.identify(request)
            self._sessions.pop(self.token(request), None)
            if self.on_logout and not identity.user.get("local"):
                self.on_logout(identity.user)
            if not identity.user.get("local"):
                self._record("signed-out", request, identity.user["name"], identity.user["role"])
            return Json(None, headers={"Set-Cookie": f"{self.cookie}=; Max-Age=0{self._flags}"})

        @app.get("/api/me")
        async def me(request: Request) -> Response:
            return Json(self.identify(request).user)
