"""Password hashing and demo session tokens.

Passwords are hashed with PBKDF2-HMAC-SHA256 from the Python standard
library (600,000 iterations, per-encryption random salt). stdlib is used
deliberately: it avoids a native bcrypt/argon2 wheel dependency during
teaching, while still demonstrating salted, slow, one-way hashing.
In a real system prefer argon2id via a maintained library.

Session tokens: the client receives a random token once; only its SHA-256
hash is stored in the database, so a database leak does not leak usable
tokens.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets


def hash_password(password: str, iterations: int) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations, dklen=32
    )
    return "pbkdf2_sha256${}${}${}".format(
        iterations,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(derived).decode("ascii"),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations_s, salt_b64, hash_b64 = stored.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iterations_s)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
    except (ValueError, TypeError):
        return False
    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations, dklen=len(expected)
    )
    return hmac.compare_digest(candidate, expected)


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
