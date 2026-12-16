"""
The thinking part of the early warning indicator.

1. Tie each signal to InnerLight (does it touch something we run, use or
   sign in to?).
2. Decide what each tied signal calls for, using the four outcomes that the
   U.S. CISA uses to sort weaknesses (SSVC: Track, Track closely, Attend,
   Act), worked out from what InnerLight actually is.
3. Watch for surges: days when attacks, breaches or headlines jump well
   above their usual level, measured with a simple count model (Poisson)
   that research found steadier than heavier forecasting on short, bursty
   data.
4. Set one warning level, 1 to 4, that only goes up at once and only comes
   down one step at a time after a calm period, so a quiet feed, an outage or
   someone tampering with a feed can never drop the guard suddenly.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta, timezone

LEVELS = {1: "Calm", 2: "Watchful", 3: "Raised", 4: "Severe"}
OUTCOMES = ["Track", "Track closely", "Attend", "Act"]

# Words that suggest a weakness can be used from far away without signing in,
# by a program, at scale.
_AUTOMATABLE = ["remote", "unauthenticated", "without authentication", "network",
                "arbitrary code", "remote code", "pre-auth", "wormable", "http request",
                "crafted request"]
_TOTAL_IMPACT = ["arbitrary code", "remote code", "code execution", "execute arbitrary",
                 "authentication bypass", "bypass authentication", "privilege escalation",
                 "take over", "takeover", "credential", "secret", "private key", "decrypt"]
_SECRET_DATA = {"passwords", "auth tokens", "api keys", "security questions and answers",
                "credit cards", "partial credit card data", "bank account numbers",
                "browser stored credentials", "session tokens", "private messages"}


def _today(now: datetime | None) -> date:
    return (now or datetime.now(timezone.utc)).date()


def _days_ago(d: str, today: date) -> int:
    try:
        return (today - date.fromisoformat(d[:10])).days
    except Exception:
        return 10_000


def _words(text: str) -> str:
    return " " + re.sub(r"\s+", " ", (text or "").lower()) + " "


def _hit(blob: str, words) -> bool:
    return any(w in blob for w in words)


def version_tuple(v: str):
    parts = []
    for p in re.split(r"[.\-+]", str(v)):
        m = re.match(r"(\d+)", p)
        parts.append(int(m.group(1)) if m else 0)
    return tuple(parts)


# --------------------------------------------------------------------------
# 1. Tie a signal to InnerLight
# --------------------------------------------------------------------------
def relate(sig: dict, inv: dict) -> dict:
    """Return {tie, matches}. tie is one of:
    direct  - a package InnerLight runs, at the version it runs
    account - a service InnerLight or the founder signs in to
    method  - one of the locking methods AHP uses
    stack   - the same kind of software InnerLight is built on
    none    - nothing InnerLight runs or uses
    """
    blob = _words(sig.get("title", "") + " " + sig.get("text", "") + " " +
                  " ".join(sig.get("products", [])))
    if sig.get("kind") == "vuln" and sig.get("extra", {}).get("direct"):
        ex = sig["extra"]
        # A second check instead of taking one source's word alone: if the
        # version InnerLight runs is already at or past the newest fixed
        # version, the weakness is set aside.
        fixed = ex.get("fixed") or []
        if fixed and version_tuple(ex.get("running", "0")) >= max(version_tuple(f) for f in fixed):
            return {"tie": "none", "matches": [], "set_aside": "already at or past the fix"}
        return {"tie": "direct", "matches": [ex.get("package", "")]}
    if sig.get("kind") == "breach":
        dom = sig.get("extra", {}).get("domain", "")
        names = sig.get("products", [])
        for acct, words in inv.get("accounts", {}).items():
            if any((w == dom) or (w in names) for w in words):
                return {"tie": "account", "matches": [acct]}
        return {"tie": "none", "matches": []}
    for acct, words in inv.get("accounts", {}).items():
        if sig.get("kind") in ("news", "advisory") and _hit(blob, [" " + w for w in words if "." in w]):
            if _hit(blob, ["breach", "hack", "compromis", "leak", "stolen"]):
                return {"tie": "account", "matches": [acct]}
    m = [k for k, ws in inv.get("ahp_methods", {}).items() if _hit(blob, ws)]
    if m and _hit(blob, ["weak", "broken", "break", "attack", "flaw", "vulnerab",
                         "deprecat", "forg", "recover", "side-channel", "side channel"]):
        return {"tie": "method", "matches": m}
    s = [k for k, ws in inv.get("stack_words", {}).items() if _hit(blob, ws)]
    if s:
        return {"tie": "stack", "matches": s}
    return {"tie": "none", "matches": []}


# --------------------------------------------------------------------------
# 2. Decide what a tied signal calls for
# --------------------------------------------------------------------------
def decide(sig: dict, tie: dict, inv: dict, epss: dict, kev_cves: set,
           today: date) -> dict:
    blob = _words(sig.get("title", "") + " " + sig.get("text", ""))
    cves = sig.get("cves", [])
    probs = [epss[c]["epss"] for c in cves if c in epss]
    pct = [epss[c]["percentile"] for c in cves if c in epss]
    if sig.get("kind") in ("exploited", "ioc") or any(c in kev_cves for c in cves):
        exploitation = "active"
    elif (probs and max(probs) >= 0.10) or (pct and max(pct) >= 0.95):
        exploitation = "likely"
    else:
        exploitation = "none seen"
    automatable = _hit(blob, _AUTOMATABLE)
    impact = "total" if _hit(blob, _TOTAL_IMPACT) else "partial"
    t = tie["tie"]
    public = any(p in inv.get("public_facing", []) for p in tie["matches"]) or (
        t == "stack" and _hit(blob, ["flask", "werkzeug", "jinja", "gunicorn", "python"]))
    age = _days_ago(sig.get("date", ""), today)
    why = []
    if t == "direct":
        if exploitation == "active":
            outcome = "Act"; why.append("it is in a package InnerLight runs and attackers are using it")
        elif exploitation == "likely":
            outcome = "Act" if (automatable or public) else "Attend"
            why.append("it is in a package InnerLight runs and attacks are likely soon")
        else:
            outcome = "Attend" if (public or impact == "total") else "Track closely"
            why.append("it is in a package InnerLight runs")
    elif t == "account":
        taken = {d.lower() for d in sig.get("extra", {}).get("data", [])}
        if age <= 45 and (taken & _SECRET_DATA or sig.get("kind") != "breach"):
            outcome = "Act"; why.append("a service InnerLight signs in to reports a breach of sign-in data")
        elif age <= 45:
            outcome = "Attend"; why.append("a service InnerLight signs in to reports a breach")
        else:
            outcome = "Track"; why.append("an older breach at a service InnerLight uses")
    elif t == "method":
        outcome = "Attend"; why.append("it speaks of a weakness in a locking method AHP uses")
    elif t == "stack":
        if exploitation == "active" and public:
            outcome = "Attend"; why.append("attackers are using a weakness in the same kind of software InnerLight runs")
        elif exploitation == "active":
            outcome = "Track closely"; why.append("attackers are using a weakness near InnerLight's kind of software")
        else:
            outcome = "Track"; why.append("same kind of software as InnerLight")
    else:
        outcome = "Track"
    if probs:
        why.append(f"attack chance in the next 30 days about {max(probs):.0%}")
    return {"outcome": outcome, "exploitation": exploitation, "automatable": automatable,
            "impact": impact, "public": public, "why": "; ".join(why)}


# --------------------------------------------------------------------------
# 3. Surges
# --------------------------------------------------------------------------
def poisson_tail(k: int, lam: float) -> float:
    """Chance of seeing k or more events on a day when lam is the usual
    daily average. Small numbers mean today is unusual."""
    if k <= 0:
        return 1.0
    lam = max(lam, 0.05)
    term = math.exp(-lam)
    cdf = term
    for i in range(1, k):
        term *= lam / i
        cdf += term
    return max(0.0, 1.0 - cdf)


def daily_counts(signals: list[dict], today: date, days: int = 35) -> list[int]:
    counts = [0] * days
    for s in signals:
        a = _days_ago(s.get("date", ""), today)
        if 0 <= a < days:
            counts[days - 1 - a] += 1
    return counts


def surge(signals: list[dict], today: date, window: int = 7) -> dict:
    """Compare the last `window` days with the 28 days before them."""
    counts = daily_counts(signals, today, 28 + window)
    base = counts[:28]
    recent = sum(counts[28:])
    lam = (sum(base) / 28.0) * window
    p = poisson_tail(recent, lam)
    return {"recent": recent, "usual": round(lam, 1), "p": p,
            "surge": recent >= 3 and p < 0.01,
            "ratio": round(recent / lam, 1) if lam > 0 else None}


# --------------------------------------------------------------------------
# 4. The overall level
# --------------------------------------------------------------------------
def raw_level(decisions: list[dict], surges: dict, blind: bool) -> tuple[int, list[str]]:
    reasons = []
    level = 1
    outs = [d["decision"]["outcome"] for d in decisions]
    if "Act" in outs:
        level = 4; reasons.append("something InnerLight runs or uses needs action now")
    elif "Attend" in outs:
        level = 3; reasons.append("something close to InnerLight needs attention soon")
    elif "Track closely" in outs:
        level = 2; reasons.append("something near InnerLight is being watched closely")
    tied_surge = [k for k, v in surges.items() if v.get("surge") and k in ("tied", "accounts")]
    any_surge = [k for k, v in surges.items() if v.get("surge")]
    if tied_surge:
        level = max(level, 3); reasons.append("a surge in activity tied to InnerLight's kind of system")
    elif any_surge:
        level = max(level, 2); reasons.append("a surge in attacks or breaches overall: " + ", ".join(any_surge))
    if blind:
        level = max(level, 2); reasons.append("the main sources could not be read, and losing sight calls for more care")
    return level, reasons


def settle_level(raw: int, prev: dict | None, now: datetime, calm_hours: int = 24) -> dict:
    """Up at once; down one step at a time, only after `calm_hours` with
    the raw level lower than the current one."""
    if not prev:
        return {"level": raw, "since": now.isoformat(), "lower_since": None}
    cur = int(prev.get("level", 1))
    if raw >= cur:
        since = prev.get("since") if raw == cur else now.isoformat()
        return {"level": raw, "since": since, "lower_since": None}
    lower_since = prev.get("lower_since") or now.isoformat()
    try:
        waited = (now - datetime.fromisoformat(lower_since)).total_seconds() / 3600
    except Exception:
        waited = 0
    if waited >= calm_hours:
        return {"level": cur - 1, "since": now.isoformat(),
                "lower_since": now.isoformat() if raw < cur - 1 else None}
    return {"level": cur, "since": prev.get("since"), "lower_since": lower_since}


def assess(signals_by_source: dict, inv: dict, epss: dict, prev: dict | None,
           blind: bool, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    today = _today(now)
    all_sigs = [s for v in signals_by_source.values() for s in v]
    kev_cves = {c for s in signals_by_source.get("cisa-kev", []) for c in s["cves"]}
    tied = []
    for s in all_sigs:
        if s["kind"] == "ioc":
            continue
        tie = relate(s, inv)
        if tie["tie"] == "none":
            continue
        # Old items that are not about a package we run are history, not warnings.
        if tie["tie"] != "direct" and _days_ago(s.get("date", ""), today) > 90:
            continue
        d = decide(s, tie, inv, epss, kev_cves, today)
        tied.append({"signal": s, "tie": tie, "decision": d})
    rank = {o: i for i, o in enumerate(OUTCOMES)}
    tied.sort(key=lambda x: x["signal"].get("date", ""), reverse=True)
    tied.sort(key=lambda x: rank[x["decision"]["outcome"]], reverse=True)
    surges = {
        "exploited": surge(signals_by_source.get("cisa-kev", []), today),
        "breaches": surge(signals_by_source.get("hibp", []), today),
        "headlines": surge(signals_by_source.get("axios", []) + signals_by_source.get("cisa-advisories", []), today),
        "tied": surge([t["signal"] for t in tied if t["tie"]["tie"] in ("stack", "method")], today),
        "accounts": surge([t["signal"] for t in tied if t["tie"]["tie"] == "account"], today),
    }
    raw, reasons = raw_level(tied, surges, blind)
    settled = settle_level(raw, prev, now)
    held = settled["level"] > raw
    if held:
        reasons.append("held at this level until 24 calm hours pass")
    return {"level": settled["level"], "name": LEVELS[settled["level"]], "raw_level": raw,
            "state": settled, "reasons": reasons, "items": tied, "surges": surges,
            "ioc_ips": sorted({s["extra"]["ip"] for s in signals_by_source.get("threatfox", [])}),
            "checked_at": now.isoformat()}
