"""User CRUD operations."""

import logging
from datetime import datetime

import bcrypt

from config import DEFAULT_ROLE, TD_DEPARTMENTS
from argus.db.connection import get_db, _with_retry

log = logging.getLogger("argus")


@_with_retry
def register_user(username: str, display_name: str = "", department: str = "") -> dict:
    """Register a new user or update last_seen. Called on every page load."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    display = display_name or username
    role = "td" if department in TD_DEPARTMENTS else DEFAULT_ROLE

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
                (username, display, department, role, now, now),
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
    discord_id: str | None = None,
) -> dict | None:
    user = get_user(username)
    if not user:
        return None
    with get_db() as conn:
        conn.execute(
            "UPDATE users SET display_name = ?, department = ?, discord_id = ? WHERE username = ?",
            (
                display_name if display_name is not None else user["display_name"],
                department   if department   is not None else user["department"],
                discord_id   if discord_id   is not None else user.get("discord_id"),
                username,
            ),
        )
    return get_user(username)


def has_password(username: str) -> bool:
    """Return True if this user has a password hash set."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username.strip().lower(),),
        ).fetchone()
    return bool(row and row["password_hash"])


def verify_password(username: str, password: str) -> bool:
    """Return True if the supplied password matches the stored hash."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username.strip().lower(),),
        ).fetchone()
    if not row or not row["password_hash"]:
        return False
    return bcrypt.checkpw(password.encode(), row["password_hash"].encode())


@_with_retry
def set_password(username: str, password: str) -> bool:
    """Hash and store a password for a user. Returns True if the user exists."""
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE users SET password_hash = ? WHERE username = ?",
            (hashed, username.strip().lower()),
        )
        return cur.rowcount > 0


def sync_from_directory(employees: list[dict]) -> dict:
    """Register any directory employee not yet in the users table.

    Existing users are untouched — their role, discord_id, and password are preserved.
    Returns a summary: {"added": int, "skipped": int, "total": int}.
    """
    added = 0
    skipped = 0
    for emp in employees:
        username = (emp.get("username") or "").strip().lower()
        if not username:
            continue
        existing = get_user(username)
        if existing:
            skipped += 1
        else:
            register_user(
                username=username,
                display_name=emp.get("display_name") or username,
                department=emp.get("department") or "",
            )
            added += 1
    return {"added": added, "skipped": skipped, "total": added + skipped}
