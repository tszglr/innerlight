"""InnerLight demonstration mode, as its own program.

SAFETY IS PARAMOUNT (Principle 16). A real person in crisis must never see
sample providers as real. Demonstration mode turns on in only two ways:
the founder turns it on for his own visit, or a visitor opens the founder's
demonstration link. Either way it lives only in that one visitor's signed
cookie. Everyone else sees the honest, real-only InnerLight.

The token, the sides, the SAMPLE banner and the page changes below are copied
word for word from InnerLight's live main program, so they cannot drift.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import sys
from pathlib import Path

PROGRAM = "InnerLight demonstration mode"
VERSION = "standalone-1 (token, sides, banner and page changes copied word for word from InnerLight main)"

_here = Path(__file__).resolve().parent.parent.parent
for _p in ("signin", "storage"):
    if (_here / _p).is_dir() and str(_here / _p) not in sys.path:
        sys.path.append(str(_here / _p))

from flask import session  # noqa: E402  (the live code reads the visitor's cookie this way)

# ---- copied word for word from InnerLight main ----
def _demo_token():
    """A stable, shareable token derived from ADMIN_KEY via HMAC-SHA256. It is
    NOT the admin key and cannot be reversed into it. Visiting /demo/<token>
    turns on demo mode for THAT visitor's session only."""
    key = os.environ.get("ADMIN_KEY", "").encode("utf-8")
    return hmac.new(key, b"innerlight-demo-link::v1", hashlib.sha256).hexdigest()[:40]

def _demo_sides():
    """Return the set of sides ('clinical'/'legal') live for demo in THIS
    session, or an empty set. Empty for every real visitor, always."""
    raw = session.get("demo_mode")
    if not raw:
        return set()
    if raw is True:
        return {"clinical", "legal"}
    try:
        return {s for s in raw if s in ("clinical", "legal")}
    except Exception:
        return set()

# The persistent, unmissable SAMPLE banner. Trilingual (en / es / zh) in one
# fixed bar so it is unmistakable regardless of the visitor's language. Amber
# warning styling, fixed to the top, always visible, cannot be scrolled away.
_DEMO_BANNER_HTML = (
    '<div id="il-demo-banner" role="alert" style="position:fixed;top:0;left:0;right:0;'
    'z-index:2147483647;background:#7a3c00;background:linear-gradient(90deg,#8a4300,#c56a2c);'
    'color:#fff;border-bottom:3px solid #ffd28a;box-shadow:0 3px 14px rgba(0,0,0,.35);'
    'padding:9px 14px 10px;text-align:center;font-family:Arial,Helvetica,sans-serif;'
    'font-size:13px;line-height:1.35;letter-spacing:.01em;">'
    '<span style="font-size:15px;">&#9888;</span> '
    '<b style="text-transform:uppercase;letter-spacing:.06em;">Sample &mdash; Demonstration mode</b> '
    '&mdash; these are not real providers. '
    '<span style="opacity:.92;">Muestra &mdash; modo de demostraci&oacute;n: estos no son proveedores reales. '
    '&#26679;&#26412; &mdash; &#28436;&#31034;&#27169;&#24335;&#65306;&#36825;&#20123;&#19981;&#26159;&#30495;&#23454;&#30340;&#25552;&#20379;&#32773;&#12290;</span> '
    '&mdash; <a href="/demo/exit" style="color:#ffd28a;font-weight:700;text-decoration:underline;">Exit demonstration</a>'
    '</div>'
    '<div style="height:52px;"></div>'
)

def _inject_demo(html):
    """Insert the SAMPLE banner right after <body>, and a small override script
    right before </body> so the send flow shows a demo confirmation and creates
    NOTHING real — in every language, since the override replaces the global
    send handlers by name after the page has defined them."""
    override = '''<script>window.IL_DEMO={on:true};(function(){function demoSend(){var chosen='';try{chosen=(typeof pickedPro!=='undefined'&&pickedPro)?pickedPro:'';}catch(e){}var who=chosen?('a '+String(chosen).toLowerCase()):'a real person';var el=document.getElementById('status');if(el){el.textContent='SAMPLE - DEMONSTRATION MODE. In a live network, '+who+' would be reaching you now. Nothing real was sent: no room was opened, no one was paged. This is a demonstration of the full flow only.';}}window.sendToCare=demoSend;window.sendToLegal=demoSend;})();</script>'''
    out = html
    idx = out.find("<body")
    if idx >= 0:
        gt = out.find(">", idx)
        if gt >= 0:
            out = out[:gt + 1] + _DEMO_BANNER_HTML + out[gt + 1:]
    else:
        out = _DEMO_BANNER_HTML + out
    cidx = out.rfind("</body>")
    if cidx >= 0:
        out = out[:cidx] + override + out[cidx:]
    else:
        out = out + override
    return out

# ---- end of the copied part ----

demo_token = _demo_token
sides = _demo_sides
BANNER_HTML = _DEMO_BANNER_HTML
inject = _inject_demo


def oncall_db_file() -> str:
    """Where the live site keeps its operations file (same rule as the live site)."""
    import il_storage
    return os.environ.get("ONCALL_DB_FILE", il_storage.data_home() + "/innerlight_oncall.db")


def sample_roles_from_file(path: str | None = None) -> dict:
    """{side: [role, ...]} for the fictitious, VETTED sample providers. Reads only;
    never writes. Same question the live site asks of the same file."""
    out = {"clinical": [], "legal": []}
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % (path or oncall_db_file()), uri=True)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT DISTINCT side, role FROM vetted_providers "
                "WHERE is_sample=1 AND status='vetted'").fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return out
    for r in rows:
        if r["side"] in out and r["role"] not in out[r["side"]]:
            out[r["side"]].append(r["role"])
    return out


def sample_availability(sample_roles=sample_roles_from_file):
    """The demo answer to /api/providers/available, or None for every real visitor."""
    dsides = sides()
    if not dsides:
        return None
    demo_out = {"clinical": [], "legal": []}
    try:
        roles = sample_roles()
        for side in ("clinical", "legal"):
            if side in dsides:
                demo_out[side] = roles.get(side, [])
    except Exception as e:
        print("[InnerLight] demo availability issue:", e)
    demo_out["demo"] = True
    demo_out["sample"] = True
    return demo_out


INVALID_LINK_PAGE = ("<!doctype html><html lang=en><head><meta charset=utf-8>"
                     "<meta name=viewport content='width=device-width,initial-scale=1'>"
                     "<title>InnerLight</title></head>"
                     "<body style='font-family:Arial;background:#f1f6f3;color:#14231f;"
                     "padding:12vh 8vw;text-align:center;'>"
                     "<h2 style='font-family:Georgia,serif;font-weight:400;'>"
                     "This demonstration link is not valid.</h2>"
                     "<p style='color:#1f5f57;'>If you came here for support, InnerLight "
                     "is right here.</p>"
                     "<p><a href='/' style='color:#33567c;'>Go to InnerLight</a></p>"
                     "</body></html>")


def blueprint(sample_roles=sample_roles_from_file, with_availability=False):
    from flask import Blueprint, jsonify, redirect, request
    import il_signin
    bp = Blueprint("demo_mode", __name__)

    @bp.route("/api/admin/demo", methods=["GET"])
    def admin_demo_state():
        if not il_signin.has_admin_access(session):
            return jsonify({"error": "auth"}), 403
        s = sorted(sides())
        return jsonify({"status": "ok", "on": bool(s), "sides": s,
                        "token": demo_token(), "link": "/demo/" + demo_token()})

    @bp.route("/api/admin/demo", methods=["POST"])
    def admin_demo_set():
        if not il_signin.has_admin_access(session):
            return jsonify({"error": "auth"}), 403
        data = request.get_json(silent=True) or {}
        if not data.get("on"):
            session.pop("demo_mode", None)
            return jsonify({"status": "ok", "on": False, "sides": []})
        side = str(data.get("side", "both"))
        if side == "clinical":
            chosen = ["clinical"]
        elif side == "legal":
            chosen = ["legal"]
        else:
            chosen = ["clinical", "legal"]
        session["demo_mode"] = chosen
        return jsonify({"status": "ok", "on": True, "sides": chosen})

    @bp.route("/demo/<token>")
    def demo_link(token):
        good = demo_token()
        if not good or not secrets.compare_digest(str(token or ""), good):
            return INVALID_LINK_PAGE, 404
        session["demo_mode"] = ["clinical", "legal"]
        return redirect("/")

    @bp.route("/demo/exit")
    def demo_exit():
        session.pop("demo_mode", None)
        return redirect("/")

    if with_availability:
        @bp.route("/api/providers/available")
        def providers_available():
            ans = sample_availability(sample_roles)
            return jsonify(ans if ans is not None else {"clinical": [], "legal": []})

    return bp


def create_app(admin_key=None, sample_roles=sample_roles_from_file):
    from flask import Flask
    import il_signin
    app = Flask("innerlight_demo_mode")
    app.secret_key = il_signin.founder_session_secret(admin_key)
    app.register_blueprint(blueprint(sample_roles, with_availability=True))
    return app
