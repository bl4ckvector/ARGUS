"""
Argus Launcher — double-click to open the Argus ticketing system.
Compiled with Nuitka: build_launcher.bat

URL is read from argus_url.txt (next to this exe) so IT can update
it without recompiling. Falls back to the default if the file is missing.
"""

import ctypes
import sys
import urllib.request
import webbrowser
from pathlib import Path

DEFAULT_URL = "http://tickets.zebufx.zebuanimation.local:8002"


def _get_url() -> str:
    config = Path(sys.executable).parent / "argus_url.txt"
    if config.exists():
        url = config.read_text(encoding="utf-8").strip()
        if url:
            return url
    return DEFAULT_URL


def _msgbox(title: str, msg: str, icon: int) -> None:
    ctypes.windll.user32.MessageBoxW(0, msg, title, icon)


def main() -> None:
    url = _get_url()
    try:
        urllib.request.urlopen(url, timeout=4)
        webbrowser.open(url)
    except Exception:
        _msgbox(
            "Argus — Server Unreachable",
            f"Could not connect to Argus at:\n{url}\n\n"
            "The server may be down or your machine is not on the studio network.\n\n"
            "Contact IT or a Pipeline TD if this persists.",
            0x10,   # MB_ICONERROR
        )


if __name__ == "__main__":
    main()
