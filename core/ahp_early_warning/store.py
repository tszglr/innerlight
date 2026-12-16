"""
Where the indicator keeps what it last saw, sealed against tampering.

The saved state carries a seal (an HMAC-SHA256 tag) made with a key derived
from the site's own secret. If anyone changes the saved file to make things
look calm, the seal no longer matches, the file is refused, and the level is
set to Watchful until a fresh check runs. Tampering is itself a warning sign.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading

_LOCK = threading.Lock()


def _key() -> bytes:
    base = (os.environ.get("EW_SECRET") or os.environ.get("AHP_DATA_SECRET")
            or os.environ.get("ADMIN_KEY") or "local-development-only")
    return hmac.new(base.encode("utf-8"), b"AHP-early-warning-seal-v1", hashlib.sha256).digest()


def _seal(body: bytes) -> str:
    return hmac.new(_key(), body, hashlib.sha256).hexdigest()


def path(data_dir: str) -> str:
    return os.path.join(data_dir, "ahp_early_warning.json")


def load(data_dir: str) -> tuple[dict, str]:
    """Return (state, status). status: ok, empty, tampered, unreadable."""
    p = path(data_dir)
    if not os.path.exists(p):
        return {}, "empty"
    try:
        with open(p, "rb") as f:
            wrapper = json.loads(f.read().decode("utf-8"))
        body = wrapper["body"].encode("utf-8")
        if not hmac.compare_digest(_seal(body), str(wrapper.get("seal", ""))):
            return {}, "tampered"
        return json.loads(body), "ok"
    except Exception:
        return {}, "unreadable"


def save(data_dir: str, state: dict) -> None:
    os.makedirs(data_dir, exist_ok=True)
    body = json.dumps(state, sort_keys=True, ensure_ascii=False)
    wrapper = {"body": body, "seal": _seal(body.encode("utf-8"))}
    p = path(data_dir)
    tmp = p + ".tmp"
    with _LOCK:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(wrapper, f)
        os.replace(tmp, p)
