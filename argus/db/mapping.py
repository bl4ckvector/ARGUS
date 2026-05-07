"""Field mapping between API camelCase names and DB snake_case column names."""

import sqlite3

# Full ticket field map: API camelCase -> DB snake_case.
# Single source of truth — adding a field requires one entry here only.
TICKET_FIELD_MAP: dict[str, str] = {
    "id":               "id",
    "title":            "title",
    "type":             "type",
    "priority":         "priority",
    "department":       "department",
    "status":           "status",
    "assignee":         "assignee",
    "reporter":         "reporter",
    "description":      "description",
    "shot":             "shot",
    "dcc":              "dcc",
    "stepsToReproduce": "steps_to_reproduce",
    "due":              "due",
    "created":          "created",
    "updated":          "updated",
}

# Fields allowed in update_ticket() — everything except immutable keys.
TICKET_UPDATE_FIELDS: dict[str, str] = {
    k: v for k, v in TICKET_FIELD_MAP.items()
    if k not in ("id", "reporter", "created", "updated")
}

# Reverse map: DB column -> API camelCase.
TICKET_DB_TO_API: dict[str, str] = {v: k for k, v in TICKET_FIELD_MAP.items()}


def row_to_ticket(row: sqlite3.Row, comments: list | None = None) -> dict:
    """Full ticket dict including all comments (used for single-ticket fetch)."""
    d = dict(row)
    result = {api_key: d[db_col] for api_key, db_col in TICKET_FIELD_MAP.items() if db_col in d}
    result["comments"] = comments if comments is not None else []
    return result


def row_to_ticket_summary(row: sqlite3.Row, comment_count: int = 0) -> dict:
    """List-view ticket: no comment bodies, just a count."""
    d = dict(row)
    result = {api_key: d[db_col] for api_key, db_col in TICKET_FIELD_MAP.items() if db_col in d}
    result["commentCount"] = comment_count
    return result


def row_to_comment(row: sqlite3.Row) -> dict:
    return {
        "id":     row["id"],
        "author": row["author"],
        "text":   row["text"],
        "date":   row["created"],
    }
