"""FastAPI auth dependencies shared across all routers."""

from fastapi import HTTPException, Header, Depends

import argus.db as db


def require_user(x_argus_user: str | None = Header(None, alias="X-Argus-User")) -> dict:
    """Verify the caller is a registered user."""
    if not x_argus_user:
        raise HTTPException(status_code=401, detail="X-Argus-User header required")
    user = db.get_user(x_argus_user)
    if not user:
        raise HTTPException(status_code=401, detail="Unknown user — please log in first")
    return user


def require_td(caller: dict = Depends(require_user)) -> dict:
    """Verify the caller has the TD role."""
    if caller["role"] != "td":
        raise HTTPException(status_code=403, detail="TD role required")
    return caller
