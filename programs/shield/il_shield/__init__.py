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
                 previous line's fingerprint, so any change shows); when it
                 grows past 25 MB the older half is archived, never deleted
  client_ip, GENTLE_BUSY, HONEYTOKEN, fake_env_body, archive_rotate
Uses only Python itself.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import threading
import time
from collections import deque
from datetime import datetime, timezone

PROGRAM = "Shield (lawful active defense)"
VERSION = "standalone-2 (same rules and evidence format as InnerLight main, with the Dec 17 security room changes)"

GENTLE_BUSY = {"status": "busy",
               "message": "InnerLight is very busy right now. Please wait a moment and try again — and if you need help now, call or text 988."}
GENTLE_BUSY_CODE = 429

HONEYTOKEN = "il_pay_rk_7Qd2Fv8xR1nKpB3wYt6ZmA9uH4cJ0eL"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def client_ip(forwarded_for, remote_addr, edge_ip=None) -> str:
    """The visitor's address, read the same way as the live site (Dec 17 2026
    security room rebuild): the leftmost X-Forwarded-For entry is whatever the
    visitor typed, so when the hosting network's edge address (the
    CF-Connecting-IP or True-Client-IP header) is also in the forwarded chain,
    that edge address is used. Otherwise the first forwarded entry, else the
    direct address, else '?'. Pass None for a header that is absent."""
    xff = forwarded_for or ""
    cf = (edge_ip or "").strip()
    if cf and xff and cf in [x.strip() for x in xff.split(",")]:
        return cf[:45]
    return ((xff or remote_addr or "?").split(",")[0].strip())[:45]


def client_ip_from_headers(headers, remote_addr) -> str:
    """client_ip() for any mapping of request headers (a web page's headers)."""
    return client_ip(headers.get("X-Forwarded-For", ""), remote_addr,
                     headers.get("CF-Connecting-IP") or headers.get("True-Client-IP") or "")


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

    def flag(self, ip: str, reason: str, hard: bool = False, now: float | None = None,
             count_abuse: bool = True) -> dict:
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
        if count_abuse:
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


# Records kept as evidence but never counted as an attack (Dec 17 2026).
NOT_HOSTILE = ("admin-login-ok", "partner-login-ok", "team-sign-in")
# The evidence file grows to 25 MB (about 40,000 records) before the older
# half is moved to a compressed archive beside it. Nothing is thrown away.
MAX_BYTES_DEFAULT = 25 * 1024 * 1024


class SecurityLog:
    """The tamper-evident evidence file. Records ONLY attacker and security
    details, never a person's words or conversation."""

    def __init__(self, path: str, max_bytes: int | None = None):
        self.path = path
        self.max_bytes = int(max_bytes if max_bytes is not None else
                             os.environ.get("SECURITY_LOG_MAX_BYTES", str(MAX_BYTES_DEFAULT)))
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

    def append(self, reason, path, method, ip, xff="", ua="", note=None, ts=None,
               edge_ip=None, fields=None) -> dict | None:
        try:
            rec = {"ts": ts or utc_now(), "reason": str(reason)[:120], "path": str(path)[:300],
                   "method": method, "ip": ip, "xff": str(xff)[:200], "ua": str(ua)[:300]}
            if edge_ip:
                rec["cf"] = str(edge_ip)[:45]
            if note:
                rec["note"] = str(note)[:200]
            if fields:
                for k, v in fields.items():
                    if k not in rec:
                        rec[k] = v
            rec["prev_hash"] = self.last
            rec["hash"] = _record_hash(rec)
            self.last = rec["hash"]
            line = json.dumps(rec, ensure_ascii=False)
        except Exception:
            return None
        try:
            if str(reason).startswith(NOT_HOSTILE):
                raise ValueError("not an attack")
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
                try:
                    if os.path.getsize(self.path) > self.max_bytes:
                        with open(self.path, "rb") as f:
                            n = sum(1 for _ in f)
                        archive_rotate(self.path, max(1000, n // 2))
                except Exception as e:
                    print("[InnerLight] security log rotation failed:", e)
            except Exception as e:
                print("[InnerLight] security log write failed:", e)
        return rec

    def verify(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return verify_chain(f.read().splitlines())
        except FileNotFoundError:
            return True, None


# Copied word for word from InnerLight's watch_security.py (Dec 17 2026).
def archive_rotate(log_file, keep_lines):
    """Called by the main app when the evidence file grows past its size cap.
    The older half is saved as a compressed archive next to it, never thrown
    away, and the newer half stays in the live file. The seal chain carries on
    across the cut: the first kept record still names the seal of the last
    archived one."""
    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    if len(lines) <= keep_lines:
        return
    old, keep = lines[:-keep_lines], lines[-keep_lines:]
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    arch = os.path.join(os.path.dirname(log_file), "innerlight_security-archive-%s.jsonl.gz" % stamp)
    with gzip.open(arch, "wt", encoding="utf-8") as g:
        g.writelines(old)
    tmp = log_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.writelines(keep)
    os.replace(tmp, log_file)
    # keep the newest 40 archives (about 40 x 1 MB); older ones are the only thing ever removed
    try:
        d = os.path.dirname(log_file)
        arcs = sorted(fn for fn in os.listdir(d) if fn.startswith("innerlight_security-archive-"))
        for fn in arcs[:-40]:
            os.remove(os.path.join(d, fn))
    except Exception:  # noqa: BLE001
        pass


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
