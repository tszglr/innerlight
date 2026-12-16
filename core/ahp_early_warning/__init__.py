"""
AHP Early Warning Intelligence Indicator.

Part of the Axiom Harmony Protocol (AHP), by Toshay Zeigler, InnerLight /
God's Love for Us LLC.

It reads free, current cyber security sources (attacks in progress, known
weaknesses, data breaches, official advisories and news), ties what it reads
to what InnerLight actually runs and uses, sets a warning level from 1 to 4,
tightens AHP's guard on its own in careful, undoable steps, and lists the bigger
steps for the founder, so protection is built before an attack instead of
after one.

Runs on its own with only the Python standard library.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from . import engine, inventory, posture, sources, store

__all__ = ["check", "current", "engine", "inventory", "posture", "sources", "store"]

FRESH_HOURS = 48
KEEP_DAYS = 60


def default_fetchers(inv: dict) -> dict:
    # EW_SKIP_SOURCES=axios,hibp turns single sources off without code changes.
    skip = {x.strip() for x in os.environ.get("EW_SKIP_SOURCES", "").split(",") if x.strip()}
    return {k: v for k, v in _all_fetchers(inv).items() if k not in skip}


def _all_fetchers(inv: dict) -> dict:
    return {
        "cisa-kev": sources.fetch_kev,
        "osv": lambda: sources.fetch_osv(inv["packages"]),
        "hibp": sources.fetch_hibp,
        "cisa-advisories": lambda: sources.fetch_feed("cisa-advisories"),
        "axios": lambda: sources.fetch_feed("axios"),
        "threatfox": sources.fetch_threatfox,
    }


def _trim(sigs: list[dict], today, keep_all: bool) -> list[dict]:
    if keep_all:
        return sigs
    out = []
    for s in sigs:
        if engine._days_ago(s.get("date", ""), today) <= KEEP_DAYS:
            out.append(s)
    return out


def check(data_dir: str, requirements_path: str | None = None, fetchers: dict | None = None,
          epss_fetch=None, now: datetime | None = None, env: dict | None = None,
          use_installed: bool = True, on_severe=None) -> dict:
    now = now or datetime.now(timezone.utc)
    today = now.date()
    inv = inventory.build(requirements_path, env, use_installed)
    prev, prev_status = store.load(data_dir)
    fetchers = fetchers if fetchers is not None else default_fetchers(inv)
    epss_fetch = epss_fetch if epss_fetch is not None else sources.fetch_epss

    cache = prev.get("cache", {}) if prev_status == "ok" else {}
    signals, status = {}, {}
    for name, fn in fetchers.items():
        old = cache.get(name, {})
        try:
            sigs, meta = fn()
            # A trusted list that suddenly shrinks a lot looks like tampering
            # or a broken source: keep what was last seen instead.
            if name == "cisa-kev" and old.get("meta", {}).get("count"):
                if meta.get("count", 0) < 0.95 * old["meta"]["count"]:
                    raise sources.SourceError("list shrank sharply; kept the last good copy")
            signals[name] = sigs
            status[name] = {"ok": True, "at": now.isoformat(), "meta": meta, "note": ""}
            cache[name] = {"at": now.isoformat(), "meta": meta,
                           "signals": _trim(sigs, today, keep_all=(name == "osv"))}
        except Exception as exc:  # noqa: BLE001 - every source failure is reported, never fatal
            signals[name] = old.get("signals", [])
            status[name] = {"ok": False, "at": old.get("at", ""), "meta": old.get("meta", {}),
                            "note": str(exc)[:160]}

    def fresh(name):
        at = (cache.get(name) or {}).get("at")
        try:
            return (now - datetime.fromisoformat(at)) <= timedelta(hours=FRESH_HOURS)
        except Exception:
            return False
    blind = not (fresh("cisa-kev") or fresh("osv"))

    # Attack chances only for weaknesses that touch InnerLight.
    cves = []
    for name, sigs in signals.items():
        for s in sigs:
            if s["cves"] and engine.relate(s, inv)["tie"] != "none":
                cves.extend(s["cves"])
    try:
        epss = epss_fetch(cves) if cves else {}
        status["epss"] = {"ok": True, "at": now.isoformat(), "meta": {"scored": len(epss)}, "note": ""}
    except Exception as exc:  # noqa: BLE001
        epss = {}
        status["epss"] = {"ok": False, "at": "", "meta": {}, "note": str(exc)[:160]}

    prev_state = prev.get("state") if prev_status == "ok" else None
    result = engine.assess(signals, inv, epss, prev_state, blind, now)
    if prev_status == "tampered":
        result["level"] = max(result["level"], 2)
        result["name"] = engine.LEVELS[result["level"]]
        result["state"]["level"] = result["level"]
        result["reasons"].append("the saved warning file did not match its seal and was refused")
    prev_level = int((prev_state or {}).get("level", 1))
    result["actions"] = posture.actions(result["items"], len(result["ioc_ips"]))
    result["posture"] = posture.POSTURES[result["level"]]
    result["automatic"] = posture.describe_automatic(result["level"])
    result["sources"] = status
    result["inventory"] = {"packages": inv["packages"], "packages_from": inv["packages_from"],
                           "accounts": sorted(inv["accounts"])}
    result["blind"] = blind
    result["saved_file"] = prev_status
    history = (prev.get("history", []) if prev_status == "ok" else [])[-199:]
    history.append({"at": now.isoformat(), "level": result["level"], "raw": result["raw_level"]})
    result["history"] = history
    if result["level"] == 4 and prev_level < 4 and on_severe:
        try:
            on_severe(result)
            result["phone_alert"] = "sent"
        except Exception as exc:  # noqa: BLE001
            result["phone_alert"] = "failed: " + str(exc)[:80]
    store.save(data_dir, {"state": result["state"], "cache": cache, "history": history,
                          "last": {k: result[k] for k in ("level", "name", "reasons", "checked_at",
                                                          "actions", "automatic", "ioc_ips")}})
    return result


def current(data_dir: str) -> dict:
    """The last saved level and settings, read fast (used on every request)."""
    st, status = store.load(data_dir)
    last = st.get("last") or {}
    level = int(last.get("level", 1)) if status == "ok" else (2 if status == "tampered" else 1)
    return {"level": level, "name": engine.LEVELS[level], "posture": posture.POSTURES[level],
            "ioc_ips": last.get("ioc_ips", []) if status == "ok" else [],
            "checked_at": last.get("checked_at", ""), "saved_file": status}
