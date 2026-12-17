"""Issuing charters: AHP writes and signs one partner's language.

A charter is the generated integration language for one partner. It holds:
  * who AHP is (its public keys and their fingerprint),
  * who the partner is (its public signing keys),
  * the suites, strongest first, with the date the doorway suite stops
    taking new sessions,
  * the greeting words for this partner (made from the charter itself),
  * how the session words are made (they come from the session secret, so
    nobody outside the session can know them),
  * the shapes of every message, as JSON Schema 2020-12,
  * the exact protocol code it was made for (a hash of protocol_core.py).

The charter's id is the hash of its body, and AHP signs that id with both of
its signing keys. Change one character and it no longer checks out.
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

from . import protocol_core as pc

CORE_FILE = Path(pc.__file__)


def core_hash() -> str:
    return pc.b64e(hashlib.sha3_256(CORE_FILE.read_bytes()).digest())


def message_shapes(greet: pc.Dialect) -> dict:
    """JSON Schema 2020-12 for the greeting messages, in this partner's words."""
    n = greet.names
    s = greet.step_words
    b64 = {"type": "string", "pattern": "^[A-Za-z0-9_-]*$"}
    sig = {"type": "object", "additionalProperties": b64}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$comment": "Field names are this partner's greeting words. Unknown extra fields must be ignored.",
        "$defs": {
            "hello": {"type": "object",
                      "required": [n[k] for k in ("step", "charter", "suites", "eph", "who", "nonce", "time")],
                      "properties": {n["step"]: {"const": s["hello"]}, n["charter"]: b64,
                                     n["suites"]: {"type": "array", "items": {"type": "string"}},
                                     n["eph"]: b64, n["kem"]: b64, n["who"]: {"type": "string"},
                                     n["nonce"]: b64, n["time"]: {"type": "integer"}}},
            "reply": {"type": "object",
                      "required": [n[k] for k in ("step", "suite", "eph", "nonce", "sig", "confirm")],
                      "properties": {n["step"]: {"const": s["reply"]}, n["suite"]: {"type": "string"},
                                     n["eph"]: b64, n["nonce"]: b64, n["sig"]: sig, n["confirm"]: b64}},
            "finish": {"type": "object", "required": [n[k] for k in ("step", "sig", "confirm")],
                       "properties": {n["step"]: {"const": s["finish"]}, n["sig"]: sig, n["confirm"]: b64,
                                      n["charter"]: b64}},
            "refuse": {"type": "object", "required": [n["step"]],
                       "properties": {n["step"]: {"const": s["refuse"]}, n["confirm"]: {"type": "string"}}},
            "session_frame": {"type": "object",
                              "$comment": "Session field names change every epoch and differ by direction; "
                                          "they are made from the session secret (see derivations).",
                              "minProperties": 5, "additionalProperties": {"type": ["string", "integer"]}},
        },
    }


def issue_charter(root: pc.KeySet, partner_name: str, partner_keys: dict, *,
                  doorway_until: str | None = None, epoch_messages: int = 64,
                  valid_days: int = 365, issued: float | None = None,
                  allow_doorway: bool = True) -> dict:
    """Write and sign a charter for one partner.

    partner_keys: the partner's PUBLIC signing keys (ed25519, and mldsa87 when
    the partner's system can do post-quantum), as SPKI base64 text.
    doorway_until: last day (YYYY-MM-DD) the classical doorway suite takes new
    sessions. None means no end date yet (the founder's choice)."""
    if "ed25519" not in partner_keys:
        raise pc.LanguageError("a partner needs at least an ed25519 key")
    partner_keys = {k: v for k, v in partner_keys.items() if k in ("ed25519", "mldsa87")}
    for k, v in partner_keys.items():
        pc.load_public(k, v)
    issuer_keys = root.public()
    for needed in ("x25519", "mlkem1024", "ed25519", "mldsa87"):
        if needed not in issuer_keys:
            raise pc.LanguageError("AHP's own keys must include " + needed)
    now = issued or time.time()
    pfp = pc.fingerprint(partner_keys)
    suites = []
    if "mldsa87" in partner_keys:
        suites.append(dict(name="AHP-H1", accept_new_until=None, **pc.SUITES["AHP-H1"]))
    if allow_doorway:
        suites.append(dict(name="AHP-D1", accept_new_until=doorway_until, **pc.SUITES["AHP-D1"]))
    if not suites:
        raise pc.LanguageError("no suite left for this partner")

    body = {
        "format": pc.FORMAT,
        "issued": time.strftime("%Y-%m-%d", time.gmtime(now)),
        "expires": time.strftime("%Y-%m-%d", time.gmtime(now + valid_days * 86400)),
        "issuer": {"name": "Axiom Harmony Protocol", "keys": issuer_keys,
                   "fingerprint": pc.fingerprint(issuer_keys),
                   "spoken": pc.speakable(pc.b64d(pc.fingerprint(issuer_keys)))},
        "partner": {"name": partner_name, "id": "p-" + pc.speakable(pc.b64d(pfp), 2), "keys": partner_keys,
                    "fingerprint": pfp},
        "suites": suites,
        "selection_rule": "AHP uses the first suite in this list that the partner offered and that is still open. "
                          "The partner refuses any other choice.",
        "limits": {"epoch_messages": epoch_messages, "replay_window": pc.Session.REPLAY_WINDOW,
                   "clock_skew_seconds": pc.Responder.MAX_CLOCK_SKEW, "pad_buckets": list(pc.PAD_BUCKETS)},
        "core": {"version": pc.CORE_VERSION, "sha3_256": core_hash()},
        "derivations": {
            "charter_id": "base64url(SHA3-256('AHP-IL/1 charter|' + canonical_json(body)))",
            "greeting_words": "Dialect(SHA-384('AHP-IL/1 greeting', charter_id), epoch 0)",
            "session_keys": "HKDF-SHA384(ikm = ML-KEM secret (H1 only) + X25519 eph-eph + X25519 eph-static, "
                            "salt = transcript hash, info = 'AHP-IL/1 session|' + charter_id + '|' + suite)",
            "session_words": "Dialect(dialect seed for that direction, epoch = sequence // epoch_messages)",
            "message_keys": "HKDF-Expand(epoch key, 'AHP-IL/1 message|' + seq) -> AES key, commitment, nonce",
            "ratchet": "next epoch key = HKDF-Expand(epoch key, 'AHP-IL/1 ratchet'); old keys are wiped",
        },
        "upgrade_path": "When this partner adds a post-quantum signing key, AHP issues a new charter that lists "
                        "AHP-H1 first. The doorway suite AHP-D1 stops taking new sessions after its "
                        "accept_new_until date.",
        "payload_kinds": list(pc.KINDS),
    }
    # The greeting words depend on the id, and the id depends on the body, so
    # the words are published outside the signed body (anyone can recompute
    # them from the id) and checked by the adapters.
    cid = pc.charter_id(body)
    greet = pc.greeting_dialect(cid, grease=False)
    kinds = ("ed25519", "mldsa87")
    sigs = pc.sign_parts(root, kinds, pc.LABEL + b" charter-sign|" + cid.encode())
    return {
        "id": cid,
        "name": pc.speakable(pc.b64d(cid)),
        "body": body,
        "signatures": sigs,
        "greeting_words": greet.vocabulary(),
        "message_shapes": message_shapes(greet),
    }


def check_published_words(charter: dict) -> None:
    """The unsigned helper parts must match what the id produces."""
    greet = pc.greeting_dialect(charter["id"], grease=False)
    if charter.get("greeting_words") != greet.vocabulary():
        raise pc.LanguageError("published greeting words do not match the charter id")
    if charter.get("name") != pc.speakable(pc.b64d(charter["id"])):
        raise pc.LanguageError("charter name does not match its id")
