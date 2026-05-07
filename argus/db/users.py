"""User CRUD operations."""

import logging
from datetime import datetime

from config import DEFAULT_ROLE
from argus.db.connection import get_db, _with_retry

log = logging.getLogger("argus")


@_with_retry
def register_user(username: str, display_name: str = "", department: str = "") -> dict:
    """Register a new user or update last_seen. Called on every page load."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    display = display_name or username

    with get_db() as conn:
        existing = conn.execute(
            "SELECT username FROM users WHERE username = ?", (username,)
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE users SET last_seen = ? WHERE username = ?", (now, username)
            )
        else:
            conn.execute(
                """INSERT INTO users (username, display_name, department, role, created, last_seen)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (username, display, department, DEFAULT_ROLE, now, now),
            )

    return get_user(username)  # type: ignore[return-value]


def get_user(username: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return dict(row) if row else None


def get_all_users() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM users ORDER BY display_name ASC"
        ).fetchall()
        return [dict(r) for r in rows]


@_with_retry
def update_user_role(username: str, role: str) -> dict | None:
    if role not in ("artist", "td"):
        return None
    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE users SET role = ? WHERE username = ?", (role, username)
        )
        if cursor.rowcount == 0:
            return None
    return get_user(username)


@_with_retry
def update_user_profile(
    username: str,
    display_name: str | None = None,
    department: str | None = None,
) -> dict | None:
    user = get_user(username)
    if not user:
        return None
    with get_db() as conn:
        conn.execute(
            "UPDATE users SET display_name = ?, department = ? WHERE username = ?",
            (
                display_name if display_name is not None else user["display_name"],
                department if department is not None else user["department"],
                username,
            ),
        )
    return get_user(username)
