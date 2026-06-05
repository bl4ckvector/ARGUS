"""Ticket and comment routes: /api/tickets/*"""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Depends, Query
from pydantic import BaseModel, Field, field_validator

import argus.db as db
import argus.notify.discord as notify
from argus.api.deps import require_user, require_td
from argus.api.limiter import limiter

TICKET_TYPES    = Literal["Bug", "Feature Request", "Enhancement", "Task"]
TICKET_PRIORITY = Literal["Critical", "High", "Medium", "Low"]
TICKET_STATUS   = Literal["Backlog", "In Progress", "Review", "Done"]

router = APIRouter()


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    type: TICKET_TYPES = "Bug"
    priority: TICKET_PRIORITY = "Medium"
    department: str = Field("Pipeline", max_length=64)
    status: TICKET_STATUS = "Backlog"
    assignee: str = Field("Unassigned", max_length=128)
    description: str = Field("", max_length=10_000)
    shot: str = Field("", max_length=64)
    dcc: str = Field("N/A", max_length=64)
    stepsToReproduce: str = Field("", max_length=5_000)
    due: str = Field("", max_length=16)

    @field_validator("due")
    @classmethod
    def validate_due(cls, v: str) -> str:
        if v:
            try:
                datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                raise ValueError("due must be YYYY-MM-DD or empty")
        return v


class TicketUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    type: TICKET_TYPES | None = None
    priority: TICKET_PRIORITY | None = None
    department: str | None = Field(None, max_length=64)
    status: TICKET_STATUS | None = None
    assignee: str | None = Field(None, max_length=128)
    description: str | None = Field(None, max_length=10_000)
    shot: str | None = Field(None, max_length=64)
    dcc: str | None = Field(None, max_length=64)
    stepsToReproduce: str | None = Field(None, max_length=5_000)
    due: str | None = Field(None, max_length=16)

    @field_validator("due")
    @classmethod
    def validate_due(cls, v: str | None) -> str | None:
        if v:
            try:
                datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                raise ValueError("due must be YYYY-MM-DD or empty")
        return v


class CommentCreate(BaseModel):
    text: str = Field(..., max_length=5_000)


@router.get("/api/tickets")
@limiter.limit("60/minute")
def list_tickets(
    request: Request,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: str | None = Query(None),
    department: str | None = Query(None),
    assignee: str | None = Query(None),
):
    """Paginated ticket list. Returns summary rows (commentCount, no comment bodies)."""
    return db.list_tickets(
        limit=limit, offset=offset, status=status, department=department, assignee=assignee,
    )


@router.get("/api/tickets/{ticket_id}")
@limiter.limit("60/minute")
def get_ticket(request: Request, ticket_id: str):
    """Get a single ticket by ID."""
    ticket = db.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.post("/api/tickets", status_code=201)
@limiter.limit("30/minute")
def create_ticket(
    request: Request,
    data: TicketCreate,
    background_tasks: BackgroundTasks,
    caller: dict = Depends(require_user),
):
    """Create a new ticket. Reporter is always set to the authenticated caller."""
    payload = data.model_dump()
    payload["reporter"] = caller["username"]
    ticket = db.create_ticket(payload)
    background_tasks.add_task(notify.on_ticket_created, ticket)
    return ticket


@router.patch("/api/tickets/{ticket_id}")
@limiter.limit("30/minute")
def update_ticket(
    request: Request,
    ticket_id: str,
    data: TicketUpdate,
    background_tasks: BackgroundTasks,
    caller: dict = Depends(require_user),
):
    """Partial update. Artists can only update their own tickets; TDs can update any."""
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    existing = db.get_ticket(ticket_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Ticket not found")

    if caller["role"] != "td":
        is_reporter = existing["reporter"] == caller["username"]
        is_assignee = existing.get("assignee") == caller.get("display_name")
        if not is_reporter and not is_assignee:
            raise HTTPException(status_code=403, detail="You can only edit tickets you reported or are assigned to")
        if is_assignee and not is_reporter:
            disallowed = set(update_data.keys()) - {"status"}
            if disallowed:
                raise HTTPException(status_code=403, detail="Assignees can only update the status")

    ticket = db.update_ticket(ticket_id, update_data)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    background_tasks.add_task(notify.on_ticket_updated, existing, ticket, update_data)
    return ticket


@router.delete("/api/tickets/{ticket_id}")
@limiter.limit("30/minute")
def delete_ticket(
    request: Request,
    ticket_id: str,
    _caller: dict = Depends(require_td),
):
    """Delete a ticket and its comments. Requires TD role."""
    if not db.delete_ticket(ticket_id):
        raise HTTPException(status_code=404, detail="Ticket not found")
    return {"ok": True}


@router.post("/api/tickets/{ticket_id}/comments")
@limiter.limit("30/minute")
def add_comment(
    request: Request,
    ticket_id: str,
    data: CommentCreate,
    background_tasks: BackgroundTasks,
    caller: dict = Depends(require_user),
):
    """Add a comment to a ticket. Author is always the authenticated caller."""
    ticket = db.add_comment(ticket_id, caller["username"], data.text)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    background_tasks.add_task(notify.on_comment_added, ticket, caller["username"], data.text)
    return ticket
