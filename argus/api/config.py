"""Studio config route: /api/config"""

from fastapi import APIRouter, Request

import argus.db as db
from config import DEPARTMENTS, DCC_TOOLS
from argus.api.limiter import limiter

router = APIRouter()


@router.get("/api/config")
@limiter.limit("60/minute")
def get_config(request: Request):
    """Return studio configuration (dynamic team list, departments, DCC tools)."""
    users = db.get_all_users()
    team_names = ["Unassigned"] + [u["display_name"] for u in users]
    return {
        "team": team_names,
        "users": users,
        "departments": DEPARTMENTS,
        "dccTools": DCC_TOOLS,
    }
