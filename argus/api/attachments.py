"""Attachment routes: upload, serve, delete."""

import uuid
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Depends, UploadFile, File
from fastapi.responses import FileResponse

import argus.db as db
from argus.api.deps import require_user
from argus.api.limiter import limiter
from config import ATTACHMENTS_DIR, MAX_ATTACHMENT_BYTES, ALLOWED_IMAGE_TYPES

log = logging.getLogger("argus")
router = APIRouter()

_STORE = Path(ATTACHMENTS_DIR)


@router.post("/api/tickets/{ticket_id}/attachments")
@limiter.limit("20/minute")
async def upload_attachment(
    request: Request,
    ticket_id: str,
    file: UploadFile = File(...),
    caller: dict = Depends(require_user),
):
    """Upload an image attachment to a ticket."""
    if not db.get_ticket(ticket_id):
        raise HTTPException(status_code=404, detail="Ticket not found")

    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only image files are allowed (jpeg, png, gif, webp)",
        )

    content = await file.read()
    if len(content) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(status_code=413, detail="File too large — max 10 MB")

    ext = Path(file.filename or "upload").suffix.lower() or ".jpg"
    stored_name = f"{uuid.uuid4()}{ext}"
    _STORE.mkdir(parents=True, exist_ok=True)
    (_STORE / stored_name).write_bytes(content)

    return db.add_attachment(
        ticket_id=ticket_id,
        filename=stored_name,
        orig_name=file.filename or stored_name,
        mime_type=file.content_type,
        size=len(content),
        uploaded_by=caller["username"],
    )


@router.get("/api/tickets/{ticket_id}/attachments")
@limiter.limit("60/minute")
def list_ticket_attachments(
    request: Request,
    ticket_id: str,
    _caller: dict = Depends(require_user),
):
    if not db.get_ticket(ticket_id):
        raise HTTPException(status_code=404, detail="Ticket not found")
    return db.list_attachments(ticket_id)


@router.get("/api/attachments/{attachment_id}")
@limiter.limit("200/minute")
def serve_attachment(request: Request, attachment_id: int):
    """Serve an attachment file. No auth required — images must load via <img> tags."""
    attachment = db.get_attachment(attachment_id)
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    path = _STORE / attachment["filename"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    return FileResponse(
        path=str(path),
        media_type=attachment["mime_type"],
        headers={"Cache-Control": "max-age=86400"},
    )


@router.delete("/api/attachments/{attachment_id}")
@limiter.limit("20/minute")
def delete_attachment(
    request: Request,
    attachment_id: int,
    caller: dict = Depends(require_user),
):
    attachment = db.get_attachment(attachment_id)
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    if caller["username"] != attachment["uploaded_by"] and caller["role"] != "td":
        raise HTTPException(status_code=403, detail="Cannot delete others' attachments")

    path = _STORE / attachment["filename"]
    if path.exists():
        path.unlink()

    db.delete_attachment(attachment_id)
    return {"deleted": attachment_id}
