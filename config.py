"""
Argus | Ticketing System — Configuration

Edit these values to match your studio environment.
"""

import os
import sys
from pathlib import Path

# ── Paths ───────────────────────────────────────────────────────────────
# Nuitka sets __compiled__ in every compiled module's namespace.
# When compiled, resolve paths relative to the exe; in dev, use __file__.
try:
    __compiled__  # noqa: F821
    BASE_DIR = Path(sys.executable).parent
except NameError:
    BASE_DIR = Path(__file__).resolve().parent

# Database location — change this to your shared network drive path
# Examples:
#   Windows:  r"\\studio-nas\pipeline\argus\argus.db"
#   Linux:    "/mnt/studio-nas/pipeline/argus/argus.db"
#   macOS:    "/Volumes/pipeline/argus/argus.db"
#
# Default: stores in the local 'data' folder next to this script
DB_PATH = os.environ.get(
    "ARGUS_DB_PATH",
    str(BASE_DIR / "data" / "argus.db"),
)

# Backup directory
BACKUP_DIR = os.environ.get(
    "ARGUS_BACKUP_DIR",
    str(BASE_DIR / "backups"),
)

# Attachment storage
ATTACHMENTS_DIR = os.environ.get(
    "ARGUS_ATTACHMENTS_DIR",
    str(BASE_DIR / "data" / "attachments"),
)
MAX_ATTACHMENT_BYTES: int = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_TYPES: set[str] = {"image/jpeg", "image/png", "image/gif", "image/webp"}

# ── Server ──────────────────────────────────────────────────────────────
HOST = os.environ.get("ARGUS_HOST", "0.0.0.0")  # Bind to all interfaces for LAN access
PORT = int(os.environ.get("ARGUS_PORT", "8002"))

# ── Studio Settings ─────────────────────────────────────────────────────
# Team members are auto-registered from OS login when they first use Argus.
# No hardcoded list needed — the users table in SQLite tracks everyone.
#
# Roles: "artist" (default for new users) or "td" (can manage all tickets).
# Promote a user to TD via the /api/users/{username}/role endpoint or
# by setting DEFAULT_ROLE = "td" below for everyone.
DEFAULT_ROLE = os.environ.get("ARGUS_DEFAULT_ROLE", "artist")

# Comma-separated usernames that are auto-promoted to TD role on every startup.
# These users must also have a password set via: python set_password.py <username>
TD_USERS: list[str] = [
    u.strip() for u in os.environ.get("ARGUS_TD_USERS", "arumugam.i,arjun.a,saad.m").split(",")
    if u.strip()
]

# Departments whose members are automatically granted the TD role.
# Users in these departments get TD access when they register or on server startup.
TD_DEPARTMENTS: list[str] = [
    d.strip() for d in os.environ.get("ARGUS_TD_DEPARTMENTS", "IT").split(",")
    if d.strip()
]

DEPARTMENTS = [
    "Animation",
    "Assets",
    "Character Fx",
    "Compositing",
    "Crowd",
    "FX",
    "Generalist",
    "Groom",
    "IT",
    "Layout/Env",
    "Lighting",
    "Modeling",
    "Pipeline",
    "Production Management",
    "Rigging",
    "Texture / Lookdev",
    "VFX Supervision",
]

# ── ZFX Directory ───────────────────────────────────────────────────────────
# URL of the centralized employee directory service (ZFXDIRECTORY project).
# Argus uses it to pre-fill login details. If unreachable, login falls back
# to manual entry — Argus keeps working either way.
ZFXDIRECTORY_URL = os.environ.get("ZFXDIRECTORY_URL", "http://directory.zebufx.zebuanimation.local")

DCC_TOOLS = [
    "N/A", "Maya", "Houdini", "Nuke", "Katana", "Mari",
    "Substance Painter", "ZBrush", "After Effects", "Resolve",
    "Blender", "Unreal Engine", "Other",
]

# ── Discord Notifications (KITE Bot) ────────────────────────────────────────
# Bot token for the KITE Discord bot (from D:\ZBU_DEV\KITES\.env or env var).
# Leave empty to disable all Discord notifications — Argus works fine without.
KITE_BOT_TOKEN: str = os.environ.get("KITE_BOT_TOKEN", "")

# Base URL of this Argus server, used to generate ticket links in DMs.
# Example: "http://10.190.12.205:8002"  — leave empty to omit links.
ARGUS_URL: str = os.environ.get("ARGUS_URL", "")

# Pipeline owners — Argus usernames that get a Discord DM for EVERY new ticket,
# regardless of who reported it or whom it's assigned to. Used to give the
# pipeline team visibility over all incoming tickets.
PIPELINE_OWNERS: list[str] = [
    u.strip() for u in os.environ.get(
        "ARGUS_PIPELINE_OWNERS", "arjun.a,saad.m,arumugam.i"
    ).split(",")
    if u.strip()
]

# IT owners — Argus usernames that get a Discord DM for every new ticket whose
# department is "IT" (see IT_DEPARTMENT below). Gives the IT team visibility
# over incoming IT requests, on top of the pipeline owners.
IT_OWNERS: list[str] = [
    u.strip() for u in os.environ.get(
        "ARGUS_IT_OWNERS", "basheer.k,akhilesh.s,harish.r,dinesh.k"
    ).split(",")
    if u.strip()
]

# Department name that flags a ticket as IT-related, triggering IT_OWNERS DMs.
IT_DEPARTMENT: str = os.environ.get("ARGUS_IT_DEPARTMENT", "IT")
