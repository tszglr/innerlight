"""InnerLight simulation room (the Proving Ground), as its own program.

A fully quarantined simulation of InnerLight under load, for investors,
university research students, and as a policy testbed. Its law: the
simulation never touches real records. It writes only sim:* keys in the
live-state store and carries the SIMULATED label on every screen.

The three *_copy.py files are copied word for word from InnerLight's live
main program, so the simulation cannot drift from it:
  room_copy.py     the whole Proving Ground part (its rules, model and web addresses)
  metrics_copy.py  the synthetic national-scale numbers the Watch panels show
  kb_copy.py       the Shield's learning cards the security mirror shows
  kb_new_copy.py   the newer cards the security room adds to them (copied
                   word for word from watch_security.py, merged the same way)
This file only hands them what they need: the live-state store, the founder
sign-in check, and Flask.
"""
from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

PROGRAM = "InnerLight simulation room (the Proving Ground)"
VERSION = "standalone-1 (copied word for word from InnerLight main)"
HERE = Path(__file__).resolve().parent
COPIES = ("kb_copy.py", "kb_new_copy.py", "metrics_copy.py", "room_copy.py")

_here = HERE.parent.parent
for _p in ("signin", "storage"):
    if (_here / _p).is_dir() and str(_here / _p) not in sys.path:
        sys.path.append(str(_here / _p))


class _AppShim:
    """Lets the copied part say @app.route(...) and app.response_class(...)."""

    def __init__(self, bp):
        from flask import Response
        self.route = bp.route
        self.response_class = Response


def build(store=None):
    """Load the copied part. Returns (blueprint, namespace)."""
    from flask import Blueprint, jsonify, request, session
    import il_signin
    import il_storage
    if store is None:
        store = il_storage.LiveStore()
        store.connect()
    bp = Blueprint("simulation_room", __name__)
    ns = {"__name__": "simulation_room.copied", "app": _AppShim(bp), "jsonify": jsonify,
          "request": request, "session": session, "hashlib": hashlib, "time": time,
          "_live_get": store.get, "_live_set": store.set,
          "_has_admin_access": lambda: il_signin.has_admin_access(session)}
    for name in COPIES:
        path = HERE / name
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), ns)
        if name == "kb_new_copy.py":
            ns["SECURITY_KB"].update(ns["NEW_KB"])   # the live site merges them at start-up
    bp.namespace = ns
    return bp, ns


def create_app(admin_key=None, store=None):
    from flask import Flask
    import il_signin
    app = Flask("innerlight_simulation_room")
    app.secret_key = il_signin.founder_session_secret(admin_key)
    bp, _ = build(store)
    app.register_blueprint(bp)
    return app
