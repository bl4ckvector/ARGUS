"""Attachment CRUD operations."""

import logging
from datetime import datetime

from argus.db.connection import get_db, _with_retry

log = logging.getLogger("argus")


@_with_retry
def add_attachment(
    ticket_id: str,
    filename: str,
    orig_name: str,
    mime_type: str,
    size: int,
    uploaded_by: str,
) -> dict:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO attachments
               (ticket_id, filename, orig_name, mime_type, size, uploaded_by, created)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (ticket_id, filename, orig_name, mime_type, size, uploaded_by, now),
        )
        row_id = cur.lastrowid
    return get_attachment(row_id)  # type: ignore[return-value]


def get_attachment(attachment_id: int) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM attachments WHERE id = ?", (attachment_id,)
        ).fetchone()
        return dict(row) if row else None


def list_attachments(ticket_id: str) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM attachments WHERE ticket_id = ? ORDER BY created ASC",
            (ticket_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@_with_retry
def delete_attachment(attachment_id: int) -> bool:
    with get_db() as conn:
        cur = conn.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
        return cur.rowcount > 0
