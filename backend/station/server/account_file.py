"""The file that keeps the accounts: `server/server.json`, or `data/accounts.json`."""

import json
import logging
from pathlib import Path

from station.core import wire
from station.server.config import Account, accounts_from
from station.storage.files import save_json

log = logging.getLogger("uptime_hmi")


def write_accounts(file: Path, accounts: dict[str, Account]) -> None:
    """Replace the `accounts` map in the file, keeping its other settings."""
    settings = wire.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
    if not isinstance(settings, dict):
        raise RuntimeError("Server settings file is not a JSON object")
    settings["accounts"] = {
        name: {
            "role": account.role,
            "passwordHash": account.check,
            **({"projects": account.projects} if account.projects else {}),
        }
        for name, account in accounts.items()
    }
    save_json(file, settings)


def hash_passwords(file: Path) -> None:
    """Replace passwords in plain text, from an older version or typed by hand, by their hash.
    Accounts that are not valid stay as they are, and the server names the problem when it starts.
    """
    settings = json.loads(file.read_text(encoding="utf-8"))
    held = settings.get("accounts") if isinstance(settings, dict) else None
    if not isinstance(held, dict):
        return
    if all(wire.field(entry, "password") is None for entry in held.values()):
        return
    try:
        accounts = accounts_from(json.dumps(held))
    except ValueError:
        return
    try:
        write_accounts(file, accounts)
    except OSError as error:
        log.warning("The passwords in %s are still in plain text: %s", file, error)
