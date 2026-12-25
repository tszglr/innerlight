"""Partners and partner voices: who can receive the people InnerLight walks
toward help, which kinds of help have no partner yet, and what partners send
back about the process.

Standalone (no Flask), so it can be tested on its own. Stores and reads no
person's words or identity: only partner records, counts of how many times a
kind of help was asked for, and partners' own suggestions.

Words used on screen, kept honest:
  * "asked for this kind of help while they were active" — a request for a
    kind of help is credited to every active partner who covers it, so it is
    not a count of people sent to that one partner.
  * "arrivals they confirmed" — only what the partner told us.
  * "No partner covers this" — someone asked for that kind of help and there
    was no active partner for it (a gap in the network).
"""
from __future__ import annotations

from datetime import datetime, timezone

import live_now

NEVER_SIGNED_IN_DAYS = 7     # an active partner with no sign-in after this long is worth a look
GAP_DAYS = 30                # window for "asked for, and no partner covers it"
QUIET_DAYS = 30              # an active partner with no sign-in for this long is worth a look


def _parse(iso):
    try:
        s = str(iso or "").replace("Z", "+00:00")
        if not s:
            return None
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _times(n):
    return {1: "once", 2: "twice"}.get(int(n), "%d times" % int(n))


def _when(iso):
    dt = _parse(iso)
    return live_now.pacific_date_clock(dt.timestamp()) if dt else ""


def partner_view(p: dict, now: datetime) -> dict:
    v = dict(p)
    made = _parse(p.get("created_at_full") or p.get("created_at"))
    last = _parse(p.get("last_login_at"))
    code_at = _parse(p.get("code_set_at")) or made
    v["made_pt"] = _when(p.get("created_at_full") or p.get("created_at"))
    v["code_pt"] = _when(p.get("code_set_at")) if p.get("code_set_at") else v["made_pt"]
    if last:
        v["signin_line"] = "Last signed in %s" % live_now.pacific_date_clock(last.timestamp())
    else:
        v["signin_line"] = "Has not signed in yet"
    v["never_signed_in"] = last is None
    v["days_since_code"] = round((now - code_at).total_seconds() / 86400.0, 1) if code_at else None
    v["days_since_signin"] = round((now - last).total_seconds() / 86400.0, 1) if last else None
    v["counts_line"] = ("Asked for this kind of help while they were active: %d · Arrivals they confirmed: %d"
                        % (p.get("transfers", 0), p.get("received", 0)))
    return v


def coverage(roles: list, partners: list, gaps: dict) -> list:
    """One row per kind of help: who covers it, and how many times it was asked
    for in the last GAP_DAYS with no active partner."""
    rows = []
    for r in roles:
        active = [p["org"] for p in partners if p.get("role") == r["role"] and p.get("status") == "active"]
        paused = [p["org"] for p in partners if p.get("role") == r["role"] and p.get("status") != "active"]
        g = int(gaps.get(r["role"], 0))
        if active:
            line = "Covered by " + ", ".join(active)
        elif paused:
            line = "Only a paused partner (%s)" % ", ".join(paused)
        else:
            line = "No partner yet"
        if g:
            line += " · asked for %s in the last %d days with no partner" % (_times(g), GAP_DAYS)
        rows.append({"side": r["side"], "role": r["role"], "label": r["label"], "covered": bool(active),
                     "gap": g, "line": line})
    # uncovered kinds that people asked for come first, then other uncovered, then covered
    rows.sort(key=lambda x: (x["covered"], -x["gap"]))
    return rows


def partners_action(partners: list, cov: list, unread: int, now: datetime) -> dict:
    """The one line at the top of Partners."""
    active = [p for p in partners if p.get("status") == "active"]
    asked_gaps = [c for c in cov if not c["covered"] and c["gap"]]
    waiting = [p for p in active if p.get("never_signed_in") and (p.get("days_since_code") or 0) >= NEVER_SIGNED_IN_DAYS]
    quiet = [p for p in active if not p.get("never_signed_in") and (p.get("days_since_signin") or 0) >= QUIET_DAYS]
    if asked_gaps:
        c = asked_gaps[0]
        more = len(asked_gaps) - 1
        line = "People asked for a %s %s in the last %d days, and no partner covers it." % (
            c["label"].lower(), _times(c["gap"]), GAP_DAYS)
        if more:
            line += " %d other kind%s of help %s the same." % (more, "" if more == 1 else "s", "has" if more == 1 else "have")
        return {"colour": "amber", "line": line,
                "step": "Look in Who you can reach below for the kinds of help with no partner, and add one when you find someone.",
                "jump": "pt-coverage"}
    if not active:
        return {"colour": "amber", "line": "No active partners yet, so people who ask for a person are shown public lines only.",
                "step": "Add a partner with the button below when a provider or attorney agrees to receive people.",
                "jump": "pt-add"}
    if unread:
        return {"colour": "amber", "line": "%d new %s from partners in Partner voices." % (unread, "suggestion" if unread == 1 else "suggestions"),
                "step": "Read them in Partner voices and mark each one read.", "jump": "partnervoices"}
    if waiting:
        p = waiting[0]
        return {"colour": "amber", "line": "%s has not signed in since their code was made %s." % (p["org"], p["code_pt"]),
                "step": "Check that they got their code. If they lost it, press New code on their row and give them the new one privately.",
                "jump": "pt-list"}
    if quiet:
        p = quiet[0]
        return {"colour": "amber", "line": "%s has not signed in for %d days." % (p["org"], int(p["days_since_signin"])),
                "step": "Check in with them, or pause them if they no longer take people.", "jump": "pt-list"}
    return {"colour": "green", "line": "%d active %s. Nothing needs you." % (len(active), "partner" if len(active) == 1 else "partners"),
            "step": "", "jump": ""}


def voices_action(suggestions: list) -> dict:
    unread = [s for s in suggestions if not s.get("read")]
    if unread:
        orgs = sorted({s.get("org") or "a partner" for s in unread})
        return {"colour": "amber",
                "line": "%d new %s from %s." % (len(unread), "suggestion" if len(unread) == 1 else "suggestions", ", ".join(orgs[:3]) + ("" if len(orgs) <= 3 else " and others")),
                "step": "Read each one and mark it read. Partners write about the process, never about a person."}
    if suggestions:
        return {"colour": "green", "line": "All %d %s read. Nothing needs you." % (len(suggestions), "suggestion" if len(suggestions) == 1 else "suggestions"), "step": ""}
    return {"colour": "green", "line": "No suggestions yet. Nothing needs you.", "step": ""}
