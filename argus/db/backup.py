"""Database backup, pruning, import, and export."""

import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from config import DB_PATH, BACKUP_DIR
from argus.db.tickets import get_all_tickets, get_ticket, create_ticket
from argus.db.comments import add_comment

log = logging.getLogger("argus")


def backup_db() -> str:
    """Online backup using SQLite's backup API (safe on a live WAL database)."""
    Path(BACKUP_DIR).mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = Path(BACKUP_DIR) / f"argus_backup_{ts}.db"

    src = sqlite3.connect(DB_PATH)
    dst = sqlite3.connect(str(backup_path))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()

    log.info("Backup created: %s", backup_path)
    _prune_old_backups()
    return str(backup_path)


def _prune_old_backups(keep_days: int = 14) -> None:
    """Delete backups older than keep_days from BACKUP_DIR."""
    backup_dir = Path(BACKUP_DIR)
    if not backup_dir.exists():
        return
    cutoff = datetime.now().timestamp() - keep_days * 86_400
    for f in sorted(backup_dir.glob("argus_backup_*.db")):
        if f.stat().st_mtime < cutoff:
            f.unlink()
            log.info("Pruned old backup: %s", f.name)


def export_json() -> dict:
    """Full export of all tickets + comments as a JSON-serializable dict."""
    return {"tickets": get_all_tickets(), "exported": datetime.now().isoformat()}


def import_json(data: dict) -> int:
    """Import tickets from a JSON export. Skips tickets whose ID already exists."""
    count = 0
    for t in data.get("tickets", []):
        if not t.get("id") or not t.get("title") or not t.get("reporter"):
            log.warning("Skipping malformed ticket during import: %s", t.get("id"))
            continue
        if get_ticket(t["id"]):
            continue
        create_ticket(t)
        for c in t.get("comments", []):
            add_comment(t["id"], c.get("author", "Unknown"), c.get("text", ""))
        count += 1
    return count
