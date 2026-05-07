"""Admin routes: /api/backup, /api/import, /api/export"""

from fastapi import APIRouter, Request, Depends
from pydantic import BaseModel

import argus.db as db
from argus.api.deps import require_user, require_td
from argus.api.limiter import limiter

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
