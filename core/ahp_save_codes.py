"""
Save-code storage for InnerLight's "come back later" stories.

Claude's design, approved by the founder on December 13, 2026. It takes full
effect once AHP_DATA_SECRET and AHP_PEPPER are set (see SAFETY SWITCH).

WHAT THIS CHANGES (plain words)
  Before: the return code a person is given (for example MOON-4821-TIDE) was
  written into the story file as plain text, right next to the locked story.
  After: the file holds only a scrambled stand-in for each code (a keyed hash),
  so someone who copies the file cannot read any code from it.

HOW (current published practice)
  * Lookup ("blind index"): HMAC-SHA256 of the code, keyed with an index key
    that lives only in the server settings, never in the file. This is the
    approach described by OWASP for peppers and by Paragon Initiative for
    searchable encrypted data: the index key is separate from the encryption
    key and is never stored with the data.
  * Story lock: Axiom Harmony Protocol (AES-256-GCM, scrypt), keyed from the
    person's code plus AHP's own secret (AHP_DATA_SECRET), with the server
    pepper (AHP_PEPPER) turned on, and bound to the "memory" context.
  * Index key and lock key are both derived from AHP_DATA_SECRET with HKDF
    under different labels, so the two jobs never share a key.

THE ONE-TIME MOVE
  Stories saved before this change are moved over once: each is opened with
  the old key, re-locked with the new key, checked to open again with the new
  key, and only then filed under its scrambled stand-in. The plain-text code is
  removed only after that check passes. A story that cannot be opened is left
  exactly as it was, so nothing is ever lost by the move.

SAFETY SWITCH
  The new way turns on only when BOTH AHP_DATA_SECRET and AHP_PEPPER are set.
  If either is missing, InnerLight keeps working exactly as it does today.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import tempfile
from typing import Any, Callable

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from ahp_encryption import AxiomHarmonyProtocol

INDEX_PREFIX = "v2:"
CONTEXT = "memory"
_HKDF_SALT = b"innerlight-save-codes-v1"

# The same twelve words InnerLight uses today, so codes look the same.
CODE_WORDS = ["MOON", "CALM", "LEAF", "WAVE", "STAR", "DAWN",
              "FERN", "TIDE", "SAGE", "GLOW", "PINE", "REST"]


# ---- settings -------------------------------------------------------------
def data_secret() -> str | None:
    return os.environ.get("AHP_DATA_SECRET") or None


def new_way_ready() -> bool:
    """True only when AHP has its own secret AND the pepper is on."""
    return bool(data_secret()) and bool(os.environ.get(AxiomHarmonyProtocol.PEPPER_ENV))


# ---- codes ----------------------------------------------------------------
def new_code() -> str:
    """Same look as today (WORD-1234-WORD), but drawn with the operating
    system's secure random source instead of Python's predictable one."""
    w1 = secrets.choice(CODE_WORDS)
    n = 1000 + secrets.randbelow(9000)
    w2 = secrets.choice(CODE_WORDS)
    return f"{w1}-{n}-{w2}"


def code_key(code: str) -> str:
    """Forgiving form of a code: capitals, letters and digits only."""
    return "".join(ch for ch in str(code).upper() if ch.isalnum())


# ---- keys -----------------------------------------------------------------
def _subkey(secret: str, label: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32,
                salt=_HKDF_SALT, info=label).derive(secret.encode("utf-8"))


def index_of(ck: str, secret: str) -> str:
    """The scrambled stand-in that is stored in place of the code."""
    key = _subkey(secret, b"save-code-index")
    return INDEX_PREFIX + hmac.new(key, ck.encode("utf-8"), hashlib.sha256).hexdigest()


def _lock_input(ck: str, secret: str) -> str:
    return "innerlight-story-v2::" + ck + "::" + _subkey(secret, b"save-code-story").hex()


def legacy_lock_input(ck: str, legacy_secret: str) -> str:
    """Exactly what InnerLight uses today (encryption_key("memory::" + code))."""
    return f"axiom-harmony-unified::memory::{ck}::{legacy_secret}"


# ---- lock / open ------------------------------------------------------------
def lock_story(ck: str, story: dict, secret: str) -> dict:
    return AxiomHarmonyProtocol(_lock_input(ck, secret)).encrypt(story, context=CONTEXT)


def open_story(ck: str, enc: dict, secret: str) -> Any:
    out = AxiomHarmonyProtocol(_lock_input(ck, secret)).decrypt(enc, context=CONTEXT)
    return out.get("original_data") if out.get("status") == "Success" else None


def open_legacy(ck: str, enc: dict, legacy_secret: str) -> Any:
    out = AxiomHarmonyProtocol(legacy_lock_input(ck, legacy_secret)).decrypt(enc, context=CONTEXT)
    return out.get("original_data") if out.get("status") == "Success" else None


def is_legacy_key(k: str) -> bool:
    return not str(k).startswith(INDEX_PREFIX)


# ---- moving one old story ---------------------------------------------------
def move_one(ck: str, rec: dict, legacy_secret: str, secret: str) -> tuple[str, dict] | None:
    """Open an old story, re-lock it the new way, and prove it opens again.
    Returns (new stand-in, new record) or None if anything fails, in which case
    the caller leaves the old record exactly as it was."""
    story = open_legacy(ck, rec.get("enc") or {}, legacy_secret)
    if story is None:
        return None
    enc = lock_story(ck, story, secret)
    if open_story(ck, enc, secret) != story:  # check before trusting the move
        return None
    new_rec = dict(rec)
    new_rec["enc"] = enc
    return index_of(ck, secret), new_rec


def move_all(store: dict, legacy_secret: str, secret: str,
             on_progress: Callable[[int, int], None] | None = None) -> dict:
    """Move every old story in a store dict (in place). Returns counts."""
    old_keys = [k for k in list(store) if is_legacy_key(k)]
    moved = failed = 0
    for i, k in enumerate(old_keys, 1):
        result = move_one(k, store[k], legacy_secret, secret)
        if result is None:
            failed += 1
        else:
            new_k, new_rec = result
            store[new_k] = new_rec
            store.pop(k, None)
            moved += 1
        if on_progress:
            on_progress(i, len(old_keys))
    return {"moved": moved, "left_as_is": failed, "total_old": len(old_keys)}


# ---- safe file writing -------------------------------------------------------
def save_file_atomically(path: str, data: dict) -> None:
    """Write to a temporary file in the same folder, then swap it in, so a
    crash mid-write can never leave a half-written story file."""
    folder = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp = tempfile.mkstemp(prefix=".innerlight_memory.", dir=folder)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
