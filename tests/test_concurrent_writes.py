"""
Verifies that concurrent ticket creation produces unique IDs.
The counters table serializes writes — no two threads get the same ID.
"""

import threading


def test_concurrent_creates_unique_ids(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")

    results: list[dict] = []
    errors: list[Exception] = []
    lock = threading.Lock()

    def create_one(i: int) -> None:
        try:
            t = db.create_ticket({"title": f"Concurrent {i}", "reporter": "alice"})
            with lock:
                results.append(t)
        except Exception as exc:
            with lock:
                errors.append(exc)

    threads = [threading.Thread(target=create_one, args=(i,)) for i in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"Concurrent create errors: {errors}"
    assert len(results) == 50
    ids = [r["id"] for r in results]
    assert len(ids) == len(set(ids)), f"Duplicate IDs: {sorted(ids)}"


def test_no_vfx_0000(tmp_db):
    import argus.db as db
    db.register_user("alice", "Alice", "Pipeline")
    for _ in range(3):
        t = db.create_ticket({"title": "seq", "reporter": "alice"})
        assert t["id"] != "VFX-0000"
