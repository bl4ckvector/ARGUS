"""Admin routes: /api/backup, /api/import, /api/export, /api/admin/sync-directory"""

import logging
import urllib.error
import urllib.request
import json as _json

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel

import argus.db as db
import argus.notify.discord as notify
from argus.api.deps import require_user, require_td
from argus.api.limiter import limiter
from config import ZFXDIRECTORY_URL, KITE_BOT_TOKEN

log = logging.getLogger("argus")

router = APIRouter()


class ImportData(BaseModel):
    tickets: list[dict]


@router.get("/api/export")
@limiter.limit("10/minute")
def export_tickets(request: Request, _caller: dict = Depends(require_user)):
    """Export all tickets as JSON."""
    return db.export_json()


@router.post("/api/import")
@limiter.limit("5/minute")
def import_tickets(
    request: Request,
    data: ImportData,
    _caller: dict = Depends(require_td),
):
    """Import tickets from JSON export. Requires TD role."""
    count = db.import_json(data.model_dump())
    return {"imported": count}


@router.post("/api/backup")
@limiter.limit("5/minute")
def create_backup(request: Request, _caller: dict = Depends(require_td)):
    """Trigger a manual database backup. Requires TD role."""
    path = db.backup_db()
    return {"backup_path": path}


@router.post("/api/admin/notify-test")
@limiter.limit("5/minute")
def test_notification(request: Request, caller: dict = Depends(require_td)):
    """Send a test Discord DM to the calling TD user. Useful for verifying the bot token and discord_id."""
    if not KITE_BOT_TOKEN:
        raise HTTPException(status_code=503, detail="KITE_BOT_TOKEN is not configured in .env")

    user = db.get_user(caller["username"])
    discord_id = user.get("discord_id") if user else None
    if not discord_id:
        raise HTTPException(
            status_code=404,
            detail=f"No Discord ID set for '{caller['username']}'. Set it via your profile page first.",
        )

    channel_id = notify._open_dm(discord_id)
    if not channel_id:
        raise HTTPException(status_code=502, detail="Could not open DM channel — check bot token and that the user shares a server with the bot.")

    result = notify._request("POST", f"/channels/{channel_id}/messages", {
        "embeds": [{
            "title": "✅  Argus Bot Test",
            "description": "Notifications are working correctly.",
            "color": 0x57F287,
            "footer": {"text": "Argus · ZebuFX Pipeline"},
            "fields": [{"name": "Sent to", "value": caller["username"], "inline": True}],
        }]
    })
    if not result:
        raise HTTPException(status_code=502, detail="DM channel opened but message send failed — check server logs for the Discord API error.")

    return {"ok": True, "discord_id": discord_id, "channel_id": channel_id}


@router.post("/api/admin/sync-directory")
@limiter.limit("10/minute")
def sync_directory(request: Request, _caller: dict = Depends(require_td)):
    """Pull all active staff from ZFX Directory and register any who are not yet in Argus."""
    try:
        url = f"{ZFXDIRECTORY_URL}/api/employees"
        with urllib.request.urlopen(url, timeout=10) as resp:
            employees = _json.loads(resp.read())
    except urllib.error.URLError as exc:
        raise HTTPException(status_code=503, detail=f"ZFX Directory unreachable: {exc.reason}")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"ZFX Directory error: {exc}")

    result = db.sync_from_directory(employees)
    log.info("Directory sync: %d added, %d skipped", result["added"], result["skipped"])
    return result
