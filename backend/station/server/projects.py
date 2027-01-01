"""Projects server: a supervisor that runs each project station in its own worker process.

The supervisor owns sign-in, the project list and the public port. Each running project is a
`station.server.worker` process on loopback; station requests are forwarded to it with the caller's
identity. A worker that exits unexpectedly is restarted, up to a limit.
"""

import asyncio
import logging
import os
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import Response

from station.core import wire
from station.datalog import install_datalog
from station.runtime.app import secure_app
from station.sequences.host_routes import install_sequence_hosts
from station.server.account_file import write_accounts
from station.server.administer import administer
from station.server.clients import install_clients
from station.server.config import ROLES, Account, valid_account_name
from station.server.forward import bridge, forward
from station.server.manager import Manager
from station.server.passwords import check_value
from station.server.plc_access import install_plc_access
from station.server.problem_report import install_problem_report
from station.server.project_folder import install_project_folders
from station.server.replies import Json, Reply, json_body, redirect
from station.server.sessions import Identity, Sessions, can_engineer
from station.server.signin_log import install_signin_log
from station.server.tag_share import install_tag_share
from station.server.usage_ping import UsagePing, install_usage_ping
from station.server.web import asset_route, client_file
from station.server.worker_link import NotRunning
from station.sync.config import is_safe_id

log = logging.getLogger("uptime_hmi")
_PAGE = re.compile(r"[a-z0-9_-]{1,40}")
_STOPPED_STREAM = "retry: 2500\nevent: stopped\ndata: {}\n\n"


def create_projects_app(
    directory: str | os.PathLike[str],
    *,
    accounts: dict[str, Account] | None = None,
    tls: bool = False,
    endpoints: str | None = None,
    accounts_file: Path | None = None,
    resume: bool = True,
    ping_url: str | None = None,
) -> FastAPI:
    """`resume` starts the projects that ran when the server last stopped. Without a `ping_url` the
    server sends no usage ping."""
    manager = Manager(directory, endpoints)
    sessions = Sessions(accounts, tls, managed=True)
    ping = UsagePing(Path(directory).parent / "usage-ping.json", ping_url)

    @asynccontextmanager
    async def lifetime(_: FastAPI) -> AsyncIterator[None]:
        # In the background: the projects page answers while a long list of projects starts.
        recovery = asyncio.create_task(manager.recover()) if resume else None
        app.state.log_cover.start()
        manager.folders.start()
        manager.uptime.start()
        ping.start()
        app.state.tag_share.start()
        try:
            yield
        finally:
            manager.closing_soon = True
            await ping.stop()
            await app.state.tag_share.stop()
            await manager.folders.stop()
            await manager.uptime.stop()
            if recovery:
                await asyncio.gather(recovery, return_exceptions=True)
            await asyncio.to_thread(app.state.log_cover.stop)
            await asyncio.to_thread(app.state.server_logs.stop)
            try:
                await manager.close()
            except RuntimeError as error:
                log.error("%s", error)

    app = secure_app(lifetime, tls)
    app.state.manager = manager

    @app.exception_handler(NotRunning)
    async def not_running(request: Request, _: NotRunning) -> Response:
        if request.method == "GET" and request.url.path.endswith("/api/stream"):
            return Response(_STOPPED_STREAM, media_type="text/event-stream")
        return Json("Project is not running.", 409)

    @app.get("/")
    async def home() -> Response:
        return redirect("/projects")

    @app.get("/projects")
    async def index() -> Response:
        return client_file()

    @app.get("/projects/{project_id}/")
    @app.get("/projects/{project_id}/panel")
    @app.get("/projects/{project_id}/designer")
    async def panel(project_id: str) -> Response:
        if not _PAGE.fullmatch(project_id):
            raise Reply(404, "Not found")
        return client_file()

    asset_route(app)
    sessions.routes(app)
    install_datalog(app, manager, sessions)
    hosts = install_sequence_hosts(app, manager, sessions)
    install_clients(app, manager, sessions)
    install_plc_access(app, manager, sessions)
    install_project_folders(app, manager, sessions)
    hosts.shared_tags = install_tag_share(app, manager, sessions).delivered.get
    install_signin_log(app, Path(directory).parent / "sign-ins", sessions)
    install_usage_ping(app, ping, sessions)
    install_problem_report(app, Path(directory).parent.parent, manager, sessions)
    manager.record = sessions.record

    @app.api_route("/api/projects", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    async def projects(request: Request) -> Response:
        identity = sessions.identify(request)
        if manager.closing:
            raise Reply(503, "Projects server closing")
        if not can_engineer(identity.user) or identity.user.get("projects"):
            raise Reply(403, "Server engineer access required. Open your assigned panel URL.")
        if request.method == "GET":
            await manager.refresh()
            return Json([manager.listed(entry) for entry in manager.entries.values()])
        if request.method != "POST":
            raise Reply(405, "Method not allowed")
        return await administer(manager, request, identity.valid, identity.user)

    def listing() -> list[dict[str, Any]]:
        return [
            {"name": name, "role": account.role, "projects": account.projects}
            for name, account in sorted((sessions.accounts or {}).items())
        ]

    def apply(request: Request, changed: dict[str, Account], name: str) -> Response:
        if accounts_file is not None:
            write_accounts(accounts_file, changed)
        sessions.accounts = changed
        sessions.revoke(name, keep=sessions.token(request))
        return Json(listing())

    def writable(identity: Identity) -> dict[str, Account]:
        if not identity.valid():
            raise Reply(401, "Session expired")
        return dict(sessions.accounts or {})

    @app.get("/api/accounts")
    async def list_accounts(request: Request) -> Response:
        sessions.administrator(request)
        return Json(listing())

    @app.post("/api/accounts")
    async def save_account(request: Request) -> Response:
        identity = sessions.administrator(request)
        body = await json_body(request)
        current = writable(identity)
        name, role = wire.field(body, "name"), wire.field(body, "role")
        password, projects = wire.field(body, "password"), wire.field(body, "projects")
        if not valid_account_name(name):
            raise Reply(
                400, "Use 1–40 letters, digits, dots, underscores or hyphens for the username."
            )
        if role not in ROLES:
            raise Reply(400, f"Choose a role: {', '.join(ROLES)}")
        existing = current.get(name)
        if password in (None, "") and existing:
            check = existing.check
        elif not isinstance(password, str) or len(password) < 14:
            raise Reply(400, "Use a password of at least 14 characters.")
        else:
            check = check_value(password)
        if projects is not None and (
            not isinstance(projects, list)
            or any(not isinstance(item, str) or not is_safe_id(item) for item in projects)
        ):
            raise Reply(400, "Invalid project access list")
        if name == identity.user["name"] and (role != "admin" or projects):
            raise Reply(400, "You cannot remove your own admin access.")
        current[name] = Account(check, role, list(dict.fromkeys(projects)) if projects else None)
        if not any(
            account.role == "admin" and not account.projects for account in current.values()
        ):
            first = "The first user must be an admin for all projects. It turns on sign-in."
            raise Reply(400, "Keep at least one admin account." if sessions.accounts else first)
        return apply(request, current, name)

    @app.delete("/api/accounts/{name}")
    async def delete_account(name: str, request: Request) -> Response:
        identity = sessions.administrator(request)
        current = writable(identity)
        if name not in current:
            raise Reply(404, "Unknown account")
        if name == identity.user["name"]:
            raise Reply(400, "You cannot delete your own account.")
        del current[name]
        if not any(account.role == "admin" for account in current.values()):
            raise Reply(400, "Keep at least one admin account.")
        return apply(request, current, name)

    @app.api_route(
        "/projects/{project_id}/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
    )
    async def station(project_id: str, path: str, request: Request) -> Response:
        identity = sessions.identify(request)
        if manager.closing:
            raise Reply(503, "Projects server closing")
        allowed = identity.user.get("projects")
        if allowed and project_id not in allowed:
            raise Reply(403, "Not assigned to this project")
        entry = manager.entries.get(project_id)
        if entry is None:
            raise Reply(404, "Unknown project")
        worker = entry.worker
        if worker is None:
            raise NotRunning
        return await forward(entry, worker, request, path, identity)

    @app.websocket("/projects/{project_id}/api/live")
    async def live(socket: WebSocket, project_id: str) -> None:
        try:
            identity = sessions.identify_cookie(socket.headers.get("cookie", ""))
        except Reply:
            await socket.close(code=4401)
            return
        allowed = identity.user.get("projects")
        if allowed and project_id not in allowed:
            await socket.close(code=4403)
            return
        entry = manager.entries.get(project_id)
        worker = None if entry is None else entry.worker
        if worker is None:
            await socket.close(code=4409)
            return
        await bridge(socket, worker, identity)

    return app
