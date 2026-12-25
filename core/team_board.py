"""Team access and admin activity: who can get into The Watch, for how long,
and a record of temporary-admin changes that is sealed so any later change to
it shows.

Standalone (no Flask), so it can be tested on its own.

Sealing: each record carries a fingerprint (SHA-256) of its own fixed details
plus the fingerprint of the record before it. Changing or removing a record in
the middle breaks every fingerprint after it. The newest fingerprint is also
kept in a second place, so removing the newest records shows too. Someone with
full control of the server could still rewrite both; keeping a copy of the
newest fingerprint somewhere outside the server would close that gap, and is
offered to the founder as a suggestion, not built.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

import live_now

SEALED_FIELDS = ("id", "when", "who", "what", "undo", "undoable")
ENDS_SOON_DAYS = 2


def fingerprint(prev: str, entry: dict) -> str:
    body = {k: entry.get(k) for k in SEALED_FIELDS}
    raw = (prev or "") + "|" + json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def seal(items: list, entry: dict) -> dict:
    """Give a new entry its place in the chain (call before appending)."""
    prev = ""
    for e in reversed(items or []):
        if e.get("hash"):
            prev = e["hash"]
            break
    entry["prev"] = prev
    entry["hash"] = fingerprint(prev, entry)
    return entry


def check(items: list, head: str | None) -> dict:
    """Walk the chain. Older records written before sealing began are counted
    as unsealed, not as broken."""
    items = [e for e in (items or []) if isinstance(e, dict)]
    sealed = [e for e in items if e.get("hash")]
    unsealed = len(items) - len(sealed)
    out = {"records": len(items), "sealed": len(sealed), "unsealed": unsealed,
           "ok": True, "broken_at": None, "since": None, "line": ""}
    if sealed:
        out["since"] = live_now.server_when_to_pacific(sealed[0].get("when", ""))
    prev = None
    for i, e in enumerate(sealed):
        # the oldest kept record may point at one trimmed away long ago
        if prev is not None and e.get("prev") != prev:
            out.update(ok=False, broken_at=e.get("when"),
                       line="A record before %s was removed or changed." % live_now.server_when_to_pacific(e.get("when", "")))
            return out
        if fingerprint(e.get("prev", ""), e) != e.get("hash"):
            out.update(ok=False, broken_at=e.get("when"),
                       line="The record from %s was changed after it was written." % live_now.server_when_to_pacific(e.get("when", "")))
            return out
        prev = e["hash"]
    if head and sealed and head != sealed[-1]["hash"]:
        out.update(ok=False, broken_at="newest",
                   line="The newest records were removed: the kept copy of the last seal does not match.")
        return out
    if head and not sealed:
        out.update(ok=False, broken_at="newest",
                   line="Sealed records were removed: a seal was kept, but no sealed records remain.")
        return out
    if sealed:
        out["line"] = "%d %s checked, unchanged since sealing began %s." % (
            len(sealed), "record" if len(sealed) == 1 else "records", out["since"])
    else:
        out["line"] = "No sealed records yet. Each change a temporary admin makes from now on is sealed."
    return out


def _parse(iso: str):
    try:
        s = str(iso).replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


SCOPE_NAMES = {"watch": "The Watch, view only", "watch+study": "The Watch and Study, view only",
               "admin": "Temporary admin (can change settings)"}


def grant_view(g: dict, now: datetime) -> dict:
    exp = _parse(g.get("expires_at"))
    used = _parse(g.get("last_used_at")) if g.get("last_used_at") else None
    v = dict(g)
    v["scope_name"] = SCOPE_NAMES.get(g.get("scope"), g.get("scope"))
    if exp:
        secs = (exp - now).total_seconds()
        v["ends_pt"] = live_now.pacific_date_clock(exp.timestamp())
        days = secs / 86400.0
        v["days_left"] = round(days, 1)
        if g.get("revoked"):
            v["ends_line"] = "Revoked"
        elif secs <= 0:
            v["ends_line"] = "Ended %s" % v["ends_pt"]
        elif days < 1:
            hrs = max(1, int(round(secs / 3600.0)))
            v["ends_line"] = "Ends in %d %s (%s)" % (hrs, "hour" if hrs == 1 else "hours", v["ends_pt"])
        else:
            d = int(days + 0.5)
            v["ends_line"] = "Ends in %d %s (%s)" % (d, "day" if d == 1 else "days", v["ends_pt"])
    else:
        v["ends_line"] = "End date unreadable"
        v["days_left"] = None
    v["used_line"] = ("Last used %s" % live_now.pacific_date_clock(used.timestamp())) if used else "Not used yet"
    return v


def team_action(grants: list, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    views = [grant_view(g, now) for g in (grants or [])]
    live = [v for v in views if v.get("live")]
    past = [v for v in views if not v.get("live")]
    live.sort(key=lambda v: (v.get("days_left") is None, v.get("days_left") or 0))
    admins = [v for v in live if v.get("scope") == "admin"]
    soon = [v for v in live if v.get("days_left") is not None and v["days_left"] <= ENDS_SOON_DAYS]
    if admins:
        a = admins[0]
        more = "" if len(admins) == 1 else " %d temporary admins can change settings." % len(admins)
        top = {"colour": "amber",
               "line": "%s can change settings. %s.%s" % (a.get("label") or "Someone", a["ends_line"], more),
               "step": "Their changes show in Admin activity, where you can undo them. Revoke the link when they are done."}
    elif soon:
        s = soon[0]
        top = {"colour": "amber",
               "line": "%s's link %s." % (s.get("label") or "A", s["ends_line"].replace("Ends", "ends")),
               "step": "Tap Add 7 days if they still need it, or let it end."}
    elif live:
        top = {"colour": "green",
               "line": "%d %s view access. Nothing needs you." % (len(live), "person has" if len(live) == 1 else "people have"),
               "step": ""}
    else:
        top = {"colour": "green", "line": "No one else has access right now. Nothing needs you.", "step": ""}
    return {"top": top, "live": live, "past": past}


def log_action(seal_check: dict, live_undoable: int, last_change: str | None) -> dict:
    if not seal_check.get("ok"):
        return {"colour": "red", "line": "The admin record shows a change: " + seal_check.get("line", ""),
                "step": "Revoke every temporary admin link in Team access first, then look at the record below. "
                        "Nothing was undone by itself."}
    if live_undoable:
        return {"colour": "amber",
                "line": "%d %s by temporary admins %s still in effect." % (
                    live_undoable, "change" if live_undoable == 1 else "changes",
                    "is" if live_undoable == 1 else "are"),
                "step": "Look them over below. Undo any one, or erase them all with the button."}
    return {"colour": "green",
            "line": ("No changes by temporary admins are in effect. Last change %s." % last_change) if last_change
            else "No changes by temporary admins yet. Nothing needs you.",
            "step": ""}
