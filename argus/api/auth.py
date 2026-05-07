"""Auth routes: /api/auth/*"""

import json as _json
import urllib.error
import urllib.request
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

import argus.db as db
from argus.api.limiter import limiter
from config import ZFXDIRECTORY_URL

router = APIRouter()


class LoginRequest(BaseModel):
    username: str = Field(..., max_length=64, pattern=r"^[a-zA-Z0-9._\-]+$")
    display_name: str = Field("", max_length=128)
    department: str = Field("", max_length=64)


@router.post("/api/auth/login")
@limiter.limit("60/minute")
def login(request: Request, data: LoginRequest):
    """Auto-register or update last_seen for a user."""
    return db.register_user(
        username=data.username,
        display_name=data.display_name,
        department=data.department,
    )


@router.get("/api/auth/lookup/{username}")
@limiter.limit("60/minute")
def lookup_employee(username: str, request: Request):
    """
    Proxy lookup to ZFX Directory.
    Returns employee record, 404 if not found, 503 if directory is offline.
    Argus login screen calls this to pre-fill user details.
    """
    try:
        url = f"{ZFXDIRECTORY_URL}/api/employees/{username}"
        with urllib.request.urlopen(url, timeout=2) as resp:
            return _json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise HTTPException(status_code=404, detail="Not found in directory")
        raise HTTPException(status_code=503, detail="Directory error")
    except Exception:
        raise HTTPException(status_code=503, detail="Directory offline")
