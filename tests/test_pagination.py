"""Tests for paginated GET /api/tickets with filters."""

import pytest


@pytest.fixture(autouse=True)
def seeded(tmp_db):
    """10 tickets: 6 Backlog/Pipeline, 4 In Progress/Lighting."""
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    for i in range(6):
        db.create_ticket({"title": f"Backlog {i}", "reporter": "alice",
                          "status": "Backlog", "department": "Pipeline"})
    for i in range(4):
        db.create_ticket({"title": f"InProg {i}", "reporter": "alice",
                          "status": "In Progress", "department": "Lighting"})


def test_default_returns_all(client):
    body = client.get("/api/tickets").json()
    assert body["total"] == 10
    assert len(body["items"]) == 10
    assert body["limit"] == 100
    assert body["offset"] == 0


def test_limit(client):
    body = client.get("/api/tickets?limit=3").json()
    assert len(body["items"]) == 3
    assert body["total"] == 10


def test_offset(client):
    body = client.get("/api/tickets?limit=3&offset=8").json()
    assert len(body["items"]) == 2
    assert body["total"] == 10


def test_offset_beyond_total(client):
    body = client.get("/api/tickets?offset=100").json()
    assert body["items"] == []
    assert body["total"] == 10


def test_filter_by_status(client):
    body = client.get("/api/tickets?status=Backlog").json()
    assert body["total"] == 6
    assert all(t["status"] == "Backlog" for t in body["items"])


def test_filter_by_department(client):
    body = client.get("/api/tickets?department=Lighting").json()
    assert body["total"] == 4
    assert all(t["department"] == "Lighting" for t in body["items"])


def test_filter_by_assignee(client, tmp_db):
    import argus.db as db
    tid = db.list_tickets()["items"][0]["id"]
    db.update_ticket(tid, {"assignee": "Special Artist"})
    body = client.get("/api/tickets?assignee=Special+Artist").json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == tid


def test_items_have_comment_count_not_comments(client):
    for item in client.get("/api/tickets").json()["items"]:
        assert "commentCount" in item
        assert "comments" not in item


def test_comment_count_is_accurate(client, tmp_db):
    import argus.db as db
    tid = db.list_tickets()["items"][0]["id"]
    db.add_comment(tid, "alice", "one")
    db.add_comment(tid, "alice", "two")
    items = client.get("/api/tickets").json()["items"]
    match = next(t for t in items if t["id"] == tid)
    assert match["commentCount"] == 2


def test_limit_zero_rejected(client):
    assert client.get("/api/tickets?limit=0").status_code == 422


def test_limit_over_max_rejected(client):
    assert client.get("/api/tickets?limit=501").status_code == 422
