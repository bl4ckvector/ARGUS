"""Tests for Pydantic input validation on API endpoints."""

import pytest


@pytest.fixture(autouse=True)
def td_user(tmp_db):
    import argus.db as db
    db.register_user("tduser", "TD User", "Pipeline")
    db.update_user_role("tduser", "td")


TD = {"X-Argus-User": "tduser"}


def test_title_too_long_rejected(client):
    r = client.post("/api/tickets", json={"title": "x" * 201}, headers=TD)
    assert r.status_code == 422


def test_empty_title_rejected(client):
    r = client.post("/api/tickets", json={"title": ""}, headers=TD)
    assert r.status_code == 422


def test_description_too_long_rejected(client):
    r = client.post(
        "/api/tickets",
        json={"title": "OK", "description": "x" * 10_001},
        headers=TD,
    )
    assert r.status_code == 422


def test_steps_too_long_rejected(client):
    r = client.post(
        "/api/tickets",
        json={"title": "OK", "stepsToReproduce": "x" * 5_001},
        headers=TD,
    )
    assert r.status_code == 422


def test_comment_too_long_rejected(client, tmp_db):
    import argus.db as db
    t = db.create_ticket({"title": "T", "reporter": "tduser"})
    r = client.post(
        f"/api/tickets/{t['id']}/comments",
        json={"text": "x" * 5_001},
        headers=TD,
    )
    assert r.status_code == 422


def test_invalid_type_rejected(client):
    r = client.post("/api/tickets", json={"title": "OK", "type": "Incident"}, headers=TD)
    assert r.status_code == 422


def test_invalid_priority_rejected(client):
    r = client.post("/api/tickets", json={"title": "OK", "priority": "Urgent"}, headers=TD)
    assert r.status_code == 422


def test_invalid_status_rejected(client):
    r = client.post("/api/tickets", json={"title": "OK", "status": "Pending"}, headers=TD)
    assert r.status_code == 422


def test_invalid_due_date_rejected(client):
    r = client.post("/api/tickets", json={"title": "OK", "due": "31-12-2025"}, headers=TD)
    assert r.status_code == 422


def test_valid_due_date_accepted(client):
    r = client.post("/api/tickets", json={"title": "Due test", "due": "2025-12-31"}, headers=TD)
    assert r.status_code == 201
    assert r.json()["due"] == "2025-12-31"


def test_username_with_spaces_rejected(client):
    r = client.post("/api/auth/login", json={"username": "bad user"})
    assert r.status_code == 422


def test_username_valid_chars_accepted(client):
    import argus.db as db
    db.register_user("valid.user_name-123", "Valid User", "Pipeline")
    r = client.post("/api/auth/login", json={"username": "valid.user_name-123"})
    assert r.status_code == 200
