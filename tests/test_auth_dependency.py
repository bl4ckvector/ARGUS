"""Tests for require_user and require_td FastAPI dependencies."""

import pytest


def _seed(username: str, role: str = "artist") -> None:
    import argus.db as db
    db.register_user(username, username.capitalize(), "Pipeline")
    if role == "td":
        db.update_user_role(username, "td")


def test_missing_header_returns_401(client):
    r = client.post("/api/tickets", json={"title": "no auth"})
    assert r.status_code == 401
    assert "X-Argus-User" in r.json()["detail"]


def test_unknown_user_returns_401(client):
    r = client.post(
        "/api/tickets",
        json={"title": "ghost"},
        headers={"X-Argus-User": "ghost"},
    )
    assert r.status_code == 401


def test_artist_on_td_delete_returns_403(client, tmp_db):
    _seed("artist1")
    r = client.delete("/api/tickets/ZFX-12052026-001", headers={"X-Argus-User": "artist1"})
    assert r.status_code == 403


def test_td_reaches_delete_endpoint(client, tmp_db):
    _seed("tduser", role="td")
    r = client.delete("/api/tickets/ZFX-99999999-999", headers={"X-Argus-User": "tduser"})
    assert r.status_code == 404  # 404 not 403 — auth passed


def test_td_cannot_demote_themselves(client, tmp_db):
    _seed("tduser", role="td")
    r = client.patch(
        "/api/users/tduser/role",
        json={"role": "artist"},
        headers={"X-Argus-User": "tduser"},
    )
    assert r.status_code == 403


def test_artist_cannot_edit_others_ticket(client, tmp_db):
    import argus.db as db
    _seed("alice")
    _seed("bob")
    t = db.create_ticket({"title": "Alice ticket", "reporter": "alice"})
    r = client.patch(
        f"/api/tickets/{t['id']}",
        json={"status": "Done"},
        headers={"X-Argus-User": "bob"},
    )
    assert r.status_code == 403


def test_artist_can_edit_own_ticket(client, tmp_db):
    import argus.db as db
    _seed("alice")
    t = db.create_ticket({"title": "Alice ticket", "reporter": "alice"})
    r = client.patch(
        f"/api/tickets/{t['id']}",
        json={"status": "Done"},
        headers={"X-Argus-User": "alice"},
    )
    assert r.status_code == 200


def test_td_can_edit_others_ticket(client, tmp_db):
    import argus.db as db
    _seed("alice")
    _seed("tduser", role="td")
    t = db.create_ticket({"title": "Alice ticket", "reporter": "alice"})
    r = client.patch(
        f"/api/tickets/{t['id']}",
        json={"status": "Done"},
        headers={"X-Argus-User": "tduser"},
    )
    assert r.status_code == 200


def test_artist_cannot_update_others_profile(client, tmp_db):
    _seed("alice")
    _seed("bob")
    r = client.patch(
        "/api/users/alice",
        json={"display_name": "Hacked"},
        headers={"X-Argus-User": "bob"},
    )
    assert r.status_code == 403


def test_artist_can_update_own_profile(client, tmp_db):
    _seed("alice")
    r = client.patch(
        "/api/users/alice",
        json={"display_name": "Alice Updated"},
        headers={"X-Argus-User": "alice"},
    )
    assert r.status_code == 200
    assert r.json()["display_name"] == "Alice Updated"
