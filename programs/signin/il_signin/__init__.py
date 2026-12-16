"""InnerLight founder sign-in, as its own program.

Checks the founder's key, says who may open which room, and keeps the team
access links (time-limited, revocable, never permanent). Same rules, same
session secret recipe and the same access-link table as InnerLight's main
program. Uses only Python itself.

Who may open what (unchanged):
  founder                 everything, including the reserved powers
  team scope "admin"      operations room (every change journaled), never the reserved powers
  team scope "watch+study" the Watch and the Founder's Study, read only
  team scope "watch"      the Watch, read only
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

PROGRAM = "InnerLight founder sign-in"
VERSION = "standalone-1 (same rules, session recipe and access-link table as InnerLight main)"
SCOPES = ("watch", "watch+study", "admin")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _admin_key(admin_key=None) -> str:
    return admin_key if admin_key is not None else os.environ.get("ADMIN_KEY", "unset")


def founder_session_secret(admin_key: str | None = None) -> str:
    """The secret that seals sign-in cookies (same recipe as the live site)."""
    return hashlib.sha256(("innerlight-founder-session::" + _admin_key(admin_key)).encode()).hexdigest()


def check_founder_login(username: str, password: str, admin_key: str | None = None,
                        admin_user: str | None = None) -> bool:
    """True only for the founder's exact name and key. No key set means no one signs in."""
    key = admin_key if admin_key is not None else os.environ.get("ADMIN_KEY", "")
    user = admin_user if admin_user is not None else os.environ.get("ADMIN_USER", "founder")
    return bool(key) and secrets.compare_digest(password or "", key) and secrets.compare_digest(username or "", user)


def has_admin_access(sess) -> bool:
    return bool(sess.get("founder_ok")) or sess.get("team_scope") == "admin"


def has_watch_access(sess) -> bool:
    return bool(sess.get("founder_ok")) or sess.get("team_scope") in ("watch", "watch+study", "admin")


def has_study_access(sess) -> bool:
    return bool(sess.get("founder_ok")) or sess.get("team_scope") in ("watch+study", "admin")


def is_founder(sess) -> bool:
    """The reserved powers check the founder alone."""
    return bool(sess.get("founder_ok"))


def grant_hash(code: str, admin_key: str | None = None) -> str:
    return hmac.new(_admin_key(admin_key).encode(), ("grant::" + code).encode(), hashlib.sha256).hexdigest()


class AccessLinks:
    """Team access links, kept in the same access_grants table the live site uses."""

    def __init__(self, db_path: str, lock: threading.Lock | None = None, admin_key: str | None = None):
        self.db_path, self.lock, self.admin_key = db_path, lock or threading.Lock(), admin_key

    def _db(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute(
            "CREATE TABLE IF NOT EXISTS access_grants ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, code_hash TEXT NOT NULL, "
            "label TEXT, scope TEXT NOT NULL DEFAULT 'watch', "
            "created_at TEXT NOT NULL, expires_at TEXT NOT NULL, "
            "revoked INTEGER NOT NULL DEFAULT 0)")
        return conn

    def create(self, label: str = "team member", scope: str = "watch", days=None) -> dict:
        if scope not in SCOPES:
            scope = "watch"
        default_days = 10 if scope == "admin" else 7
        try:
            days = int(default_days if days is None else days)
        except Exception:
            days = default_days
        days = max(1, min(90, days))   # the founder's rule: no permanent links (90-day cap)
        code = secrets.token_urlsafe(18)
        exp = (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
        with self.lock:
            conn = self._db()
            try:
                conn.execute("INSERT INTO access_grants (code_hash, label, scope, created_at, expires_at, revoked) "
                             "VALUES (?,?,?,?,?,0)", (grant_hash(code, self.admin_key), label, scope, utc_now(), exp))
                conn.commit()
            finally:
                conn.close()
        return {"code": code, "url": "/team/" + code, "label": label, "scope": scope, "expires_at": exp, "days": days}

    def check(self, code: str):
        """The link's scope if it is live, unexpired and not revoked; else None."""
        if not code:
            return None
        h, now = grant_hash(code, self.admin_key), utc_now()
        try:
            with self.lock:
                conn = self._db()
                try:
                    row = conn.execute("SELECT scope, expires_at, revoked FROM access_grants "
                                       "WHERE code_hash=?", (h,)).fetchone()
                finally:
                    conn.close()
            if not row or row["revoked"] or row["expires_at"] < now:
                return None
            return row["scope"]
        except Exception:
            return None

    def label(self, code: str):
        if not code:
            return None
        try:
            with self.lock:
                conn = self._db()
                try:
                    row = conn.execute("SELECT label FROM access_grants WHERE code_hash=?",
                                       (grant_hash(code, self.admin_key),)).fetchone()
                finally:
                    conn.close()
            return row["label"] if row else None
        except Exception:
            return None

    def revoke(self, grant_id: int) -> None:
        with self.lock:
            conn = self._db()
            try:
                conn.execute("UPDATE access_grants SET revoked=1 WHERE id=?", (grant_id,))
                conn.commit()
            finally:
                conn.close()


def self_check():
    import sys
    import tempfile
    links = AccessLinks(os.path.join(tempfile.mkdtemp(prefix="il-signin-check-"), "oncall.db"), admin_key="check-key")
    g = links.create("check", "watch", days=500)
    return [("the founder's exact name and key sign in", check_founder_login("founder", "k", "k", "founder")),
            ("a wrong key does not", not check_founder_login("founder", "x", "k", "founder")),
            ("no key set means no one signs in", not check_founder_login("founder", "", "", "founder")),
            ("a view link opens the Watch only", has_watch_access({"team_scope": "watch"}) and not has_study_access({"team_scope": "watch"}) and not has_admin_access({"team_scope": "watch"})),
            ("an admin link never gets the reserved powers", has_admin_access({"team_scope": "admin"}) and not is_founder({"team_scope": "admin"})),
            ("links are capped at 90 days", g["days"] == 90 and links.check(g["code"]) == "watch"),
            ("runs with no web framework loaded", "flask" not in sys.modules)]
