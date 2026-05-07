"""Comment operations."""

import logging
from datetime import datetime

from argus.db.connection import get_db, _with_retry
from argus.db.tickets import get_ticket

log = logging.getLogger("argus")


@_with_retry
def add_comment(ticket_id: str, author: str, text: str) -> dict | None:
    now = datetime.now().strftime("%Y-%m-%d")
    with get_db() as conn:
        row = conn.execute(
            "SELECT id FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
        if not row:
            return None
        conn.execute(
            "INSERT INTO comments (ticket_id, author, text, created) VALUES (?, ?, ?, ?)",
            (ticket_id, author, text, now),
        )
        conn.execute(
            "UPDATE tickets SET updated = ? WHERE id = ?", (now, ticket_id)
        )
    return get_ticket(ticket_id)
