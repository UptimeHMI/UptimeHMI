"""Server mode: the settings of a new server, and the projects server itself."""

import json
import os
import socket
from pathlib import Path
from typing import Any

from station.client import pairing
from station.server.account_file import hash_passwords
from station.server.passwords import check_value
from station.storage.files import load_json, save_json

PASSWORD_LENGTH = 14


def server_file(base: Path) -> Path:
    return base / "server" / "server.json"


def setup_addresses() -> list[str]:
    return pairing.lan_addresses() or ["127.0.0.1"]


def create_server(base: Path, values: dict[str, Any]) -> str | None:
    """Store the settings and the first administrator, or say what is wrong with them."""
    host, port = str(values.get("host", "")).strip(), str(values.get("port", "")).strip()
    name, password = str(values.get("name", "")).strip(), str(values.get("password", ""))
    if load_json(server_file(base)):
        return "This server is set up already."
    if host != "127.0.0.1" and host not in setup_addresses():
        return "Choose one of this PC's addresses."
    if not port.isdecimal() or not 1 <= int(port) <= 65535:
        return "Enter a port between 1 and 65535."
    if len(password) < PASSWORD_LENGTH:
        return f"Use a password of at least {PASSWORD_LENGTH} characters."
    if password != values.get("confirm"):
        return "The passwords do not match."
    accounts = {name or "admin": {"role": "admin", "passwordHash": check_value(password)}}
    save_json(server_file(base), {"host": host, "port": int(port), "accounts": accounts})
    return None


def run_server(base: Path) -> None:
    config_file = server_file(base)
    config = load_json(config_file)
    if not config:
        raise SystemExit("Set up this server in the UptimeHMI window first.")
    hash_passwords(config_file)
    config = load_json(config_file)
    host, port = str(config["host"]), int(config["port"])
    identity = pairing.server_identity(base / "server" / "tls", host)
    os.environ.update(
        {
            "UPTIME_HMI_HOST": host,
            "UPTIME_HMI_PROJECTS_PORT": str(port),
            "UPTIME_HMI_ACCOUNTS": json.dumps(config["accounts"]),
            "UPTIME_HMI_CERT": str(identity.certificate),
            "UPTIME_HMI_KEY": str(identity.key),
        }
    )
    print(f"Server fingerprint (compare on each client): {identity.authority_fingerprint}")
    print(f"Accounts: {config_file}")
    try:
        pairing.serve_discovery(
            {
                "name": socket.gethostname(),
                "host": host,
                "port": port,
                "authority": identity.authority_fingerprint,
            }
        )
    except OSError:
        print("LAN discovery unavailable; clients can still connect by address.")
    config_file = config_file.resolve()
    os.chdir(base)
    from station.cli import projects

    projects(config_file)
