"""The AHP doorway: one shared way for every InnerLight program to seal and
open what it keeps.

The founder's rule (Dec 23 2026, his words): "The standalone products need to
depend on the encryption of AHP, it should be able to use whatever it wants but
we are the gold standard".

So, in this doorway:
  * AHP is always the built-in lock. seal() uses AHP unless a program asks for
    another lock by name.
  * A program may add another lock (register) and use it where it needs to.
  * Every sealed record says which lock sealed it, so any record can be found
    and opened later, and nothing is ever sealed by an unnamed lock.
  * A record sealed by AHP is exactly the live site's AHP record, unchanged,
    so records the live site already keeps open here and the reverse.

The AHP lock recipe itself (lock.py and keys.py) is not touched by this file.
"""
from __future__ import annotations

import threading
from typing import Any, Callable

from . import keys
from .lock import AxiomHarmonyProtocol

AHP = "ahp"
_LOCK = threading.Lock()


class Refused(Exception):
    """The record did not open, or the doorway would not seal it."""


class _AhpLock:
    name = AHP

    def seal(self, scope: str, data: Any, secret: str | None = None) -> dict:
        return AxiomHarmonyProtocol(keys.encryption_key(scope, secret)).encrypt(data)

    def open(self, scope: str, record: dict | str, secret: str | None = None) -> Any:
        res = AxiomHarmonyProtocol(keys.encryption_key(scope, secret)).decrypt(record)
        if res.get("status") != "Success":
            raise Refused(res.get("message") or "did not open")
        return res.get("original_data")


class OtherLock:
    """Another lock a program chooses to use. Give it a name and two steps:
    seal(scope, data) -> something JSON can hold, and open(scope, sealed) -> data.
    Use a well-reviewed library for it, never home-made code."""

    def __init__(self, name: str, seal: Callable[[str, Any], Any], open: Callable[[str, Any], Any]):
        if not name or name == AHP or not str(name).replace("-", "").replace("_", "").isalnum():
            raise ValueError("another lock needs its own plain name, and 'ahp' is AHP's alone")
        self.name, self._seal, self._open = str(name), seal, open

    def seal(self, scope, data, secret=None):
        return self._seal(scope, data)

    def open(self, scope, record, secret=None):
        return self._open(scope, record)


_LOCKS: dict = {AHP: _AhpLock()}


def register(lock: OtherLock) -> None:
    """Let programs use another lock by its name. AHP itself can never be replaced."""
    if not isinstance(lock, OtherLock):
        raise TypeError("register an OtherLock")
    with _LOCK:
        _LOCKS[lock.name] = lock


def locks() -> list:
    """Every lock this doorway knows, AHP first."""
    return [AHP] + sorted(n for n in _LOCKS if n != AHP)


def seal(scope: str, data: Any, using: str | None = None, secret: str | None = None) -> dict:
    """Seal data for one purpose. AHP unless `using` names another known lock."""
    name = using or AHP
    lock = _LOCKS.get(name)
    if lock is None:
        raise Refused("no lock named %r" % name)
    if name == AHP:
        return lock.seal(scope, data, secret)          # the live site's own AHP record, unchanged
    return {"sealed_by": name, "scope": str(scope), "sealed": lock.seal(scope, data)}


def sealed_by(record: Any) -> str:
    """Which lock sealed a record (an AHP record names no other lock)."""
    if isinstance(record, dict) and "sealed_by" in record:
        return str(record["sealed_by"])
    return AHP


def open(scope: str, record: Any, secret: str | None = None) -> Any:  # noqa: A001
    """Open a record with the lock that sealed it. Refuses a lock it does not know,
    a record sealed for another purpose, and any record that was changed."""
    name = sealed_by(record)
    lock = _LOCKS.get(name)
    if lock is None:
        raise Refused("sealed by a lock this program does not have: %r" % name)
    if name == AHP:
        return lock.open(scope, record, secret)
    if record.get("scope") != str(scope):
        raise Refused("sealed for another purpose")
    try:
        return lock.open(scope, record["sealed"])
    except Refused:
        raise
    except Exception as exc:  # noqa: BLE001
        raise Refused(str(exc)[:200]) from None
