"""InnerLight storage home, as its own program.

Where every InnerLight part keeps its files, and the shared live-state store
(the small SQLite file every server worker reads and writes). Same folder
choice, same file names and the same tables as InnerLight's main program, so
both can read what the other wrote. Uses only Python itself.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time

PROGRAM = "InnerLight storage home"
VERSION = "standalone-1 (same folder, files and tables as InnerLight main)"

PERSISTENT = "/var/data"     # the Render disk; survives every deploy
FALLBACK = "/tmp"            # used only when no disk is mounted; lost on deploy
LIVE_DB_NAME = "innerlight_live.db"


def data_home(persistent: str = PERSISTENT, fallback: str = FALLBACK) -> str:
    """The folder where InnerLight keeps its data (same rule as the live site)."""
    return persistent if os.path.isdir(persistent) else fallback


def is_persistent(home: str | None = None) -> bool:
    return (home or data_home()) == PERSISTENT


def path(name: str, home: str | None = None) -> str:
    """Full path of one data file inside the storage home."""
    return os.path.join(home or data_home(), name)


def warning_line(home: str | None = None) -> str:
    h = home or data_home()
    if h == FALLBACK:
        return ("[InnerLight] WARNING: no persistent disk at /var/data — research data "
                "will NOT survive deploys. Add a Render disk mounted at /var/data.")
    return "[InnerLight] Research data home: /var/data (persistent — survives deploys)"


class LiveStore:
    """The shared live-state store. Same tables as the live site:
    live_state(key, val, updated) and investigations(...)."""

    def __init__(self, db_path: str | None = None, lock: threading.Lock | None = None):
        self.db_path = db_path or path(LIVE_DB_NAME)
        self.lock = lock or threading.Lock()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=4000")
        conn.execute("CREATE TABLE IF NOT EXISTS live_state ("
                     "key TEXT PRIMARY KEY, val TEXT, updated REAL)")
        conn.execute("CREATE TABLE IF NOT EXISTS investigations ("
                     "id INTEGER PRIMARY KEY AUTOINCREMENT, ip TEXT, note TEXT, "
                     "started REAL, last_tick REAL, ended REAL, seconds INTEGER)")
        return conn

    def set(self, key: str, obj) -> bool:
        try:
            with self.lock:
                conn = self.connect()
                try:
                    conn.execute("INSERT INTO live_state(key,val,updated) VALUES(?,?,?) "
                                 "ON CONFLICT(key) DO UPDATE SET val=excluded.val, updated=excluded.updated",
                                 (key, json.dumps(obj, ensure_ascii=False), time.time()))
                    conn.commit()
                finally:
                    conn.close()
            return True
        except Exception as e:
            print("[live-store] set failed:", str(e)[:100])
            return False

    def get(self, key: str, default=None):
        try:
            with self.lock:
                conn = self.connect()
                try:
                    row = conn.execute("SELECT val FROM live_state WHERE key=?", (key,)).fetchone()
                finally:
                    conn.close()
            return json.loads(row[0]) if row else default
        except Exception:
            return default

    def all(self, prefix: str) -> dict:
        try:
            with self.lock:
                conn = self.connect()
                try:
                    rows = conn.execute("SELECT key, val FROM live_state WHERE key LIKE ?",
                                        (prefix + "%",)).fetchall()
                finally:
                    conn.close()
            out = {}
            for k, v in rows:
                try:
                    out[k[len(prefix):]] = json.loads(v)
                except Exception:
                    continue
            return out
        except Exception:
            return {}

    def cleanup(self, prefix: str, ttl: float) -> None:
        try:
            cutoff = time.time() - ttl
            with self.lock:
                conn = self.connect()
                try:
                    conn.execute("DELETE FROM live_state WHERE key LIKE ? AND updated < ?",
                                 (prefix + "%", cutoff))
                    conn.commit()
                finally:
                    conn.close()
        except Exception:
            pass


def self_check(tmp_dir: str | None = None) -> list[tuple[str, bool]]:
    import tempfile
    d = tmp_dir or tempfile.mkdtemp(prefix="il-storage-check-")
    s = LiveStore(os.path.join(d, LIVE_DB_NAME))
    s.set("check:one", {"calm": 1})
    s.set("check:two", [1, 2])
    res = [("saves and reads back", s.get("check:one") == {"calm": 1}),
           ("lists by name start", s.all("check:") == {"one": {"calm": 1}, "two": [1, 2]})]
    s.cleanup("check:", -1)
    res.append(("clears old entries", s.all("check:") == {}))
    import sys
    res.append(("runs with no web framework loaded", "flask" not in sys.modules and "werkzeug" not in sys.modules))
    return res
