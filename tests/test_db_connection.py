"""Tests for get_db context manager, WAL mode, FK enforcement, and retry decorator."""

import sqlite3
from unittest.mock import patch

import pytest


def test_wal_mode(tmp_db):
    from argus.db.connection import get_connection
    conn = get_connection()
    mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    conn.close()
    assert mode == "wal"


def test_foreign_keys_enabled(tmp_db):
    from argus.db.connection import get_connection
    conn = get_connection()
    fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    conn.close()
    assert fk == 1


def test_get_db_commits_on_success(tmp_db):
    from argus.db.connection import get_db
    with get_db() as conn:
        conn.execute(
            "INSERT INTO users (username, display_name, role, created, last_seen) "
            "VALUES ('u1', 'U1', 'artist', '2024-01-01', '2024-01-01')"
        )
    with get_db() as conn:
        row = conn.execute("SELECT username FROM users WHERE username = 'u1'").fetchone()
    assert row is not None


def test_get_db_rolls_back_on_error(tmp_db):
    from argus.db.connection import get_db
    with pytest.raises(ValueError):
        with get_db() as conn:
            conn.execute(
                "INSERT INTO users (username, display_name, role, created, last_seen) "
                "VALUES ('rollback', 'RB', 'artist', '2024-01-01', '2024-01-01')"
            )
            raise ValueError("intentional")
    with get_db() as conn:
        row = conn.execute(
            "SELECT username FROM users WHERE username = 'rollback'"
        ).fetchone()
    assert row is None


def test_init_db_idempotent(tmp_db):
    from argus.db import init_db, get_user
    init_db()  # second call — first was in tmp_db fixture
    assert get_user("nobody") is None


def test_retry_retries_on_locked(tmp_db):
    from argus.db.connection import _with_retry

    calls = 0

    @_with_retry
    def flaky():
        nonlocal calls
        calls += 1
        if calls < 3:
            raise sqlite3.OperationalError("database is locked")
        return "ok"

    with patch("time.sleep"):
        result = flaky()

    assert result == "ok"
    assert calls == 3


def test_retry_reraises_after_max_attempts(tmp_db):
    from argus.db.connection import _with_retry

    @_with_retry
    def always_locked():
        raise sqlite3.OperationalError("database is locked")

    with patch("time.sleep"):
        with pytest.raises(sqlite3.OperationalError, match="database is locked"):
            always_locked()


def test_retry_does_not_retry_other_errors(tmp_db):
    from argus.db.connection import _with_retry

    calls = 0

    @_with_retry
    def other_error():
        nonlocal calls
        calls += 1
        raise sqlite3.OperationalError("no such table: xyz")

    with pytest.raises(sqlite3.OperationalError):
        other_error()

    assert calls == 1
