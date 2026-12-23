"""Axiom Harmony Protocol (AHP), as its own program.

Front door (everything another program needs):
    lock(scope, data)        -> a sealed record (a dict you can save as JSON)
    unlock(scope, record)    -> the original data
    AxiomHarmonyProtocol     -> the lock itself (AES-256-GCM + scrypt, optional pepper)
    keys                     -> where keys come from (same recipe as the live site)
    save_codes               -> the return-code protection for saved stories
    omega                    -> the founder's Omega lock (birth-timestamp key) and sharing
    doorway                  -> the one shared way every InnerLight program seals and
                                opens what it keeps: AHP built in, other locks by name

AHP needs only Python and the "cryptography" package. It imports nothing else
from InnerLight, and nothing from a web framework, so it runs on its own.
"""
from __future__ import annotations

from typing import Any

from . import doorway, keys, save_codes
from .lock import AxiomHarmonyProtocol

__all__ = ["lock", "unlock", "open_or_refuse", "Refused", "AxiomHarmonyProtocol", "doorway", "keys", "save_codes", "PROGRAM", "VERSION"]

PROGRAM = "Axiom Harmony Protocol"
VERSION = "standalone-1 (lock recipe unchanged from InnerLight main 93ea714)"


def lock(scope: str, data: Any, secret: str | None = None) -> dict:
    """Seal data for one purpose. Same result format as the live site's encrypt_payload."""
    return AxiomHarmonyProtocol(keys.encryption_key(scope, secret)).encrypt(data)


def unlock(scope: str, record: dict | str, secret: str | None = None) -> Any:
    """Open a sealed record. Same as the live site's decrypt_payload."""
    return AxiomHarmonyProtocol(keys.encryption_key(scope, secret)).decrypt(record).get("original_data")


from .doorway import Refused  # noqa: E402  (one Refused for AHP and its doorway)


def open_or_refuse(scope: str, record: dict | str, secret: str | None = None) -> Any:
    """Like unlock, but says so plainly when a record does not open.

    unlock() keeps the live site's behaviour exactly: a record that does not
    open gives back None. Programs that run on their own should use this one,
    so a refusal is never mistaken for an empty record.
    """
    res = AxiomHarmonyProtocol(keys.encryption_key(scope, secret)).decrypt(record)
    if res.get("status") != "Success":
        raise Refused(res.get("message") or "did not open")
    return res.get("original_data")
