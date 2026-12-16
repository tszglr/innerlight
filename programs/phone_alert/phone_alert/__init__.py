"""InnerLight phone alert, as its own program.

Rings the founder (a real call and a Pushover message) when a visitor asks
for a person, and shows "ready" ONLY after a test he confirmed himself.
alert_core.py is InnerLight's founder_alert.py copied byte for byte, so the
rules cannot drift. This file is its front door: it no longer borrows
anything from the main program.

  register(app, data_dir=None, fast=False) -> FrontDoor
      plugs the alert's web addresses into any Flask site (the live site's
      front hall, or this program's own small site) and returns the three
      commands other parts may use: start_alert, find_by_rid, readiness.
  create_app() -> a Flask site that runs the phone alert by itself.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

PROGRAM = "InnerLight phone alert"
VERSION = "standalone-1 (alert rules copied byte for byte from InnerLight main)"

_here = Path(__file__).resolve().parent.parent.parent
for _sib in ("storage", "signin"):
    _p = str(_here / _sib)
    if _p not in sys.path and (_here / _sib).is_dir():
        sys.path.append(_p)

from .alert_core import register_founder_alert  # noqa: E402


@dataclass
class FrontDoor:
    start_alert: Callable
    find_by_rid: Callable
    readiness: Callable
    data_dir: str


def register(app, data_dir: str | None = None, fast: bool = False) -> FrontDoor:
    if data_dir is None:
        import il_storage
        data_dir = il_storage.data_home()
    G = {"_DATA_DIR": data_dir, "_FOUNDER_ALERT_FAST": fast}
    register_founder_alert(app, G)
    return FrontDoor(G["_founder_alert_start"], G["_founder_alert_find_rid"], G["_founder_alert_readiness"], data_dir)


def create_app(data_dir: str | None = None, admin_key: str | None = None):
    from flask import Flask
    import il_signin
    app = Flask("innerlight_phone_alert")
    app.secret_key = il_signin.founder_session_secret(admin_key)
    app.extensions["phone_alert"] = register(app, data_dir)
    return app
