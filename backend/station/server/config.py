"""The accounts, the address and the certificate a server starts with."""

import ipaddress
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from station.core import wire
from station.server.passwords import check_value, is_check_value
from station.sync.config import is_safe_id

ROLES = ("viewer", "operator", "engineer", "admin")


_ACCOUNT_NAME = re.compile(r"[\w.-]{1,40}", re.ASCII)


@dataclass(frozen=True)
class Account:
    # Recognises the password. The password itself is not kept.
    check: str
    role: str
    projects: list[str] | None = None


@dataclass(frozen=True)
class WebConfig:
    host: str
    port: int
    accounts: dict[str, Account] | None
    cert: str | None
    key: str | None

    @property
    def tls(self) -> bool:
        return self.cert is not None


def valid_account_name(name: Any) -> bool:
    return isinstance(name, str) and _ACCOUNT_NAME.fullmatch(name) is not None


def _check_from(account: Any) -> str | None:
    """From the password in plain text or from its hash. A password wins: somebody typed it there to
    replace the one they forgot."""
    if (password := wire.field(account, "password")) is not None:
        return check_value(password) if isinstance(password, str) and len(password) >= 14 else None
    hashed = wire.field(account, "passwordHash")
    return hashed if is_check_value(hashed) else None


def accounts_from(raw: str) -> dict[str, Account]:
    entries = wire.loads(raw)
    if not isinstance(entries, dict):
        raise ValueError("Expected an account map")
    accounts: dict[str, Account] = {}
    for name, account in entries.items():
        role, projects = wire.field(account, "role"), None
        check = _check_from(account)
        if not _ACCOUNT_NAME.fullmatch(name) or role not in ROLES or check is None:
            raise ValueError(
                "Invalid account. Provide a valid role and a password of at least 14 characters,"
                " or a passwordHash made by UptimeHMI."
            )
        if "projects" in account:
            projects = account["projects"]
            if (
                not isinstance(projects, list)
                or not projects
                or any(not isinstance(item, str) or not is_safe_id(item) for item in projects)
            ):
                raise ValueError("Invalid project access list")
        accounts[name] = Account(check, role, projects)
    if not accounts:
        raise ValueError("No accounts configured")
    return accounts


def ipv4(host: str) -> bool:
    try:
        ipaddress.IPv4Address(host)
    except ValueError:
        return False
    return host != "0.0.0.0"


def port(raw: str | None, default: int) -> int:
    try:
        value = float(raw) if raw else default
    except ValueError:
        value = -1
    if not wire.is_integer(value) or not 1 <= value <= 65535:
        raise ValueError("Provide a specific IPv4 address and valid port")
    return int(value)


def web_config(env: Mapping[str, str], managed: bool = False) -> WebConfig:
    host = env.get("UPTIME_HMI_HOST") or "127.0.0.1"
    listen = port(
        env.get("UPTIME_HMI_PROJECTS_PORT") if managed else env.get("UPTIME_HMI_PORT"),
        4188 if managed else 4178,
    )
    if not ipv4(host):
        raise ValueError("Provide a specific IPv4 address and valid port")
    accounts = accounts_from(env["UPTIME_HMI_ACCOUNTS"]) if env.get("UPTIME_HMI_ACCOUNTS") else None
    if not managed and accounts and any(account.projects for account in accounts.values()):
        raise ValueError("Project access lists require the projects server")
    cert, key = env.get("UPTIME_HMI_CERT") or None, env.get("UPTIME_HMI_KEY") or None
    if bool(cert) != bool(key):
        raise ValueError("Configure both certificate and key")
    for file in (cert, key):
        if file and not Path(file).is_file():
            raise ValueError(f"Cannot read {file}")
    if host != "127.0.0.1" and (not cert or not accounts):
        raise ValueError(
            "LAN mode requires UPTIME_HMI_ACCOUNTS, UPTIME_HMI_CERT and UPTIME_HMI_KEY"
        )
    if cert and not accounts:
        raise ValueError("Configure accounts for HTTPS mode")
    return WebConfig(host, listen, accounts, cert, key)
