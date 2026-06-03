"""FastAPI application: middleware, routers, and static file serving."""

import subprocess
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from argus.api.limiter import limiter
from argus.api import auth, users, tickets, admin, attachments
from argus.api import config as studio_config

# Nuitka compiled: static/ sits next to the exe.
# Development: static/ is at the project root.
try:
    __compiled__  # noqa: F821
    STATIC_DIR = Path(sys.executable).parent / "static"
except NameError:
    STATIC_DIR = Path(__file__).parent.parent.parent / "static"


def _build_version() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except Exception:
        return "dev"


_APP_VERSION = _build_version()
_HTML_TEMPLATE = (STATIC_DIR / "index.html").read_text(encoding="utf-8").replace(
    "__CACHE_VERSION__", _APP_VERSION
)

app = FastAPI(
    title="Argus | Ticketing System",
    description="VFX Studio Pipeline Issue Tracker",
    version="1.0.0",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten to studio LAN CIDR once network range is known
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Argus-User"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(tickets.router)
app.include_router(admin.router)
app.include_router(attachments.router)
app.include_router(studio_config.router)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_frontend():
    return HTMLResponse(_HTML_TEMPLATE)
