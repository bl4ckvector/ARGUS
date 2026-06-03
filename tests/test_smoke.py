"""
Full lifecycle smoke test: login -> create -> comment -> update -> export -> delete -> re-import.
"""


def test_full_lifecycle(client, tmp_db):
    import argus.db as db

    # 1. Pre-register alice (simulates directory sync) then login
    db.register_user("alice", "Alice Liddell", "Pipeline")
    r = client.post("/api/auth/login", json={"username": "alice"})
    assert r.status_code == 200
    assert r.json()["username"] == "alice"

    db.update_user_role("alice", "td")

    # 2. Create ticket
    r = client.post(
        "/api/tickets",
        json={
            "title": "Houdini FX sim freezing",
            "type": "Bug",
            "priority": "High",
            "department": "FX",
            "dcc": "Houdini",
            "stepsToReproduce": "1. Open scene\n2. Press play",
        },
        headers={"X-Argus-User": "alice"},
    )
    assert r.status_code == 201
    tid = r.json()["id"]
    assert r.json()["stepsToReproduce"] == "1. Open scene\n2. Press play"

    # 3. Add comment (author comes from header, not body)
    r = client.post(
        f"/api/tickets/{tid}/comments",
        json={"text": "Reproduced on Houdini 20.5"},
        headers={"X-Argus-User": "alice"},
    )
    assert r.status_code == 200
    comments = r.json()["comments"]
    assert len(comments) == 1
    assert comments[0]["author"] == "alice"

    # 4. Update status
    r = client.patch(
        f"/api/tickets/{tid}",
        json={"status": "In Progress"},
        headers={"X-Argus-User": "alice"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "In Progress"

    # 5. Paginated list reflects update
    body = client.get("/api/tickets?status=In+Progress").json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == tid
    assert body["items"][0]["commentCount"] == 1

    # 6. Export
    r = client.get("/api/export", headers={"X-Argus-User": "alice"})
    assert r.status_code == 200
    export = r.json()
    assert len(export["tickets"]) == 1
    assert export["tickets"][0]["stepsToReproduce"] == "1. Open scene\n2. Press play"

    # 7. Delete original
    r = client.delete(f"/api/tickets/{tid}", headers={"X-Argus-User": "alice"})
    assert r.status_code == 200
    assert client.get(f"/api/tickets/{tid}").status_code == 404

    # 8. Re-import
    r = client.post("/api/import", json=export, headers={"X-Argus-User": "alice"})
    assert r.status_code == 200
    assert r.json()["imported"] == 1

    # 9. Reimported ticket is intact
    r = client.get(f"/api/tickets/{tid}")
    assert r.status_code == 200
    reimported = r.json()
    assert reimported["title"] == "Houdini FX sim freezing"
    assert reimported["stepsToReproduce"] == "1. Open scene\n2. Press play"
    assert len(reimported["comments"]) == 1

    # 10. Duplicate import skips existing
    r = client.post("/api/import", json=export, headers={"X-Argus-User": "alice"})
    assert r.json()["imported"] == 0
