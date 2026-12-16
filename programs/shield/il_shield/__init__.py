"""Shield, InnerLight's lawful active defense, as its own program.

DETER, DECEIVE, WITHSTAND, DELIVER TO JUSTICE, up to the line and never over:
everything here is purely local defense and lawful logging. It never hacks
back, scans, probes or touches an attacker's system.

SAFETY OUTRANKS SECURITY: the slow-down and lockout are for sign-in pages and
decoys only, never for a person in crisis.

The same rules as InnerLight's main program, without needing a web site:
  RateLimiter    per-address sliding-window limits
  DailyBudget    each costly service's daily ceiling
  AbuseCounter   blocks counted for the founder's dashboard
  HostileTracker slow-down, then temporary lockout, for hostile visitors
  SecurityLog    the tamper-evident evidence file (each line carries the
                 previous line's fingerprint, so any change shows)
  client_ip, GENTLE_BUSY, HONEYTOKEN, fake_env_body
Uses only Python itself.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections import deque
from datetime import datetime, timezone

PROGRAM = "Shield (lawful active defense)"
VERSION = "standalone-1 (same rules and evidence format as InnerLight main)"

GENTLE_BUSY = {"status": "busy",
               "message": "InnerLight is very busy right now. Please wait a moment and try again — and if you need help now, call or text 988."}
GENTLE_BUSY_CODE = 429

HONEYTOKEN = "il_pay_rk_7Qd2Fv8xR1nKpB3wYt6ZmA9uH4cJ0eL"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def client_ip(forwarded_for, remote_addr) -> str:
    """The visitor's address, read the same way as the live site:
    the first X-Forwarded-For entry, else the direct address, else '?'.
    Pass forwarded_for=None when the header is absent."""
    raw = forwarded_for if forwarded_for is not None else (remote_addr or "?")
    return raw.split(",")[0].strip()[:45]


class AbuseCounter:
    def __init__(self):
        self.state = {"day": "", "blocked": 0}

    def mark(self, day: str | None = None) -> None:
        day = day or time.strftime("%Y-%m-%d")
        if self.state["day"] != day:
            self.state["day"] = day
            self.state["blocked"] = 0
        self.state["blocked"] += 1

    def blocked_today(self, day: str | None = None) -> int:
        day = day or time.strftime("%Y-%m-%d")
        return self.state.get("blocked", 0) if self.state.get("day") == day else 0


class RateLimiter:
    """Sliding-window per-address limiter (same as _rate_ok)."""

    def __init__(self, abuse: AbuseCounter | None = None, max_keys: int = 20000, trim: int = 5000):
        self.abuse = abuse or AbuseCounter()
        self.max_keys, self.trim = max_keys, trim
        self.windows: dict = {}
        self.lock = threading.Lock()

    def allow(self, scope: str, ip: str, limit: int, window_sec: float,
              is_test: bool = False, now: float | None = None) -> bool:
        if is_test:
            return True   # the Test Lab must never use up real people's limits
        key = scope + "|" + ip
        now = time.time() if now is None else now
        with self.lock:
            q = self.windows.get(key)
            if q is None:
                q = deque()
                self.windows[key] = q
            while q and now - q[0] > window_sec:
                q.popleft()
            if len(q) >= limit:
                self.abuse.mark()
                return False
            q.append(now)
            if len(self.windows) > self.max_keys:
                for k in list(self.windows.keys())[:self.trim]:
                    self.windows.pop(k, None)
        return True


DEFAULT_CAPS = {"claude": 1500, "deepgram": 300, "voice": 600, "connect": 60, "memory": 300}
CAP_ENV = {"claude": "CAP_CLAUDE_PER_DAY", "deepgram": "CAP_DEEPGRAM_PER_DAY",
           "voice": "CAP_VOICE_PER_DAY", "connect": "CAP_CONNECT_PER_DAY",
           "memory": "CAP_MEMORY_PER_DAY"}


def caps_from_env(env=None) -> dict:
    env = os.environ if env is None else env
    return {k: int(env.get(CAP_ENV[k], str(v))) for k, v in DEFAULT_CAPS.items()}


class DailyBudget:
    """Each costly service's daily ceiling (same as _budget_ok)."""

    def __init__(self, caps: dict | None = None, abuse: AbuseCounter | None = None):
        self.caps = caps if caps is not None else caps_from_env()
        self.abuse = abuse or AbuseCounter()
        self.state = {"day": "", "counts": {}}
        self.lock = threading.Lock()

    def allow(self, kind: str, is_test: bool = False, day: str | None = None) -> bool:
        if is_test:
            return True   # Test Lab rounds are capped by the lab itself
        day = day or time.strftime("%Y-%m-%d")
        with self.lock:
            if self.state["day"] != day:
                self.state["day"] = day
                self.state["counts"] = {}
            c = self.state["counts"].get(kind, 0)
            if c >= self.caps.get(kind, 10 ** 9):
                self.abuse.mark()
                return False
            self.state["counts"][kind] = c + 1
        return True

    def used(self) -> dict:
        with self.lock:
            return dict(self.state.get("counts", {}))


class HostileTracker:
    """Slow-down, then temporary lockout (same as _flag_hostile and _defend).
    verdict() returns ("block", 0), ("slow", seconds) or ("pass", 0); the
    caller does the waiting, so this program never pauses anything itself."""

    def __init__(self, abuse: AbuseCounter | None = None, max_keys: int = 10000, trim: int = 3000):
        self.abuse = abuse or AbuseCounter()
        self.max_keys, self.trim = max_keys, trim
        self.hostile: dict = {}
        self.lock = threading.Lock()

    def flag(self, ip: str, reason: str, hard: bool = False, now: float | None = None) -> dict:
        now = time.time() if now is None else now
        with self.lock:
            h = self.hostile.get(ip)
            if h is None:
                h = {"offenses": 0, "first": now, "block_until": 0.0, "reason": str(reason)[:80]}
                self.hostile[ip] = h
            h["offenses"] += 1
            h["last"] = now
            h["reason"] = str(reason)[:80]
            if hard or h["offenses"] >= 5:
                h["block_until"] = now + min(900.0, 60.0 * (h["offenses"] - 4))
            if len(self.hostile) > self.max_keys:
                for k in list(self.hostile.keys())[:self.trim]:
                    self.hostile.pop(k, None)
            out = dict(h)
        self.abuse.mark()
        return out

    def verdict(self, ip: str, now: float | None = None):
        now = time.time() if now is None else now
        with self.lock:
            h = self.hostile.get(ip)
            if not h:
                return ("pass", 0.0)
            offenses = h.get("offenses", 0)
            block_until = h.get("block_until", 0.0)
        if block_until and now < block_until:
            return ("block", 0.0)
        if offenses > 0:
            return ("slow", min(3.0, 0.5 * offenses))
        return ("pass", 0.0)


def _record_hash(rec: dict) -> str:
    return hashlib.sha256(
        ((rec.get("prev_hash") or "") + "|" + json.dumps(
            {k: rec[k] for k in sorted(rec) if k != "hash"},
            ensure_ascii=False, sort_keys=True)).encode("utf-8")).hexdigest()


def verify_chain(lines):
    """Walk the evidence chain; returns (intact, first_break_index_or_None).
    Same rules as the live site's _sec_chain_verify."""
    prev = None
    for i, ln in enumerate(lines):
        try:
            r = json.loads(ln)
        except Exception:
            return False, i
        if "hash" not in r:
            prev = None
            continue
        if prev is not None and r.get("prev_hash") != prev:
            return False, i
        if _record_hash(r) != r.get("hash"):
            return False, i
        prev = r["hash"]
    return True, None


class SecurityLog:
    """The tamper-evident evidence file. Records ONLY attacker and security
    details, never a person's words or conversation."""

    def __init__(self, path: str, max_lines: int = 5000):
        self.path = path
        self.max_lines = max_lines
        self.lock = threading.Lock()
        self.last = "genesis"
        self.counts = {"attacks": 0, "honeypots": 0, "paths": {}}
        self._boot()

    def _boot(self):
        try:
            if os.path.exists(self.path):
                with open(self.path, "rb") as f:
                    tail = f.readlines()[-1:]
                if tail:
                    self.last = json.loads(tail[0]).get("hash", "genesis")
        except Exception:
            pass

    def append(self, reason, path, method, ip, xff="", ua="", note=None, ts=None) -> dict | None:
        try:
            rec = {"ts": ts or utc_now(), "reason": str(reason)[:120], "path": str(path)[:300],
                   "method": method, "ip": ip, "xff": str(xff)[:200], "ua": str(ua)[:300]}
            if note:
                rec["note"] = str(note)[:200]
            rec["prev_hash"] = self.last
            rec["hash"] = _record_hash(rec)
            self.last = rec["hash"]
            line = json.dumps(rec, ensure_ascii=False)
        except Exception:
            return None
        try:
            self.counts["attacks"] += 1
            if str(reason).startswith("honeypot"):
                self.counts["honeypots"] += 1
            pk = rec.get("path", "?")
            self.counts["paths"][pk] = self.counts["paths"].get(pk, 0) + 1
        except Exception:
            pass
        with self.lock:
            try:
                os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            except Exception:
                pass
            try:
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
                with open(self.path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                if len(lines) > self.max_lines:
                    with open(self.path, "w", encoding="utf-8") as f:
                        f.writelines(lines[-(self.max_lines // 2):])
            except Exception as e:
                print("[InnerLight] security log write failed:", e)
        return rec

    def verify(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return verify_chain(f.read().splitlines())
        except FileNotFoundError:
            return True, None


def fake_env_body() -> str:
    """A believable but entirely fake settings file for the decoy, seeded with
    the trap credential so any reuse of it gives the visitor away."""
    return (
        "# production environment\n"
        "APP_ENV=production\n"
        "DB_HOST=10.0.0.14\n"
        "DB_USER=iladmin\n"
        "DB_PASSWORD=Str0ng-Pg-2026!\n"
        "SECRET_KEY=9f2c1a7e4b6d8c0f13579bdf2468ace0\n"
        "API_KEY=" + HONEYTOKEN + "\n"
        "PAYMENT_SECRET=il_pay_rk_4Tz9Xb2Qv7Dm1Ns8Wc6Yg0Hf3Jp5Lr\n"
    )


def self_check():
    import sys
    import tempfile
    r = RateLimiter()
    seq = [r.allow("t", "1.2.3.4", 3, 60, now=100.0 + i) for i in range(5)]
    later = r.allow("t", "1.2.3.4", 3, 60, now=200.0)
    h = HostileTracker()
    for _ in range(5):
        h.flag("5.6.7.8", "honeypot:check")
    log = SecurityLog(os.path.join(tempfile.mkdtemp(prefix="il-shield-check-"), "sec.jsonl"))
    for i in range(3):
        log.append("check", "/x", "GET", "1.1.1.1")
    with open(log.path) as f:
        lines = f.read().splitlines()
    lines[1] = lines[1].replace("check", "chek")
    return [("limits an address after its allowance", seq == [True, True, True, False, False]),
            ("lets it back in after the window", later),
            ("locks out after five offenses", h.verdict("5.6.7.8")[0] == "block"),
            ("never limits the lab's own practice visits", r.allow("t", "1.2.3.4", 3, 60, is_test=True, now=101.0)),
            ("evidence file proves it is unaltered", log.verify() == (True, None)),
            ("evidence file shows a changed line", verify_chain(lines) == (False, 1)),
            ("runs with no web framework loaded", "flask" not in sys.modules)]
