"""User management routes: /api/users/*"""

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, Field

import argus.db as db
from argus.api.deps import require_user, require_td
from argus.api.limiter import limiter

log = logging.getLogger("argus")

router = APIRouter()


class UserUpdate(BaseModel):
    display_name: str | None = Field(None, max_length=128)
    department: str | None = Field(None, max_length=64)
    discord_id: str | None = Field(None, pattern=r"^\d{17,20}$|^$")


class RoleUpdate(BaseModel):
    role: Literal["artist", "td"]


@router.get("/api/users")
@limiter.limit("60/minute")
def list_users(request: Request):
    """Get all registered users."""
    return db.get_all_users()


@router.get("/api/users/{username}")
@limiter.limit("60/minute")
def get_user_by_name(request: Request, username: str):
    """Get a single user."""
    user = db.get_user(username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/api/users/{username}")
@limiter.limit("30/minute")
def update_user(
    request: Request,
    username: str,
    data: UserUpdate,
    caller: dict = Depends(require_user),
):
    """Update display name or department. Users may only update themselves; TDs can update anyone."""
    if caller["username"] != username and caller["role"] != "td":
        raise HTTPException(status_code=403, detail="You can only update your own profile")
    update_data = {}
    if data.display_name is not None:
        update_data["display_name"] = data.display_name
    if data.department is not None:
        update_data["department"] = data.department
    if data.discord_id is not None:
        update_data["discord_id"] = data.discord_id or None  # empty string clears the ID
    user = db.update_user_profile(username, **update_data)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/api/users/{username}/role")
@limiter.limit("10/minute")
def change_role(
    request: Request,
    username: str,
    data: RoleUpdate,
    caller: dict = Depends(require_td),
):
    """Promote or demote a user. Requires TD role. TDs cannot demote themselves."""
    if caller["username"] == username and data.role != "td":
        raise HTTPException(status_code=403, detail="TDs cannot demote themselves")
    user = db.update_user_role(username, data.role)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    log.info("Role change: %s -> %s (by %s)", username, data.role, caller["username"])
    return user
