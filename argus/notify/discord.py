"""Discord DM notifications via the KITE Bot for Argus ticket events.

All public functions are fire-and-forget: exceptions are caught and logged as
warnings so they never propagate to API callers.  If KITE_BOT_TOKEN is not
configured the functions return immediately without making any network calls.
"""

import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timezone

import argus.db as db
from config import KITE_BOT_TOKEN, ARGUS_URL, PIPELINE_OWNERS, IT_OWNERS, IT_DEPARTMENT

log = logging.getLogger("argus.notify")

_DISCORD_API = "https://discord.com/api/v10"


# ── Discord REST helpers ─────────────────────────────────────────────────────

def _request(method: str, endpoint: str, payload: dict | None = None) -> dict | None:
    if not KITE_BOT_TOKEN:
        return None
    url = f"{_DISCORD_API}{endpoint}"
    data = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bot {KITE_BOT_TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "ArgusBot/1.0",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")
        log.warning("Discord %s %s → HTTP %s: %s", method, endpoint, exc.code, body)
        return None
    except Exception as exc:
        log.warning("Discord notification failed: %s", exc)
        return None


def _open_dm(discord_user_id: str) -> str | None:
    """Open (or retrieve) the DM channel for a Discord user; return channel ID."""
    result = _request("POST", "/users/@me/channels", {"recipient_id": discord_user_id})
    return result.get("id") if result else None


def _send(discord_user_id: str, embed: dict) -> None:
    channel_id = _open_dm(discord_user_id)
    if not channel_id:
        log.warning("Could not open DM channel for Discord user %s", discord_user_id)
        return
    result = _request("POST", f"/channels/{channel_id}/messages", {"embeds": [embed]})
    if result:
        log.info("Discord DM sent to user %s (channel %s)", discord_user_id, channel_id)
    else:
        log.warning("Discord DM to user %s failed (channel %s)", discord_user_id, channel_id)


# ── Embed helpers ────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _footer() -> dict:
    return {"text": "Argus · ZebuFX Pipeline"}


def _priority_color(priority: str) -> int:
    return {
        "Critical": 0xED4245,
        "High":     0xFEE75C,
        "Medium":   0x5865F2,
        "Low":      0x57F287,
    }.get(priority, 0x5865F2)


def _ticket_url(ticket_id: str) -> str | None:
    if ARGUS_URL:
        return ARGUS_URL.rstrip("/") + "/"
    return None


def _build_embed(base: dict, ticket_id: str) -> dict:
    """Attach URL and timestamp to an embed if configured."""
    url = _ticket_url(ticket_id)
    if url:
        base["url"] = url
    base.setdefault("timestamp", _now())
    base.setdefault("footer", _footer())
    return base


# ── User lookup ──────────────────────────────────────────────────────────────

def _discord_id(username: str) -> str | None:
    """Return the Discord user ID for an Argus username or display name, or None."""
    if not username or username == "Unassigned":
        return None
    # Try direct username lookup first
    user = db.get_user(username)
    if user:
        return user.get("discord_id") or None
    # Fallback: assignee may be stored as display_name — scan all users
    for u in db.get_all_users():
        if u.get("display_name", "").lower() == username.lower():
            return u.get("discord_id") or None
    return None


def _recipients(*usernames: str) -> dict[str, str]:
    """Deduplicated {username: discord_id} for users who have a Discord ID set."""
    seen: dict[str, str] = {}
    for uname in usernames:
        if not uname or uname == "Unassigned" or uname in seen:
            continue
        did = _discord_id(uname)
        if did:
            seen[uname] = did
    return seen


# ── Event handlers ───────────────────────────────────────────────────────────

def on_ticket_created(ticket: dict) -> None:
    """DM the reporter, assignee, and every pipeline owner about a new ticket."""
    if not KITE_BOT_TOKEN:
        return

    reporter = ticket.get("reporter", "")
    assignee = ticket.get("assignee", "Unassigned")

    # Track every Discord ID we've already DMed so owners aren't double-notified.
    notified: set[str] = set()

    reporter_id = _discord_id(reporter)
    if reporter_id:
        embed = _build_embed({
            "title": f"\U0001f3ab  Ticket Created — {ticket['id']}",
            "description": ticket["title"],
            "color": 0x57F287,
            "fields": [
                {"name": "Type",       "value": ticket.get("type", "Bug"),         "inline": True},
                {"name": "Priority",   "value": ticket.get("priority", "Medium"),  "inline": True},
                {"name": "Department", "value": ticket.get("department", ""),      "inline": True},
                {"name": "Assignee",   "value": assignee,                          "inline": True},
            ],
        }, ticket["id"])
        if ticket.get("shot"):
            embed["fields"].append({"name": "Shot", "value": ticket["shot"], "inline": True})
        _send(reporter_id, embed)
        notified.add(reporter_id)

    if assignee != "Unassigned" and assignee != reporter:
        assignee_id = _discord_id(assignee)
        if assignee_id:
            embed = _build_embed({
                "title": f"\U0001f4cc  You've Been Assigned — {ticket['id']}",
                "description": ticket["title"],
                "color": _priority_color(ticket.get("priority", "Medium")),
                "fields": [
                    {"name": "Priority",   "value": ticket.get("priority", "Medium"), "inline": True},
                    {"name": "Department", "value": ticket.get("department", ""),     "inline": True},
                    {"name": "Reporter",   "value": reporter,                         "inline": True},
                ],
            }, ticket["id"])
            _send(assignee_id, embed)
            notified.add(assignee_id)

    _notify_pipeline_owners(ticket, notified)

    if ticket.get("department", "") == IT_DEPARTMENT:
        _notify_it_owners(ticket, notified)


def _notify_owners(
    ticket: dict, owners: list[str], notified: set[str], title: str
) -> None:
    """DM each owner in `owners` about a new ticket, skipping anyone already notified."""
    reporter = ticket.get("reporter", "")
    assignee = ticket.get("assignee", "Unassigned")

    for owner in owners:
        owner_id = _discord_id(owner)
        if not owner_id or owner_id in notified:
            continue
        embed = _build_embed({
            "title": title,
            "description": ticket["title"],
            "color": _priority_color(ticket.get("priority", "Medium")),
            "fields": [
                {"name": "Type",       "value": ticket.get("type", "Bug"),        "inline": True},
                {"name": "Priority",   "value": ticket.get("priority", "Medium"), "inline": True},
                {"name": "Department", "value": ticket.get("department", ""),     "inline": True},
                {"name": "Reporter",   "value": reporter,                         "inline": True},
                {"name": "Assignee",   "value": assignee,                         "inline": True},
            ],
        }, ticket["id"])
        if ticket.get("shot"):
            embed["fields"].append({"name": "Shot", "value": ticket["shot"], "inline": True})
        _send(owner_id, embed)
        notified.add(owner_id)


def _notify_pipeline_owners(ticket: dict, notified: set[str]) -> None:
    """DM each pipeline owner about a new ticket, skipping anyone already notified."""
    _notify_owners(
        ticket, PIPELINE_OWNERS, notified,
        f"\U0001f4e5  New Ticket Logged — {ticket['id']}",
    )


def _notify_it_owners(ticket: dict, notified: set[str]) -> None:
    """DM each IT owner about a new IT-department ticket, skipping anyone already notified."""
    _notify_owners(
        ticket, IT_OWNERS, notified,
        f"\U0001f5a5️  New IT Ticket — {ticket['id']}",
    )


def on_ticket_updated(old: dict, new: dict, changed: dict) -> None:
    """Fire targeted DMs for status changes, reassignments, and Critical escalations."""
    if not KITE_BOT_TOKEN:
        return

    reporter = new.get("reporter", "")
    assignee = new.get("assignee", "Unassigned")

    # Status change — notify reporter + assignee
    if "status" in changed and changed["status"] != old.get("status"):
        for did in _recipients(reporter, assignee).values():
            embed = _build_embed({
                "title": f"\U0001f504  Status Update — {new['id']}",
                "description": new["title"],
                "color": 0x5865F2,
                "fields": [
                    {
                        "name": "Status",
                        "value": f"{old.get('status', '?')}  →  {changed['status']}",
                        "inline": False,
                    },
                    {"name": "Assignee", "value": assignee, "inline": True},
                ],
            }, new["id"])
            _send(did, embed)

    # Assignee change — notify the new assignee and the reporter
    if "assignee" in changed and changed["assignee"] != old.get("assignee"):
        old_assignee = old.get("assignee", "Unassigned")
        new_assignee = changed["assignee"]

        new_assignee_id = _discord_id(new_assignee)
        if new_assignee_id and new_assignee != "Unassigned":
            embed = _build_embed({
                "title": f"\U0001f4cc  You've Been Assigned — {new['id']}",
                "description": new["title"],
                "color": _priority_color(new.get("priority", "Medium")),
                "fields": [
                    {"name": "Priority",   "value": new.get("priority", "Medium"), "inline": True},
                    {"name": "Department", "value": new.get("department", ""),     "inline": True},
                    {"name": "Reporter",   "value": reporter,                      "inline": True},
                ],
            }, new["id"])
            _send(new_assignee_id, embed)

        # DM reporter about the change (unless they are the new or old assignee)
        reporter_id = _discord_id(reporter)
        if reporter_id and reporter not in (new_assignee, old_assignee):
            embed = _build_embed({
                "title": f"\U0001f501  Assignee Changed — {new['id']}",
                "description": new["title"],
                "color": 0xFEE75C,
                "fields": [
                    {"name": "Was", "value": old_assignee or "Unassigned", "inline": True},
                    {"name": "Now", "value": new_assignee,                 "inline": True},
                ],
            }, new["id"])
            _send(reporter_id, embed)

    # Priority escalated to Critical — notify reporter + assignee
    if (
        "priority" in changed
        and changed["priority"] == "Critical"
        and old.get("priority") != "Critical"
    ):
        for did in _recipients(reporter, assignee).values():
            embed = _build_embed({
                "title": f"\U0001f6a8  Critical Priority — {new['id']}",
                "description": new["title"],
                "color": 0xED4245,
                "fields": [
                    {"name": "Assignee", "value": assignee, "inline": True},
                    {"name": "Reporter", "value": reporter, "inline": True},
                ],
            }, new["id"])
            _send(did, embed)


def on_comment_added(ticket: dict, author: str, comment_text: str) -> None:
    """DM the reporter and assignee about a new comment (skipping the author)."""
    if not KITE_BOT_TOKEN:
        return

    reporter = ticket.get("reporter", "")
    assignee = ticket.get("assignee", "Unassigned")

    targets = {k: v for k, v in _recipients(reporter, assignee).items() if k != author}
    if not targets:
        return

    preview = comment_text[:200] + "…" if len(comment_text) > 200 else comment_text
    embed = _build_embed({
        "title": f"\U0001f4ac  New Comment — {ticket['id']}",
        "description": ticket["title"],
        "color": 0xEB459E,
        "fields": [
            {"name": "From",    "value": author,  "inline": True},
            {"name": "Comment", "value": preview, "inline": False},
        ],
    }, ticket["id"])

    for did in targets.values():
        _send(did, embed)
