"""InnerLight legal guidance and CRASH / VEIL, as its own program.

Two parts, both copied word for word from InnerLight's live main program:
  engine.py  legal_guidance_engine.py: spots legal issues in what a person
             says and gives plain-language rights, questions for an attorney,
             free legal help and next steps. Never legal advice.
  veil.py    CRASH / VEIL legal activation and the advocacy letter draft.

This file is their front door and the /api/legal/draft web address, with the
same answers as the live site. Like the live site, a draft is kept only when
AHP_KEEP_DATA=1; otherwise it lives in a throwaway in-memory database.

AHP is the built-in lock (the founder's rule, Dec 23 2026): a kept draft is
sealed through the AHP doorway before it is saved, so the saved row holds no
readable words. open_kept_draft() opens it again. (The live site today saves
the draft as plain text; this is where the program differs, on purpose.)
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path

_ahp_home = Path(__file__).resolve().parents[2] / "ahp"
if _ahp_home.is_dir() and str(_ahp_home) not in sys.path:
    sys.path.append(str(_ahp_home))
from ahp import doorway  # noqa: E402  (AHP, used under the founder's license)

PROGRAM = "InnerLight legal guidance and CRASH / VEIL"
VERSION = "standalone-2 (engine and VEIL copied word for word from InnerLight main; kept drafts sealed by AHP)"

from . import engine, veil  # noqa: E402
from .engine import detect_legal_issues, generate_legal_guidance  # noqa: E402,F401
from .veil import draft_legal_response, fingerprint, VEIL  # noqa: E402,F401

_SCHEMA = ("CREATE TABLE IF NOT EXISTS legal_drafts (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, "
           "issue_fingerprint TEXT NOT NULL, title TEXT NOT NULL, draft_json TEXT NOT NULL)")


def keep_nothing(env=None) -> bool:
    return (env or os.environ).get("AHP_KEEP_DATA", "0") != "1"


def db_path(env=None) -> Path:
    """Same rule as the live site for where a kept draft would be saved."""
    env = env or os.environ
    default_dir = Path(env.get("AHP_UNIFIED_DATA_DIR",
                               r"C:\Users\maste\Documents\Codex\2026-05-31\the-problem-is-i-don-t\work\ahp_unified"))
    return Path(env.get("AHP_UNIFIED_DB", str(default_dir / "axiom_harmony_unified.db")))


def connect():
    if keep_nothing():
        conn = sqlite3.connect(":memory:")
    else:
        p = db_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(p)
    conn.row_factory = sqlite3.Row
    conn.execute(_SCHEMA)
    conn.commit()
    return conn


DRAFT_SCOPE = "legal-draft:"


def open_kept_draft(row) -> dict:
    """Open a kept draft (a row from legal_drafts) through the AHP doorway."""
    return doorway.open(DRAFT_SCOPE + row["issue_fingerprint"], json.loads(row["draft_json"]))


def make_draft(issue: str, jurisdiction: str = "", channel: str = "", activation_engine: VEIL | None = None) -> dict:
    """The answer the live /api/legal/draft gives for a non-empty issue."""
    draft = draft_legal_response(issue, str(jurisdiction), str(channel))
    activation = (activation_engine or VEIL()).legal_activation({
        "legal_issue": issue,
        "location": str(jurisdiction),
    }, issue)
    draft["activation"] = activation
    draft["research_start"] = activation.get("research_start")
    draft["jurisdiction_layers"] = activation.get("jurisdiction_layers", [])
    draft["outputs_to_prepare"] = activation.get("outputs_to_prepare", [])
    fp = fingerprint(issue)
    with connect() as conn:
        cursor = conn.execute(
            "INSERT INTO legal_drafts (created_at, issue_fingerprint, title, draft_json) VALUES (?, ?, ?, ?)",
            (veil.utc_now(), fp, draft["title"], json.dumps(doorway.seal(DRAFT_SCOPE + fp, draft))),
        )
    draft["status"] = "created"
    draft["draft_id"] = cursor.lastrowid
    draft["issue_fingerprint"] = fp
    return draft


def blueprint():
    from flask import Blueprint, jsonify, request
    bp = Blueprint("legal_guidance", __name__)
    activation_engine = VEIL()

    @bp.route("/api/legal/draft", methods=["POST"])
    def api_legal_draft():
        data = request.get_json(force=True) or {}
        issue = str(data.get("issue", "")).strip()
        if not issue:
            return jsonify({"status": "error", "message": "Issue is required."}), 400
        return jsonify(make_draft(issue, str(data.get("jurisdiction", "")), str(data.get("channel", "")), activation_engine))

    return bp


def create_app():
    from flask import Flask
    app = Flask("innerlight_legal_guidance")
    app.register_blueprint(blueprint())
    return app
