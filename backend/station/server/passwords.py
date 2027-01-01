"""Check values for passwords: they recognise a password without holding it.

The server keeps only these for its accounts, and a client PC gets them for the people who may use
its screens while the server is off."""

import base64
import hashlib
import hmac
import secrets

_COST = {"n": 2**14, "r": 8, "p": 1}
_KEY_BYTES = 64


def check_value(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, **_COST)
    return _text(salt, key)


def _text(salt: bytes, key: bytes) -> str:
    return ".".join(base64.b64encode(part).decode() for part in (salt, key))


# Belongs to no password. Checking against it takes as long as a real check, so the time of an
# answer does not tell whether a name exists.
NO_PASSWORD = _text(bytes(16), bytes(_KEY_BYTES))


def _parts(check: str) -> tuple[bytes, bytes] | None:
    salt, _, key = check.partition(".")
    try:
        seed, known = base64.b64decode(salt, validate=True), base64.b64decode(key, validate=True)
    except ValueError:
        return None
    return (seed, known) if seed and len(known) == _KEY_BYTES else None


def is_check_value(text: object) -> bool:
    return isinstance(text, str) and _parts(text) is not None


def matches(check: str, password: str) -> bool:
    parts = _parts(check)
    if parts is None:
        return False
    salt, known = parts
    return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=salt, **_COST), known)
