"""
Tests for TICKET_FIELD_MAP and row serializers.
If a DB column is added without updating TICKET_FIELD_MAP, these tests fail.
"""


def test_every_db_column_is_in_field_map(tmp_db):
    """Every column in the tickets table must appear as a value in TICKET_FIELD_MAP."""
    from argus.db.mapping import TICKET_FIELD_MAP
    from argus.db.connection import get_connection
    conn = get_connection()
    cols = {row[1] for row in conn.execute("PRAGMA table_info(tickets)").fetchall()}
    conn.close()
    missing = cols - set(TICKET_FIELD_MAP.values())
    assert not missing, f"DB columns missing from TICKET_FIELD_MAP: {missing}"


def test_steps_to_reproduce_mapping(tmp_db):
    from argus.db.mapping import TICKET_FIELD_MAP
    assert TICKET_FIELD_MAP["stepsToReproduce"] == "steps_to_reproduce"


def test_update_fields_excludes_immutable(tmp_db):
    from argus.db.mapping import TICKET_UPDATE_FIELDS
    for key in ("id", "reporter", "created", "updated"):
        assert key not in TICKET_UPDATE_FIELDS, f"{key!r} must not be updatable"


def test_db_to_api_is_exact_inverse(tmp_db):
    from argus.db.mapping import TICKET_FIELD_MAP, TICKET_DB_TO_API
    for api_key, db_col in TICKET_FIELD_MAP.items():
        assert TICKET_DB_TO_API[db_col] == api_key


def test_row_to_ticket_contains_all_api_keys(tmp_db):
    import argus.db as db
    from argus.db.mapping import TICKET_FIELD_MAP
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "Mapping test", "reporter": "alice"})
    fetched = db.get_ticket(t["id"])
    for api_key in TICKET_FIELD_MAP:
        assert api_key in fetched, f"Missing API key: {api_key!r}"
    assert "comments" in fetched


def test_row_to_ticket_summary_has_comment_count_not_comments(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    db.create_ticket({"title": "Summary test", "reporter": "alice"})
    item = db.list_tickets()["items"][0]
    assert "commentCount" in item
    assert "comments" not in item


def test_row_to_comment_fields(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "Comment fields", "reporter": "alice"})
    ticket = db.add_comment(t["id"], "alice", "hi")
    assert set(ticket["comments"][0].keys()) == {"id", "author", "text", "date"}
