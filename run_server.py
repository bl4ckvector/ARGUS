"""
Argus | Ticketing System — Server Entry Point

Usage:
    python run_server.py

The server will start on http://0.0.0.0:8000 by default.
Artists on the network access it at http://<this-machine-ip>:8000

Configure via environment variables or edit config.py:
    ARGUS_DB_PATH     — Path to SQLite database file
    ARGUS_BACKUP_DIR  — Path to backup directory
    ARGUS_HOST        — Bind address (default: 0.0.0.0)
    ARGUS_PORT        — Port number (default: 8000)
"""

import logging
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Nuitka sets __compiled__ in every compiled module's namespace.
# Resolve .env relative to the exe when compiled; relative to this file in dev.
from dotenv import load_dotenv
try:
    __compiled__  # noqa: F821
    _base = Path(sys.executable).parent
except NameError:
    _base = Path(__file__).resolve().parent
load_dotenv(_base / ".env")

from config import HOST, PORT, DB_PATH, BACKUP_DIR, TD_USERS, TD_DEPARTMENTS, KITE_BOT_TOKEN, ARGUS_URL

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("argus")


def get_local_ip() -> str:
    """Get the machine's LAN IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"


def _start_scheduler() -> None:
    """Start background job: daily DB backup at 02:00, 14-day rolling window."""
    from apscheduler.schedulers.background import BackgroundScheduler
    import argus.db as db

    scheduler = BackgroundScheduler()
    scheduler.add_job(db.backup_db, "cron", hour=2, minute=0)
    scheduler.start()
    log.info("Scheduled daily backup at 02:00 (14-day rolling window)")


def _ensure_td_users() -> None:
    """Auto-register and promote TD users. Warn if any don't have a password set."""
    import argus.db as db
    for username in TD_USERS:
        if not db.get_user(username):
            db.register_user(username, username, "Pipeline")
        db.update_user_role(username, "td")
        if not db.has_password(username):
            log.warning(
                "TD user '%s' has no password set — run: python set_password.py %s",
                username, username,
            )


def _ensure_td_departments() -> None:
    """Promote all existing users whose department is in TD_DEPARTMENTS to the TD role."""
    import argus.db as db
    for user in db.get_all_users():
        if user["department"] in TD_DEPARTMENTS and user["role"] != "td":
            db.update_user_role(user["username"], "td")
            log.info("Promoted '%s' (%s) to TD role", user["username"], user["department"])


def _sync_directory() -> None:
    """Pull all active staff from ZFX Directory and pre-register them in Argus."""
    import json
    import urllib.request
    import urllib.error
    import argus.db as db
    from config import ZFXDIRECTORY_URL
    try:
        url = f"{ZFXDIRECTORY_URL}/api/employees"
        with urllib.request.urlopen(url, timeout=5) as resp:
            employees = json.loads(resp.read())
        result = db.sync_from_directory(employees)
        log.info("Directory sync: %d users added, %d already existed", result["added"], result["skipped"])
    except Exception as exc:
        log.warning("Directory sync skipped (ZFX Directory unreachable): %s", exc)


def main() -> None:
    import argus.db as db
    db.init_db()
    _ensure_td_users()
    _sync_directory()
    _ensure_td_departments()

    _start_scheduler()

    ip = get_local_ip()
    log.info("=" * 50)
    log.info("Argus | Ticketing System")
    log.info("Database:  %s", DB_PATH)
    log.info("Backups:   %s", BACKUP_DIR)
    log.info("Local:     http://localhost:%s", PORT)
    log.info("Network:   http://%s:%s  (share this with the team)", ip, PORT)
    log.info("KITE Bot:  %s", "ENABLED" if KITE_BOT_TOKEN else "DISABLED (KITE_BOT_TOKEN not set in .env)")
    log.info("Argus URL: %s", ARGUS_URL if ARGUS_URL else "not set (ticket links in DMs will be omitted)")
    log.info("=" * 50)

    import uvicorn
    from argus.api import app  # direct import — required for Nuitka compiled builds
    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
