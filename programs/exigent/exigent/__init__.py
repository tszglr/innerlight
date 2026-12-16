"""Exigent engine (user-consented emergency dispatch), as its own program.

DORMANT: it stays switched off until a real partner is built and tested.
engine.py is InnerLight's exigent_engine.py copied byte for byte. This file
is its front door and its web addresses, with the same answers as the live
site. Only the founder can arm or disarm it.
"""
from __future__ import annotations

import sys
from pathlib import Path

PROGRAM = "Exigent engine (switched off)"
VERSION = "standalone-1 (engine copied byte for byte from InnerLight main)"

_here = Path(__file__).resolve().parent.parent.parent
if (_here / "signin").is_dir() and str(_here / "signin") not in sys.path:
    sys.path.append(str(_here / "signin"))

from . import engine  # noqa: E402,F401
from .engine import is_available, get_status, set_active, log_dispatch_attempt  # noqa: E402,F401


def blueprint():
    from flask import Blueprint, jsonify, request, session
    import il_signin
    bp = Blueprint("exigent", __name__)

    @bp.route("/api/exigent/status")
    def api_exigent_status():
        return jsonify({"available": engine.is_available()})

    @bp.route("/api/exigent/dispatch", methods=["POST"])
    def api_exigent_dispatch():
        if not engine.is_available():
            return jsonify({"error": "not_available"}), 503
        engine.log_dispatch_attempt("tier2_request")
        return jsonify({"error": "provider_integration_pending",
                        "message": "Dispatch capability is armed but the provider "
                                   "integration is not yet completed."}), 501

    @bp.route("/api/admin/exigent", methods=["GET", "POST"])
    def api_admin_exigent():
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
    app = Flask("innerlight_exigent")
    app.secret_key = il_signin.founder_session_secret(admin_key)
    app.register_blueprint(blueprint())
    return app
