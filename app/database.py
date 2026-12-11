"""SQLite persistence via the standard library.

SQLite is appropriate for this small demo (single container, ephemeral
staging data). Production banking systems would use a managed relational
database with migrations, encryption at rest, and backups.
"""

from __future__ import annotations

import sqlite3
import time
from contextlib import closing
from pathlib import Path


def connect(database_path: str) -> sqlite3.Connection:
    Path(database_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(database_path: str) -> None:
    with closing(connect(database_path)) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL
            );
            """
        )
        conn.commit()


def ping(database_path: str) -> bool:
    try:
        with closing(connect(database_path)) as conn:
            conn.execute("SELECT 1").fetchone()
        return True
    except sqlite3.Error:
        return False


def create_user(database_path: str, email: str, password_hash: str) -> int | None:
    """Return new user id, or None if the email already exists."""
    try:
        with closing(connect(database_path)) as conn:
            cursor = conn.execute(
                "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
                (email, password_hash, int(time.time())),
            )
            conn.commit()
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError:
        return None


def get_user_by_email(database_path: str, email: str) -> sqlite3.Row | None:
    with closing(connect(database_path)) as conn:
        return conn.execute(
            "SELECT id, email, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()


def create_session(database_path: str, token_hash: str, user_id: int, ttl: int) -> None:
    now = int(time.time())
    with closing(connect(database_path)) as conn:
        conn.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at, expires_at)"
            " VALUES (?, ?, ?, ?)",
            (token_hash, user_id, now, now + ttl),
        )
        conn.commit()


def get_session_user(database_path: str, token_hash: str) -> sqlite3.Row | None:
    now = int(time.time())
    with closing(connect(database_path)) as conn:
        return conn.execute(
            """
            SELECT u.id, u.email FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ? AND s.expires_at > ?
            """,
            (token_hash, now),
        ).fetchone()
