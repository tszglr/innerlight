"""Dispatch money engine (Principle 7), as its own program.

DORMANT: it has no hooks into care and stays switched off until the founder
arms it. engine.py is InnerLight's dispatch_engine.py copied byte for byte.
This file is its front door and its founder-only web address, with the same
answers as the live site.
"""
from __future__ import annotations

import sys
from pathlib import Path

PROGRAM = "Dispatch money engine (switched off)"
VERSION = "standalone-1 (engine copied byte for byte from InnerLight main)"

_here = Path(__file__).resolve().parent.parent.parent
if (_here / "signin").is_dir() and str(_here / "signin") not in sys.path:
    sys.path.append(str(_here / "signin"))

from . import engine  # noqa: E402,F401
from .engine import get_status, set_active  # noqa: E402,F401


def blueprint():
    from flask import Blueprint, jsonify, request, session
    import il_signin
    bp = Blueprint("dispatch", __name__)

    @bp.route("/api/admin/dispatch", methods=["GET", "POST"])
    def api_admin_dispatch():
        if not il_signin.is_founder(session):
            return jsonify({"error": "unauthorized"}), 401
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            return jsonify(engine.set_active(bool(data.get("active")), actor="founder"))
        return jsonify(engine.get_status())

    return bp


def create_app(admin_key=None):
    from flask import Flask
    import il_signin
    app = Flask("innerlight_dispatch")
    app.secret_key = il_signin.founder_session_secret(admin_key)
    app.register_blueprint(blueprint())
    return app
