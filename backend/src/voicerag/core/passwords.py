"""Salted scrypt password hashes. Plaintext passwords are never stored."""
from __future__ import annotations

import hashlib
import secrets

# 16 MiB per hash, which stays under OpenSSL's default memory cap.
_N, _R, _P = 2**14, 8, 1


def hash_password(password: str) -> str:
    """Return `scrypt$n$r$p$salt$digest` with a fresh random salt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Return True when the password matches a stored hash."""
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        expected = bytes.fromhex(digest)
        candidate = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
    except ValueError:
        return False
    return scheme == "scrypt" and secrets.compare_digest(candidate, expected)
