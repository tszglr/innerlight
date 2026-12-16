"""Where AHP's keys come from.

This is the same recipe the live InnerLight site uses today
(core/axiom_harmony_unified_app.py: encryption_key and the founder-session
secret). It is copied here exactly, so a record locked by the live site opens
here and a record locked here opens on the live site. Do not change a single
character of either recipe without the founder's approval: every saved record
depends on it.
"""
from __future__ import annotations

import hashlib
import os


def founder_session_secret(admin_key: str | None = None) -> str:
    """The site's session secret, built from ADMIN_KEY (as the live site does)."""
    if admin_key is None:
        admin_key = os.environ.get("ADMIN_KEY", "unset")
    return hashlib.sha256(("innerlight-founder-session::" + admin_key).encode()).hexdigest()


def data_secret(admin_key: str | None = None) -> str:
    """AHP_DATA_SECRET when set, otherwise the founder-session secret."""
    return os.environ.get("AHP_DATA_SECRET", founder_session_secret(admin_key))


def encryption_key(scope: str, secret: str | None = None) -> str:
    """The key text for one purpose ("scope"), exactly as the live site builds it."""
    if secret is None:
        secret = data_secret()
    return f"axiom-harmony-unified::{scope}::{secret}"
