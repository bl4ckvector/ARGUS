"""Ticket CRUD operations."""

import logging
from datetime import datetime

from argus.db.connection import get_db, _with_retry
from argus.db.mapping import TICKET_UPDATE_FIELDS, row_to_ticket, row_to_ticket_summary, row_to_comment

log = logging.getLogger("argus")


def list_tickets(
    limit: int = 100,
    offset: int = 0,
    status: str | None = None,
    department: str | None = None,
    assignee: str | None = None,
) -> dict:
    """Paginated ticket list with filters. Returns summary rows (no comment bodies)."""
    conditions: list[str] = []
    params: list = []

    if status:
        conditions.append("status = ?")
        params.append(status)
    if department:
        conditions.append("department = ?")
        params.append(department)
    if assignee:
        conditions.append("assignee = ?")
        params.append(assignee)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with get_db() as conn:
        total: int = conn.execute(
            f"SELECT COUNT(*) FROM tickets {where}", params
        ).fetchone()[0]

        tickets = conn.execute(
            f"SELECT * FROM tickets {where} ORDER BY created DESC LIMIT ? OFFSET ?",
            params + [limit, offset],
        ).fetchall()

        if not tickets:
            return {"items": [], "total": total, "limit": limit, "offset": offset}

        ticket_ids = [t["id"] for t in tickets]
        placeholders = ",".join("?" * len(ticket_ids))
        count_rows = conn.execute(
            f"SELECT ticket_id, COUNT(*) as cnt FROM comments "
            f"WHERE ticket_id IN ({placeholders}) GROUP BY ticket_id",
            ticket_ids,
        ).fetchall()
        counts = {r["ticket_id"]: r["cnt"] for r in count_rows}

    items = [row_to_ticket_summary(t, counts.get(t["id"], 0)) for t in tickets]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


def get_ticket(ticket_id: str) -> dict | None:
    """Full single-ticket fetch including all comments."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
        if not row:
            return None
        comments = conn.execute(
            "SELECT * FROM comments WHERE ticket_id = ? ORDER BY created ASC",
            (ticket_id,),
        ).fetchall()
        return row_to_ticket(row, [row_to_comment(c) for c in comments])


def get_all_tickets() -> list[dict]:
    """Full export: all tickets with all comments. Used only by export_json()."""
    with get_db() as conn:
        tickets = conn.execute(
            "SELECT * FROM tickets ORDER BY created DESC"
        ).fetchall()

        if not tickets:
            return []

        ticket_ids = [t["id"] for t in tickets]
        placeholders = ",".join("?" * len(ticket_ids))
        comments = conn.execute(
            f"SELECT * FROM comments WHERE ticket_id IN ({placeholders}) ORDER BY created ASC",
            ticket_ids,
        ).fetchall()

        comments_by_ticket: dict[str, list] = {}
        for c in comments:
            comments_by_ticket.setdefault(c["ticket_id"], []).append(row_to_comment(c))

        return [row_to_ticket(t, comments_by_ticket.get(t["id"], [])) for t in tickets]


@_with_retry
def create_ticket(data: dict) -> dict:
    """Insert a new ticket. ID is generated atomically within the same transaction."""
    now = datetime.now().strftime("%Y-%m-%d")

    with get_db() as conn:
        if data.get("id"):
            ticket_id = data["id"]
        else:
            conn.execute("UPDATE counters SET val = val + 1 WHERE name = 'ticket_seq'")
            num = conn.execute(
                "SELECT val FROM counters WHERE name = 'ticket_seq'"
            ).fetchone()["val"]
            date_str = datetime.now().strftime("%d%m%Y")
            ticket_id = f"ZFX-{date_str}-{num:03d}"

        conn.execute(
            """INSERT INTO tickets
               (id, title, type, priority, department, status, assignee,
                reporter, description, shot, dcc, steps_to_reproduce, due, created, updated)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                ticket_id,
                data["title"],
                data.get("type", "Bug"),
                data.get("priority", "Medium"),
                data.get("department", "Pipeline"),
                data.get("status", "Backlog"),
                data.get("assignee", "Unassigned"),
                data["reporter"],
                data.get("description", ""),
                data.get("shot", ""),
                data.get("dcc", "N/A"),
                data.get("stepsToReproduce", ""),
                data.get("due", ""),
                now,
                now,
            ),
        )

    return get_ticket(ticket_id)  # type: ignore[return-value]


@_with_retry
def update_ticket(ticket_id: str, data: dict) -> dict | None:
    """Partial update via a dynamic SET clause. Only whitelisted fields are written."""
    now = datetime.now().strftime("%Y-%m-%d")

    col_values = [
        (TICKET_UPDATE_FIELDS[k], v)
        for k, v in data.items()
        if k in TICKET_UPDATE_FIELDS
    ]
    if not col_values:
        return get_ticket(ticket_id)

    set_clause = ", ".join(f"{col} = ?" for col, _ in col_values)
    values = [v for _, v in col_values] + [now, ticket_id]

    with get_db() as conn:
        cursor = conn.execute(
            f"UPDATE tickets SET {set_clause}, updated = ? WHERE id = ?",
            values,
        )
        if cursor.rowcount == 0:
            return None

    return get_ticket(ticket_id)


@_with_retry
def delete_ticket(ticket_id: str) -> bool:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        return cursor.rowcount > 0
