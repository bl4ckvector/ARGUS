"""Argus client-mockup server launcher.

Runs the Argus server against a curated demo dataset for client presentations.

Presentation only — it deliberately differs from the live server in four ways:
  * Database / attachments / backups point at the demo data copy, never the
    live Q:\\METAL\\data\\argus database.
  * Discord (KITE) DMs are hard-disabled, so a demo never messages real staff.
  * The ZFX Directory sync is pointed at an unreachable address, so it cannot
    inject real employees into the curated demo user list. Login for the users
    already in the demo database still works.
  * On every cold launch the working dataset is reset from a pristine golden
    copy (<data>_pristine), so each presentation starts from the same clean
    state no matter what was created/edited in the previous one.

Launched by present_argus.bat; can also be run directly:  python present_server.py

Override the dataset with the ARGUS_DEMO_DATA env var if you keep it elsewhere.
Set ARGUS_DEMO_NO_RESET=1 to keep the previous session's edits (skip the reset).
"""

import os
import shutil
from pathlib import Path

DEMO_DATA = Path(
    os.environ.get(
        "ARGUS_DEMO_DATA",
        r"C:\Users\Arjun Anil\Desktop\Arjun's Workspace\data\data\argus",
    )
)

# Pristine golden copy that the working dataset is restored from each launch.
PRISTINE = DEMO_DATA.with_name(DEMO_DATA.name + "_pristine")


def reset_demo_data() -> None:
    """Restore the working dataset from the pristine golden copy.

    Fail-safe by design: if no pristine copy exists, the working data is left
    untouched rather than wiped — losing an unrecoverable dataset is far worse
    than skipping one reset. Create a pristine copy once with:
        (stop the server, then)  copy  <data>  ->  <data>_pristine
    """
    if os.environ.get("ARGUS_DEMO_NO_RESET"):
        print("[present] ARGUS_DEMO_NO_RESET set — keeping previous session's data.")
        return
    if not PRISTINE.exists():
        print(f"[present] No pristine copy at {PRISTINE} — serving existing data without reset.")
        return
    try:
        if DEMO_DATA.exists():
            shutil.rmtree(DEMO_DATA)
        shutil.copytree(PRISTINE, DEMO_DATA)
        print(f"[present] Demo data reset from pristine copy: {PRISTINE}")
    except PermissionError as exc:
        # Most likely another server still holds the database open.
        print(f"[present] Could not reset demo data ({exc}). Is a server still running? "
              "Serving current data as-is.")


reset_demo_data()

# Set the demo environment BEFORE importing the server. run_server calls
# load_dotenv(override=False), so values already in os.environ win over .env.
os.environ.setdefault("ARGUS_DB_PATH", str(DEMO_DATA / "argus.db"))
os.environ.setdefault("ARGUS_BACKUP_DIR", str(DEMO_DATA / "backups"))
os.environ.setdefault("ARGUS_ATTACHMENTS_DIR", str(DEMO_DATA / "attachments"))
os.environ.setdefault("ARGUS_PORT", "8002")

# Unreachable directory => _sync_directory() fails fast and is skipped.
os.environ.setdefault("ZFXDIRECTORY_URL", "http://127.0.0.1:9")

# Hard-disable Discord + deep links regardless of what .env holds. These are set
# (not setdefault) and present-but-empty, so load_dotenv's real token can't win.
os.environ["KITE_BOT_TOKEN"] = ""
os.environ["ARGUS_URL"] = ""

import run_server  # noqa: E402  (must follow the env setup above)

if __name__ == "__main__":
    print(f"[present] Argus MOCKUP — data: {DEMO_DATA}")
    print("[present] Discord DMs disabled, directory sync disabled.")
    run_server.main()
