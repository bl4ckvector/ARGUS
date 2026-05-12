"""Admin routes: /api/backup, /api/import, /api/export, /api/admin/sync-directory"""

import logging
import urllib.error
import urllib.request
import json as _json

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel

import argus.db as db
from argus.api.deps import require_user, require_td
from argus.api.limiter import limiter
from config import ZFXDIRECTORY_URL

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
