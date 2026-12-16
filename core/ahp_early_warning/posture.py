"""
What the warning level changes, and what it asks the founder to do.

Two kinds of change, kept apart on purpose:

  AUTOMATIC: careful, safe, undoable steps that tighten the guard as soon as
  the level rises and loosen it again when the level comes down. They never
  touch crisis chats, the path to a real person, or anyone's saved records.

  FOR THE FOUNDER: bigger steps (updating a package, changing a password,
  making new keys). These are listed with exactly what to do, but they
  always wait for the founder's yes, because they change the live site or
  his accounts.
"""

from __future__ import annotations

# Rate-limit areas the shield may tighten. Everything that serves a person in
# crisis (chat, check-in, connecting to a human, voice, music, saved
# memories) is deliberately NOT in this list and is never slowed.
TIGHTEN_SCOPES = ("join", "feedback", "provfb", "facilities")

POSTURES = {
    1: {"check_every_min": 360, "limit_factor": 1.0, "founder_session_hours": None,
        "pause_temporary_admins": False, "block_attacker_addresses": False,
        "phone_alert": False},
    2: {"check_every_min": 120, "limit_factor": 1.0, "founder_session_hours": None,
        "pause_temporary_admins": False, "block_attacker_addresses": False,
        "phone_alert": False},
    3: {"check_every_min": 60, "limit_factor": 0.6, "founder_session_hours": 8,
        "pause_temporary_admins": False, "block_attacker_addresses": True,
        "phone_alert": False},
    4: {"check_every_min": 15, "limit_factor": 0.4, "founder_session_hours": 2,
        "pause_temporary_admins": True, "block_attacker_addresses": True,
        "phone_alert": True},
}


def describe_automatic(level: int) -> list[str]:
    p = POSTURES[level]
    out = [f"Checks the sources every {p['check_every_min']} minutes"]
    if p["limit_factor"] < 1:
        out.append(f"Sign-up, feedback, provider-feedback and facility-search limits drop to "
                   f"{int(p['limit_factor'] * 100)}% of normal (crisis chats are never slowed)")
    if p["founder_session_hours"]:
        out.append(f"Founder sign-in lasts {p['founder_session_hours']} hours, then asks again")
    if p["block_attacker_addresses"]:
        out.append("Addresses that ThreatFox lists as attacking right now are turned away from "
                   "the founder pages and the sign-up and feedback forms; crisis help stays open "
                   "to everyone (only when ThreatFox's free key is set)")
    if p["pause_temporary_admins"]:
        out.append("Temporary admin links are paused; the founder's own sign-in still works")
    if p["phone_alert"]:
        out.append("The founder's phone is alerted once when the level reaches Severe")
    return out


def actions(items: list[dict], ioc_count: int = 0) -> list[dict]:
    """One plain, tactical step per tied item that needs more than watching."""
    out = []
    seen = set()
    for it in items:
        s, d, tie = it["signal"], it["decision"], it["tie"]
        if d["outcome"] == "Track":
            continue
        ex = s.get("extra", {})
        if tie["tie"] == "direct":
            fixed = ex.get("fixed") or []
            key = ("pkg", ex.get("package"))
            if key in seen:
                continue
            seen.add(key)
            to = fixed[-1] if fixed else "the next fixed version when one is published"
            out.append({"outcome": d["outcome"], "who": "founder",
                        "step": f"Update {ex.get('package')} from {ex.get('running')} to {to}.",
                        "why": d["why"], "ref": s.get("id")})
        elif tie["tie"] == "account":
            acct = tie["matches"][0] if tie["matches"] else "that service"
            key = ("acct", acct)
            if key in seen:
                continue
            seen.add(key)
            out.append({"outcome": d["outcome"], "who": "founder",
                        "step": (f"Change the {acct} password, make sure passkeys or app-based "
                                 f"two-step sign-in are on, and make a new key for InnerLight's "
                                 f"{acct} setting in Render."),
                        "why": d["why"], "ref": s.get("title")})
        elif tie["tie"] == "method":
            key = ("method", tuple(tie["matches"]))
            if key in seen:
                continue
            seen.add(key)
            out.append({"outcome": d["outcome"], "who": "founder",
                        "step": ("Read this report about " + ", ".join(tie["matches"]) +
                                 ". AHP keeps working; a change of method would come to you "
                                 "as a written plan first."),
                        "why": d["why"], "ref": s.get("title")})
        elif tie["tie"] == "stack" and d["outcome"] in ("Attend", "Act", "Track closely"):
            key = ("stack", s.get("id"))
            if key in seen:
                continue
            seen.add(key)
            out.append({"outcome": d["outcome"], "who": "watch",
                        "step": ("Nothing to change unless InnerLight uses this exact product: "
                                 + (s.get("title") or s.get("id"))),
                        "why": d["why"], "ref": s.get("id")})
    if ioc_count:
        out.append({"outcome": "Track", "who": "automatic",
                    "step": f"{ioc_count} attacker addresses are ready for the shield.",
                    "why": "listed by ThreatFox in the last day", "ref": "threatfox"})
    return out
