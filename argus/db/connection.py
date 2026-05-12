"""Connection helpers, context manager, retry decorator, and schema init."""

import functools
import logging
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from config import DB_PATH

log = logging.getLogger("argus")


def _with_retry(fn):
    """Retry a DB write on SQLite BUSY/LOCKED (3 attempts, 100ms backoff)."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                return fn(*args, **kwargs)
            except sqlite3.OperationalError as exc:
                if "database is locked" in str(exc).lower():
                    last_exc = exc
                    time.sleep(0.1 * (attempt + 1))
                else:
                    raise
        raise last_exc  # type: ignore[misc]
    return wrapper


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    """Context manager: open connection, commit on success, rollback on error."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        log.exception("Database error, rolling back")
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create tables and indexes if they don't exist. Safe to call on every startup."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tickets (
                id                 TEXT PRIMARY KEY,
                title              TEXT NOT NULL,
                type               TEXT NOT NULL DEFAULT 'Bug',
                priority           TEXT NOT NULL DEFAULT 'Medium',
                department         TEXT NOT NULL DEFAULT 'Pipeline',
                status             TEXT NOT NULL DEFAULT 'Backlog',
                assignee           TEXT DEFAULT 'Unassigned',
                reporter           TEXT NOT NULL,
                description        TEXT DEFAULT '',
                shot               TEXT DEFAULT '',
                dcc                TEXT DEFAULT 'N/A',
                steps_to_reproduce TEXT DEFAULT '',
                due                TEXT DEFAULT '',
                created            TEXT NOT NULL,
                updated            TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS comments (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
                author    TEXT NOT NULL,
                text      TEXT NOT NULL,
                created   TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS users (
                username     TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                department   TEXT DEFAULT '',
                role         TEXT NOT NULL DEFAULT 'artist',
                created      TEXT NOT NULL,
                last_seen    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS counters (
                name TEXT PRIMARY KEY,
                val  INTEGER NOT NULL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_tickets_status     ON tickets(status);
            CREATE INDEX IF NOT EXISTS idx_tickets_department ON tickets(department);
            CREATE INDEX IF NOT EXISTS idx_tickets_reporter   ON tickets(reporter);
            CREATE INDEX IF NOT EXISTS idx_tickets_assignee   ON tickets(assignee);
            CREATE INDEX IF NOT EXISTS idx_comments_ticket    ON comments(ticket_id);

            CREATE TABLE IF NOT EXISTS attachments (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id   TEXT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
                filename    TEXT NOT NULL,
                orig_name   TEXT NOT NULL,
                mime_type   TEXT NOT NULL,
                size        INTEGER NOT NULL,
                uploaded_by TEXT NOT NULL,
                created     TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_attachments_ticket ON attachments(ticket_id);
        """)
        conn.execute("INSERT OR IGNORE INTO counters (name, val) VALUES ('ticket_seq', 0)")
        conn.execute(
            """UPDATE counters
               SET val = (SELECT COALESCE(MAX(CAST(SUBSTR(id, 14) AS INTEGER)), 0) FROM tickets WHERE id LIKE 'ZFX-________-%')
               WHERE name = 'ticket_seq'
               AND val < (SELECT COALESCE(MAX(CAST(SUBSTR(id, 14) AS INTEGER)), 0) FROM tickets WHERE id LIKE 'ZFX-________-%')"""
        )

    # Schema migrations — idempotent
    with get_db() as conn:
        try:
            conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
        except sqlite3.OperationalError:
            pass  # column already exists

    with get_db() as conn:
        try:
            conn.execute("ALTER TABLE users ADD COLUMN discord_id TEXT")
        except sqlite3.OperationalError:
            pass  # column already exists

    log.info("Database initialized at: %s", DB_PATH)
