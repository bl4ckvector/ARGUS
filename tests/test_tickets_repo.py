"""Tests for ticket CRUD in argus.db."""


def test_create_and_get_roundtrip(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "Test bug", "reporter": "alice"})
    assert t["id"].startswith("ZFX-")
    assert t["title"] == "Test bug"
    assert t["reporter"] == "alice"
    assert t["type"] == "Bug"
    assert t["status"] == "Backlog"
    assert t["priority"] == "Medium"
    assert isinstance(t["comments"], list)


def test_ticket_id_format(tmp_db):
    import re
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "ID test", "reporter": "alice"})
    # Expected format: ZFX-DDMMYYYY-NNN  e.g. ZFX-12052026-001
    assert re.fullmatch(r"ZFX-\d{8}-\d{3,}", t["id"]), f"Unexpected ID format: {t['id']}"


def test_sequential_ids_unique(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    ids = [db.create_ticket({"title": f"T{i}", "reporter": "alice"})["id"] for i in range(5)]
    assert len(ids) == len(set(ids))


def test_get_ticket_missing_returns_none(tmp_db):
    import argus.db as db
    assert db.get_ticket("ZFX-99999999-999") is None


def test_update_ticket_partial(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "Original", "reporter": "alice"})
    updated = db.update_ticket(t["id"], {"status": "In Progress", "priority": "High"})
    assert updated["status"] == "In Progress"
    assert updated["priority"] == "High"
    assert updated["title"] == "Original"  # unchanged


def test_update_ticket_missing_returns_none(tmp_db):
    import argus.db as db
    assert db.update_ticket("ZFX-99999999-999", {"status": "Done"}) is None


def test_update_ticket_ignores_immutable_fields(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "Immutable", "reporter": "alice"})
    updated = db.update_ticket(t["id"], {"id": "ZFX-99999999-000", "reporter": "hacker"})
    assert updated["id"] == t["id"]
    assert updated["reporter"] == "alice"


def test_delete_ticket(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "Delete me", "reporter": "alice"})
    assert db.delete_ticket(t["id"]) is True
    assert db.get_ticket(t["id"]) is None


def test_delete_ticket_missing_returns_false(tmp_db):
    import argus.db as db
    assert db.delete_ticket("ZFX-99999999-999") is False


def test_steps_to_reproduce_roundtrip(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({
        "title": "STR test",
        "reporter": "alice",
        "stepsToReproduce": "1. Open Maya\n2. Crash",
    })
    fetched = db.get_ticket(t["id"])
    assert fetched["stepsToReproduce"] == "1. Open Maya\n2. Crash"


def test_add_comment_and_retrieve(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    t = db.create_ticket({"title": "Comment test", "reporter": "alice"})
    result = db.add_comment(t["id"], "alice", "First comment")
    assert len(result["comments"]) == 1
    assert result["comments"][0]["author"] == "alice"
    assert result["comments"][0]["text"] == "First comment"


def test_add_comment_missing_ticket_returns_none(tmp_db):
    import argus.db as db
    assert db.add_comment("ZFX-99999999-999", "alice", "ghost comment") is None


def test_get_all_tickets_export(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    db.create_ticket({"title": "T1", "reporter": "alice"})
    db.create_ticket({"title": "T2", "reporter": "alice"})
    all_t = db.get_all_tickets()
    assert len(all_t) == 2
    assert all("comments" in t for t in all_t)
