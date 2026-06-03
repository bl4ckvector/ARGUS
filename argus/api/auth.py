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
    password: str = Field("", max_length=128)


@router.post("/api/auth/login")
@limiter.limit("60/minute")
def login(request: Request, data: LoginRequest):
    """
    Login gate:
    - Existing Argus users are always admitted (last_seen updated).
    - New users must be present in ZFX Directory; self-registration is blocked.
    - TD users always require a password regardless of the above.
    """
    if db.has_password(data.username):
        if not data.password:
            raise HTTPException(status_code=401, detail="Password required")
        if not db.verify_password(data.username, data.password):
            raise HTTPException(status_code=401, detail="Invalid password")

    # Already registered — just update last_seen and return
    if db.get_user(data.username):
        return db.register_user(data.username)

    # New user — must exist in ZFX Directory
    try:
        url = f"{ZFXDIRECTORY_URL}/api/employees/{data.username}"
        with urllib.request.urlopen(url, timeout=3) as resp:
            employee = _json.loads(resp.read())
        return db.register_user(
            username=data.username,
            display_name=employee["display_name"],
            department=employee.get("department", ""),
        )
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise HTTPException(
                status_code=403,
                detail="Not registered in ZFX Directory — contact your supervisor",
            )
        raise HTTPException(status_code=503, detail="ZFX Directory is unreachable — contact IT")
    except Exception:
        raise HTTPException(status_code=503, detail="ZFX Directory is unreachable — contact IT")


@router.get("/api/auth/preflight/{username}")
@limiter.limit("60/minute")
def preflight(username: str, request: Request):
    """Return whether this username requires password authentication."""
    return {"requires_password": db.has_password(username)}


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
