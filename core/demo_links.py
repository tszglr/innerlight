"""Demonstration links: shareable links that turn on the sample network in
the browser that opens them, now with an end date, a way to turn each one
off, and a count of how often each was opened.

Standalone (no Flask) so it can be tested on its own. Only a fingerprint of
each link is kept, never the link itself, so the list on disk cannot be used
to open demo mode. The first link (made from the admin key, with no end date)
is called the old link here; it keeps working until the founder turns it off.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading

import live_now

_LOCK = threading.Lock()
MAX_DAYS = 30
DEFAULT_DAYS = 7


def _blank():
    return {"links": [], "legacy_off": False, "legacy_opens": 0, "legacy_last": None, "next_id": 1}


def load(path: str) -> dict:
    try:
        with open(path) as f:
            d = json.load(f)
        if isinstance(d, dict):
            b = _blank()
            b.update(d)
            return b
    except Exception:
        pass
    return _blank()


def save(path: str, d: dict) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f)
        os.replace(tmp, path)
    except Exception as e:
        print("[InnerLight] demo links save failed:", str(e)[:120])


def _fp(token: str) -> str:
    return hashlib.sha256(("innerlight-demo::" + str(token)).encode()).hexdigest()


def make(path: str, label: str, days, now: float):
    try:
        days = int(days)
    except Exception:
        days = DEFAULT_DAYS
    days = max(1, min(MAX_DAYS, days))
    token = secrets.token_urlsafe(24)
    with _LOCK:
        d = load(path)
        rec = {"id": int(d.get("next_id") or 1), "label": (str(label or "").strip()[:60] or "Demo link"),
               "fp": _fp(token), "made": now, "expires": now + days * 86400, "opens": 0,
               "last_open": None, "revoked_at": None}
        d["next_id"] = rec["id"] + 1
        d["links"].append(rec)
        d["links"] = d["links"][-200:]
        save(path, d)
    return token, rec


def _live(rec: dict, now: float) -> bool:
    return bool(rec) and not rec.get("revoked_at") and float(rec.get("expires") or 0) > now


def open_link(path: str, token: str, now: float):
    """A visitor opened /demo/<token>. Returns the live record (and counts the
    open) or None. The token is compared by fingerprint only."""
    fp = _fp(token)
    with _LOCK:
        d = load(path)
        for rec in d["links"]:
            if secrets.compare_digest(rec.get("fp", ""), fp):
                if not _live(rec, now):
                    return None
                rec["opens"] = int(rec.get("opens") or 0) + 1
                rec["last_open"] = now
                save(path, d)
                return dict(rec)
    return None


def legacy_open(path: str, now: float) -> bool:
    with _LOCK:
        d = load(path)
        if d.get("legacy_off"):
            return False
        d["legacy_opens"] = int(d.get("legacy_opens") or 0) + 1
        d["legacy_last"] = now
        save(path, d)
    return True


def is_live(path: str, link_id, now: float) -> bool:
    d = load(path)
    if link_id == "legacy":
        return not d.get("legacy_off")
    for rec in d["links"]:
        if rec.get("id") == link_id:
            return _live(rec, now)
    return False


def revoke(path: str, link_id, now: float) -> bool:
    with _LOCK:
        d = load(path)
        for rec in d["links"]:
            if rec.get("id") == link_id and not rec.get("revoked_at"):
                rec["revoked_at"] = now
                save(path, d)
                return True
    return False


def set_legacy(path: str, on: bool) -> None:
    with _LOCK:
        d = load(path)
        d["legacy_off"] = not on
        save(path, d)


def _times(n):
    return {0: "Not opened yet", 1: "Opened once", 2: "Opened twice"}.get(int(n), "Opened %d times" % int(n))


def view(rec: dict, now: float) -> dict:
    live = _live(rec, now)
    exp = float(rec.get("expires") or 0)
    if rec.get("revoked_at"):
        state = "Turned off %s" % live_now.pacific_date_clock(float(rec["revoked_at"]))
    elif not live:
        state = "Ended %s" % live_now.pacific_date_clock(exp)
    else:
        left = exp - now
        state = ("Ends %s" % live_now.pacific_date_clock(exp)) + (
            " (in %d days)" % round(left / 86400) if left >= 1.5 * 86400 else " (within a day)" if left < 86400 else " (in about a day)")
    opens = _times(rec.get("opens") or 0)
    if rec.get("last_open"):
        opens += " · last %s" % live_now.pacific_date_clock(float(rec["last_open"]))
    return {"id": rec.get("id"), "label": rec.get("label", ""), "live": live,
            "made_pt": live_now.pacific_date_clock(float(rec.get("made") or now)), "expires": exp,
            "ends_pt": live_now.pacific_date_clock(exp),
            "state": state, "opens_line": opens}


def board(path: str, now: float, demo_on: bool, sides: list) -> dict:
    d = load(path)
    views = [view(r, now) for r in reversed(d["links"])]
    live = [v for v in views if v["live"]]
    past = [v for v in views if not v["live"]][:10]
    legacy = {"on": not d.get("legacy_off"), "opens_line": _times(d.get("legacy_opens") or 0) + " since counting began" + (
        " · last %s" % live_now.pacific_date_clock(float(d["legacy_last"])) if d.get("legacy_last") else "")}
    return {"live": live, "past": past, "legacy": legacy,
            "top": action(demo_on, sides, live, legacy["on"])}


def action(demo_on: bool, sides: list, live: list, legacy_on: bool) -> dict:
    if demo_on:
        return {"colour": "amber",
                "line": "Demonstration mode is on in your browser: your handoff pages show sample %s." % (
                    "providers and attorneys" if len(sides) > 1 else ("providers" if "clinical" in sides else "attorneys")),
                "step": "Turn it off when you are done showing it, so your own view is real again.",
                "jump": "dm-off"}
    if legacy_on:
        return {"colour": "amber",
                "line": "Your first demo link never ends, and anyone who has it can still open demo mode.",
                "step": "Make a link that ends on its own for your next showing, then turn the old one off.",
                "jump": "dm-links"}
    if live:
        return {"colour": "green",
                "line": "Demonstration mode is off for you. %d demo %s open; the next one ends %s." % (
                    len(live), "link is" if len(live) == 1 else "links are",
                    min(live, key=lambda v: v["expires"])["ends_pt"]),
                "step": "", "jump": ""}
    return {"colour": "green", "line": "Demonstration mode is off, and no demo links are open. Nothing needs you.",
            "step": "", "jump": ""}
