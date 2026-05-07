"""Tests for user CRUD in argus.db."""

import time


def test_register_creates_user(tmp_db):
    import argus.db as db
    u = db.register_user("alice", "Alice Liddell", "Pipeline")
    assert u["username"] == "alice"
    assert u["display_name"] == "Alice Liddell"
    assert u["department"] == "Pipeline"
    assert u["role"] == "artist"


def test_register_defaults_display_name_to_username(tmp_db):
    import argus.db as db
    u = db.register_user("bob")
    assert u["display_name"] == "bob"


def test_register_is_idempotent(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    u2 = db.register_user("alice", "Alice Renamed", "FX")
    assert u2["username"] == "alice"
    assert u2["role"] == "artist"


def test_get_user_missing_returns_none(tmp_db):
    import argus.db as db
    assert db.get_user("nobody") is None


def test_get_all_users_sorted_by_display_name(tmp_db):
    import argus.db as db
    db.register_user("z", "Zara", "Rigging")
    db.register_user("a", "Alice", "Pipeline")
    db.register_user("m", "Mike", "FX")
    names = [u["display_name"] for u in db.get_all_users()]
    assert names == sorted(names)


def test_update_role_to_td(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    u = db.update_user_role("alice", "td")
    assert u["role"] == "td"


def test_update_role_back_to_artist(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    db.update_user_role("alice", "td")
    u = db.update_user_role("alice", "artist")
    assert u["role"] == "artist"


def test_update_role_invalid_returns_none(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    assert db.update_user_role("alice", "admin") is None


def test_update_role_missing_user_returns_none(tmp_db):
    import argus.db as db
    assert db.update_user_role("nobody", "td") is None


def test_update_profile_display_name(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    u = db.update_user_profile("alice", display_name="Alice Smith")
    assert u["display_name"] == "Alice Smith"
    assert u["department"] == "Pipeline"


def test_update_profile_department(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    u = db.update_user_profile("alice", department="Lighting")
    assert u["department"] == "Lighting"
    assert u["display_name"] == "Alice"


def test_update_profile_missing_user_returns_none(tmp_db):
    import argus.db as db
    assert db.update_user_profile("nobody", display_name="X") is None
