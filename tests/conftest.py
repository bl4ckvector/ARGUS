import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    """Fresh isolated SQLite database for each test.

    Patches the module-level DB_PATH / BACKUP_DIR constants that the
    connection and backup modules read at call time — before init_db().
    """
    db_path = str(tmp_path / "test.db")
    backup_dir = str(tmp_path / "backups")

    import argus.db.connection as _conn
    import argus.db.backup as _bak

    monkeypatch.setattr(_conn, "DB_PATH", db_path)
    monkeypatch.setattr(_bak, "DB_PATH", db_path)
    monkeypatch.setattr(_bak, "BACKUP_DIR", backup_dir)

    import argus.db as db
    db.init_db()
    return db_path


@pytest.fixture
def client(tmp_db):
    """FastAPI TestClient wired to the isolated tmp_db."""
    from fastapi.testclient import TestClient
    from argus.api import app
    return TestClient(app, raise_server_exceptions=True)
