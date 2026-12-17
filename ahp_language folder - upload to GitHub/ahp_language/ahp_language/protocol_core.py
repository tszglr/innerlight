"""Axiom Harmony Protocol: Integration Language, protocol core (version 1).

This one file is the whole wire protocol. AHP's own endpoint imports it, and
the generator copies it, unchanged, into every partner's Python adapter, so
both sides always run the same code.

It needs only Python 3.10+ and the "cryptography" package (45 or newer for
the post-quantum parts).

What happens, in order:
  1. A signed charter (made by charter.py) describes one partner's language:
     its suites, limits and greeting words. Its id is the hash of its body.
  2. Greeting: the partner (initiator) and AHP (responder) run a hybrid
     handshake. Every message is written in the charter's greeting dialect.
  3. Session: both sides derive keys bound to the whole greeting transcript.
     Each direction then speaks its own secret dialect, which changes every
     epoch (a set number of messages), along with the keys.

Proven building blocks underneath (none invented here):
  X25519, ML-KEM-1024 (FIPS 203), Ed25519, ML-DSA-87 (FIPS 204),
  HKDF-SHA384, HMAC-SHA384, AES-256-GCM.
"""
from __future__ import annotations

import base64
import calendar
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass, field
from typing import Any

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF, HKDFExpand

try:  # post-quantum parts (cryptography 45+)
    from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
    PQ_AVAILABLE = True
except ImportError:  # pragma: no cover - older cryptography
    mldsa = mlkem = None
    PQ_AVAILABLE = False

LABEL = b"AHP-IL/1"
FORMAT = "AHP-IL charter 1"
CORE_VERSION = "1.0"


def _refuse_malformed(method):
    """Anything shaped wrong is refused as a LanguageError, never a crash."""
    def wrapper(*args, **kwargs):
        try:
            return method(*args, **kwargs)
        except LanguageError:
            raise
        except (TypeError, ValueError, KeyError, AttributeError, IndexError, UnicodeError,
                OverflowError, RecursionError) as exc:
            raise LanguageError("message is not shaped correctly") from exc
    wrapper.__name__, wrapper.__doc__ = method.__name__, method.__doc__
    return wrapper


class LanguageError(Exception):
    """Any refusal. The message is safe to log; it never holds key material."""


# ---------------------------------------------------------------- encodings
def b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def b64d(text: str) -> bytes:
    if not isinstance(text, str):
        raise LanguageError("expected text")
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except Exception as exc:
        raise LanguageError("bad encoding") from exc


def canon(obj: Any) -> bytes:
    """Canonical JSON: sorted keys, no spaces, UTF-8. Both sides hash this."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha384(*parts: bytes) -> bytes:
    h = hashlib.sha384()
    for p in parts:
        h.update(len(p).to_bytes(4, "big"))
        h.update(p)
    return h.digest()


def hkdf(ikm: bytes, salt: bytes | None, info: bytes, length: int) -> bytes:
    return HKDF(algorithm=hashes.SHA384(), length=length, salt=salt, info=info).derive(ikm)


def expand(prk: bytes, info: bytes, length: int) -> bytes:
    return HKDFExpand(algorithm=hashes.SHA384(), length=length, info=info).derive(prk)


def mac(key: bytes, data: bytes) -> bytes:
    return hmac.new(key, data, hashlib.sha384).digest()


def u64(n: int) -> bytes:
    return n.to_bytes(8, "big")


# ------------------------------------------------------- generated words
CONSONANTS = "bdfghklmnprstvz"
VOWELS = "aeiou"
SYLLABLES = [c + v for c in CONSONANTS for v in VOWELS]  # 75 spoken syllables


def word_stream(key: bytes, label: str):
    """An endless keyed stream of syllables (no bias: bytes >= 225 are skipped)."""
    counter = 0
    while True:
        block = mac(key, LABEL + b" words|" + label.encode() + b"|" + u64(counter))
        counter += 1
        for byte in block:
            if byte < 225:
                yield SYLLABLES[byte % 75]


def make_words(key: bytes, label: str, count: int, syllables: int = 3, avoid=()) -> list[str]:
    """count different spoken words, made from the key. Same key, same words."""
    out: list[str] = []
    taken = set(avoid)
    stream = word_stream(key, label)
    while len(out) < count:
        w = "".join(next(stream) for _ in range(syllables))
        if w not in taken:
            taken.add(w)
            out.append(w)
    return out


def speakable(data: bytes, count: int = 3) -> str:
    """A fingerprint people can say aloud and compare, e.g. 'tomaki-...'."""
    return "-".join(make_words(data, "speak", count, syllables=3))


# ---------------------------------------------------------------- dialect
GREETING_FIELDS = ("charter", "suites", "eph", "kem", "who", "nonce", "suite", "sig", "confirm", "step", "time")
FRAME_FIELDS = ("gate", "seq", "kind", "commit", "body")
KINDS = ("data", "close", "ping", "pong")
STEPS = ("hello", "reply", "finish", "refuse")


class Dialect:
    """One generated vocabulary: what every field and message kind is called.

    The receiver ignores any field it does not know (grease), and nothing in
    the dialect is trusted for security: every value that matters is covered
    by a signature, a MAC or AES-GCM. The dialect changes the language, the
    building blocks keep it safe."""

    def __init__(self, seed: bytes, epoch: int, fields=FRAME_FIELDS, kinds=KINDS, grease: bool = True):
        self.epoch = epoch
        k = hkdf(seed, None, LABEL + b" dialect|" + u64(epoch), 64)
        self.gate_key = k[32:]
        vocab = make_words(k[:32], "names", len(fields) + len(kinds) + len(STEPS))
        self.names = dict(zip(fields, vocab[: len(fields)]))
        rest = vocab[len(fields):]
        self.kind_words = dict(zip(kinds, rest[: len(kinds)]))
        self.step_words = dict(zip(STEPS, rest[len(kinds):]))
        self._from_name = {v: k for k, v in self.names.items()}
        self._from_kind = {v: k for k, v in self.kind_words.items()}
        self._from_step = {v: k for k, v in self.step_words.items()}
        self._vocab = set(vocab)
        self.grease = grease

    def vocabulary(self) -> dict:
        return {"fields": dict(self.names), "kinds": dict(self.kind_words), "steps": dict(self.step_words)}

    def _grease_fields(self) -> dict:
        """0 to 2 harmless extra fields with fresh random names and values,
        so no partner can hard-code the exact shape of a message."""
        out = {}
        for _ in range(secrets.randbelow(3)):
            name = make_words(secrets.token_bytes(16), "grease", 1, avoid=self._vocab)[0]
            out[name] = b64e(secrets.token_bytes(1 + secrets.randbelow(24)))
        return out

    def encode(self, logical: dict) -> dict:
        items = {}
        for k, v in logical.items():
            if k == "kind":
                v = self.kind_words[v]
            elif k == "step":
                v = self.step_words[v]
            items[self.names[k]] = v
        if self.grease:
            items.update(self._grease_fields())
        keys = list(items)
        for i in range(len(keys) - 1, 0, -1):  # shuffle the field order
            j = secrets.randbelow(i + 1)
            keys[i], keys[j] = keys[j], keys[i]
        return {k: items[k] for k in keys}

    def decode(self, wire: dict, required=()) -> dict:
        if not isinstance(wire, dict):
            raise LanguageError("message is not an object")
        logical = {}
        for name, value in wire.items():
            field_name = self._from_name.get(name)
            if field_name is None:
                continue  # unknown or grease: ignored, never special-cased
            if field_name in ("kind", "step") and not isinstance(value, str):
                raise LanguageError("a word was expected")
            if field_name == "kind":
                if value not in self._from_kind:
                    raise LanguageError("unknown kind word")
                value = self._from_kind[value]
            elif field_name == "step":
                if value not in self._from_step:
                    raise LanguageError("unknown step word")
                value = self._from_step[value]
            logical[field_name] = value
        missing = [r for r in required if r not in logical]
        if missing:
            raise LanguageError("message is missing " + ", ".join(missing))
        return logical

    def speaks(self, wire: dict) -> bool:
        return isinstance(wire, dict) and self.names["gate"] in wire


def greeting_dialect(charter_id: str, grease: bool = True) -> Dialect:
    seed = sha384(LABEL + b" greeting", charter_id.encode())
    return Dialect(seed, 0, fields=GREETING_FIELDS, kinds=KINDS, grease=grease)


# ------------------------------------------------------------------- keys
def _spki(pub) -> str:
    return b64e(pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo))


def load_public(kind: str, spki_b64: str):
    key = serialization.load_der_public_key(b64d(spki_b64))
    expected = {
        "x25519": x25519.X25519PublicKey,
        "ed25519": ed25519.Ed25519PublicKey,
    }
    if kind in expected and not isinstance(key, expected[kind]):
        raise LanguageError("wrong key type for " + kind)
    if kind == "mlkem1024" and not (PQ_AVAILABLE and isinstance(key, mlkem.MLKEM1024PublicKey)):
        raise LanguageError("wrong key type for mlkem1024")
    if kind == "mldsa87" and not (PQ_AVAILABLE and isinstance(key, mldsa.MLDSA87PublicKey)):
        raise LanguageError("wrong key type for mldsa87")
    return key


@dataclass
class KeySet:
    """Secret keys for one side. Any of the four may be missing."""
    x25519: Any = None
    mlkem1024: Any = None
    ed25519: Any = None
    mldsa87: Any = None

    @classmethod
    def generate(cls, kinds=("x25519", "mlkem1024", "ed25519", "mldsa87")) -> "KeySet":
        ks = cls()
        if "x25519" in kinds:
            ks.x25519 = x25519.X25519PrivateKey.generate()
        if "ed25519" in kinds:
            ks.ed25519 = ed25519.Ed25519PrivateKey.generate()
        if PQ_AVAILABLE and "mlkem1024" in kinds:
            ks.mlkem1024 = mlkem.MLKEM1024PrivateKey.generate()
        if PQ_AVAILABLE and "mldsa87" in kinds:
            ks.mldsa87 = mldsa.MLDSA87PrivateKey.generate()
        return ks

    def public(self) -> dict:
        return {k: _spki(getattr(self, k).public_key()) for k in ("x25519", "mlkem1024", "ed25519", "mldsa87")
                if getattr(self, k) is not None}

    def to_secret_json(self) -> str:
        out = {}
        if self.x25519:
            out["x25519"] = b64e(self.x25519.private_bytes_raw())
        if self.ed25519:
            out["ed25519"] = b64e(self.ed25519.private_bytes_raw())
        if self.mlkem1024:
            out["mlkem1024"] = b64e(self.mlkem1024.private_bytes_raw())
        if self.mldsa87:
            out["mldsa87"] = b64e(self.mldsa87.private_bytes_raw())
        return json.dumps({"secret_keys": out, "warning": "Keep this file private. Never send it."}, indent=1)

    @classmethod
    def from_secret_json(cls, text: str) -> "KeySet":
        d = json.loads(text)["secret_keys"]
        ks = cls()
        if "x25519" in d:
            ks.x25519 = x25519.X25519PrivateKey.from_private_bytes(b64d(d["x25519"]))
        if "ed25519" in d:
            ks.ed25519 = ed25519.Ed25519PrivateKey.from_private_bytes(b64d(d["ed25519"]))
        if "mlkem1024" in d:
            ks.mlkem1024 = mlkem.MLKEM1024PrivateKey.from_seed_bytes(b64d(d["mlkem1024"]))
        if "mldsa87" in d:
            ks.mldsa87 = mldsa.MLDSA87PrivateKey.from_seed_bytes(b64d(d["mldsa87"]))
        return ks


def fingerprint(public: dict) -> str:
    return b64e(hashlib.sha3_256(canon(public)).digest())


# ----------------------------------------------------------------- suites
SUITES = {
    "AHP-H1": {"kem": ["x25519", "mlkem1024"], "sig": ["ed25519", "mldsa87"],
               "kdf": "HKDF-SHA384 bound to the greeting transcript",
               "aead": "AES-256-GCM, a new key and commitment value for every message",
               "strength": "hybrid post-quantum"},
    "AHP-D1": {"kem": ["x25519"], "sig": ["ed25519"],
               "kdf": "HKDF-SHA384 bound to the greeting transcript",
               "aead": "AES-256-GCM, a new key and commitment value for every message",
               "strength": "classical doorway (for systems without post-quantum support yet)"},
}


def sign_parts(keys: KeySet, kinds, message: bytes) -> dict:
    out = {}
    for k in kinds:
        priv = getattr(keys, k)
        if priv is None:
            raise LanguageError("missing signing key " + k)
        out[k] = b64e(priv.sign(message))
    return out


def verify_parts(public: dict, kinds, message: bytes, sig: dict) -> None:
    """Every listed signature must check out. One failing refuses all."""
    if not isinstance(sig, dict):
        raise LanguageError("signature missing")
    for k in kinds:
        if k not in sig or k not in public:
            raise LanguageError("signature part missing: " + k)
        try:
            load_public(k, public[k]).verify(b64d(sig[k]), message)
        except InvalidSignature as exc:
            raise LanguageError("signature does not check out") from exc


# ----------------------------------------------------------------- charter
def charter_id(body: dict) -> str:
    return b64e(hashlib.sha3_256(LABEL + b" charter|" + canon(body)).digest())


def verify_charter(charter: dict, pinned_root: str, now: float | None = None) -> dict:
    """Check a charter: its id is the hash of its body, the issuer is the
    pinned AHP root, and both root signatures check out. Returns the body."""
    if not isinstance(charter, dict) or "body" not in charter:
        raise LanguageError("not a charter")
    body = charter["body"]
    if body.get("format") != FORMAT:
        raise LanguageError("unknown charter format")
    cid = charter_id(body)
    if charter.get("id") != cid:
        raise LanguageError("charter id does not match its contents")
    issuer = body["issuer"]["keys"]
    if fingerprint(issuer) != pinned_root:
        raise LanguageError("charter was not issued by the pinned AHP root")
    kinds = [k for k in ("ed25519", "mldsa87") if k in issuer]
    verify_parts(issuer, kinds, LABEL + b" charter-sign|" + cid.encode(), charter.get("signatures"))
    today = time.strftime("%Y-%m-%d", time.gmtime(now or time.time()))
    if body.get("expires", "0000") < today:
        raise LanguageError("charter has expired; ask AHP for a new one")
    return body


def suite_open_now(body: dict, name: str, now: float | None = None) -> bool:
    for s in body["suites"]:
        if s["name"] == name:
            until = s.get("accept_new_until")
            if until is None:
                return True
            return (now or time.time()) <= calendar.timegm(time.strptime(until, "%Y-%m-%d")) + 86400
    return False


def best_suite(body: dict, offered: list, now: float | None = None) -> str:
    """The selection rule, written into every charter: the first suite in the
    charter's order that the partner offered and that is still open."""
    for s in body["suites"]:
        if s["name"] in offered and suite_open_now(body, s["name"], now):
            return s["name"]
    raise LanguageError("no suite in common that is still open")


# ------------------------------------------------------------------ session
PAD_BUCKETS = (64, 256, 1024, 4096, 16384, 65536)


def pad(data: bytes) -> bytes:
    n = len(data) + 1
    size = next((b for b in PAD_BUCKETS if b >= n), ((n + 65535) // 65536) * 65536)
    return data + b"\x80" + b"\x00" * (size - n)


def unpad(data: bytes) -> bytes:
    i = data.rstrip(b"\x00")
    if not i or i[-1] != 0x80:
        raise LanguageError("bad padding")
    return i[:-1]


class _Direction:
    """Keys and words for one direction. Keys move forward every epoch and old
    ones are wiped, so a key taken later cannot open earlier epochs."""

    def __init__(self, base_key: bytes, dialect_seed: bytes, epoch_len: int):
        self.epoch_len = epoch_len
        self.dialect_seed = dialect_seed
        self._keys = {0: base_key}
        self._dialects: dict[int, Dialect] = {}

    def epoch_key(self, epoch: int) -> bytes:
        low = min(self._keys)
        if epoch < low:
            raise LanguageError("that epoch's key is already wiped")
        while max(self._keys) < epoch:
            top = max(self._keys)
            self._keys[top + 1] = expand(self._keys[top], LABEL + b" ratchet", 32)
        return self._keys[epoch]

    def forget_before(self, epoch: int) -> None:
        for e in [e for e in self._keys if e < epoch]:
            if len(self._keys) > 1:
                del self._keys[e]
        for e in [e for e in self._dialects if e < epoch]:
            del self._dialects[e]

    def dialect(self, epoch: int) -> Dialect:
        if epoch not in self._dialects:
            self._dialects[epoch] = Dialect(self.dialect_seed, epoch)
        return self._dialects[epoch]


class Session:
    """An open session. seal() writes a message in the current dialect;
    open() reads one, refusing anything foreign, changed, or replayed."""

    REPLAY_WINDOW = 64

    def __init__(self, sid: bytes, role: str, charter_id_: str, suite: str, keys: dict, epoch_len: int,
                 partner: str):
        self.sid = sid
        self.role = role
        self.charter_id = charter_id_
        self.suite = suite
        self.partner = partner
        self.epoch_len = epoch_len
        mine, theirs = ("i2r", "r2i") if role == "initiator" else ("r2i", "i2r")
        self._send = _Direction(keys["key_" + mine], keys["dialect_" + mine], epoch_len)
        self._recv = _Direction(keys["key_" + theirs], keys["dialect_" + theirs], epoch_len)
        self._send_dir, self._recv_dir = mine, theirs
        self._next_seq = 0
        self._highest = -1
        self._seen = 0  # bitmap of the last REPLAY_WINDOW sequence numbers
        self.closed = False

    @property
    def session_words(self) -> str:
        return speakable(self.sid)

    def current_vocabulary(self) -> dict:
        return self._send.dialect(self._next_seq // self.epoch_len).vocabulary()

    def _aad(self, direction: str, seq: int, kind: str) -> bytes:
        return canon({"sid": b64e(self.sid), "dir": direction, "seq": seq, "kind": kind,
                      "suite": self.suite, "charter": self.charter_id})

    @staticmethod
    def _message_keys(epoch_key: bytes, seq: int) -> tuple[bytes, bytes, bytes]:
        m = expand(epoch_key, LABEL + b" message|" + u64(seq), 32 + 32 + 12)
        return m[:32], m[32:64], m[64:]

    def seal(self, data: Any, kind: str = "data") -> dict:
        if self.closed:
            raise LanguageError("session is closed")
        if kind not in KINDS:
            raise LanguageError("unknown kind")
        raw = data if isinstance(data, bytes) else canon(data) if not isinstance(data, str) else data.encode()
        tag = b"b" if isinstance(data, bytes) else b"s" if isinstance(data, str) else b"j"
        seq = self._next_seq
        self._next_seq += 1
        epoch = seq // self.epoch_len
        key, commit, nonce = self._message_keys(self._send.epoch_key(epoch), seq)
        body = AESGCM(key).encrypt(nonce, pad(tag + raw), self._aad(self._send_dir, seq, kind))
        d = self._send.dialect(epoch)
        gate = mac(d.gate_key, self.sid + u64(seq))[:12]
        wire = d.encode({"gate": b64e(gate), "seq": seq, "kind": kind, "commit": b64e(commit), "body": b64e(body)})
        self._send.forget_before(epoch)
        if kind == "close":
            self.closed = True
        return wire

    def _find_dialect(self, wire: dict) -> tuple[Dialect, int]:
        base = max(self._highest, 0) // self.epoch_len
        for epoch in (base, base + 1, base - 1, base + 2):
            if epoch < 0:
                continue
            try:
                d = self._recv.dialect(epoch)
            except LanguageError:
                continue
            if d.speaks(wire):
                return d, epoch
        raise LanguageError("message is not in this session's language")

    @_refuse_malformed
    def open(self, wire: dict) -> tuple[str, Any]:
        if self.closed:
            raise LanguageError("session is closed")
        d, epoch = self._find_dialect(wire)
        m = d.decode(wire, required=FRAME_FIELDS)
        seq = m["seq"]
        if type(seq) is not int or seq < 0 or seq // self.epoch_len != epoch:
            raise LanguageError("sequence number does not fit")
        gate = mac(d.gate_key, self.sid + u64(seq))[:12]
        if not hmac.compare_digest(gate, b64d(m["gate"])):
            raise LanguageError("gate check failed")  # cheap refusal before any decryption
        if seq <= self._highest - self.REPLAY_WINDOW or (
                seq <= self._highest and (self._seen >> (self._highest - seq)) & 1):
            raise LanguageError("replayed or too old")
        key, commit, nonce = self._message_keys(self._recv.epoch_key(epoch), seq)
        if not hmac.compare_digest(commit, b64d(m["commit"])):
            raise LanguageError("commitment check failed")
        try:
            plain = unpad(AESGCM(key).decrypt(nonce, b64d(m["body"]), self._aad(self._recv_dir, seq, m["kind"])))
        except InvalidTag as exc:
            raise LanguageError("message was changed or is not for this session") from exc
        if seq > self._highest:
            shift = seq - self._highest
            self._seen = ((self._seen << shift) | 1) & ((1 << self.REPLAY_WINDOW) - 1)
            self._highest = seq
        else:
            self._seen |= 1 << (self._highest - seq)
        self._recv.forget_before(self._highest // self.epoch_len - 1)
        tag, raw = plain[:1], plain[1:]
        value: Any = raw if tag == b"b" else raw.decode() if tag == b"s" else json.loads(raw)
        if m["kind"] == "close":
            self.closed = True
        return m["kind"], value


# ---------------------------------------------------------------- greeting
def _transcript(*parts: bytes) -> bytes:
    return sha384(LABEL + b" transcript", *parts)


def _session_keys(ikm: bytes, th: bytes, cid: str, suite: str) -> dict:
    out = hkdf(ikm, th, LABEL + b" session|" + cid.encode() + b"|" + suite.encode(), 32 * 7)
    names = ("key_i2r", "key_r2i", "dialect_i2r", "dialect_r2i", "confirm_r", "confirm_i", "sid")
    return {n: out[i * 32:(i + 1) * 32] for i, n in enumerate(names)}


def _ikm(suite: str, ss_pq: bytes, ss_ee: bytes, ss_es: bytes) -> bytes:
    # Transcript-bound combiner: every shared secret goes in, and the HKDF salt
    # is the hash of everything both sides said, including what was offered.
    parts = [ss_pq] if suite == "AHP-H1" else []
    return b"".join(len(p).to_bytes(2, "big") + p for p in parts + [ss_ee, ss_es])


class Initiator:
    """The partner's side (it speaks first)."""

    def __init__(self, charter: dict, pinned_root: str, my_keys: KeySet, now: float | None = None):
        self.body = verify_charter(charter, pinned_root, now)
        self.cid = charter["id"]
        self.keys = my_keys
        self.now = now
        self.greet = greeting_dialect(self.cid)
        partner = self.body["partner"]
        if fingerprint(partner["keys"]) != partner["fingerprint"]:
            raise LanguageError("partner keys in the charter do not match")
        mine = my_keys.public()
        for k, v in partner["keys"].items():
            if mine.get(k) != v:
                raise LanguageError("these keys are not the ones this charter was made for")
        self.offer = [s["name"] for s in self.body["suites"]
                      if set(SUITES[s["name"]]["sig"]) <= set(k for k in mine)
                      and (s["name"] != "AHP-H1" or PQ_AVAILABLE)
                      and suite_open_now(self.body, s["name"], now)]
        if not self.offer:
            raise LanguageError("no suite this side can speak is still open")
        self.session: Session | None = None

    def hello(self) -> dict:
        issuer = self.body["issuer"]["keys"]
        self._eph = x25519.X25519PrivateKey.generate()
        eph_pub = self._eph.public_key().public_bytes_raw()
        logical = {"step": "hello", "charter": self.cid, "suites": self.offer, "eph": b64e(eph_pub),
                   "who": self.body["partner"]["id"], "nonce": b64e(secrets.token_bytes(32)),
                   "time": int(self.now or time.time())}
        self._ss_pq = b""
        if "AHP-H1" in self.offer:
            self._ss_pq, ct = load_public("mlkem1024", issuer["mlkem1024"]).encapsulate()
            logical["kem"] = b64e(ct)
        self._hello = logical
        return self.greet.encode(logical)

    @_refuse_malformed
    def on_reply(self, wire: dict) -> dict:
        r = self.greet.decode(wire, required=("step",))
        if r["step"] == "refuse":
            raise LanguageError("AHP refused: " + str(r.get("confirm", "")))
        r = self.greet.decode(wire, required=("step", "suite", "eph", "nonce", "sig", "confirm"))
        if r["step"] != "reply":
            raise LanguageError("expected a reply")
        suite = r["suite"]
        if suite != best_suite(self.body, self.offer, self.now):
            raise LanguageError("AHP picked a weaker suite than the charter allows (downgrade refused)")
        issuer = self.body["issuer"]["keys"]
        core = {k: r[k] for k in ("step", "suite", "eph", "nonce")}
        th1 = _transcript(canon(self._hello))
        th2 = _transcript(th1, canon(core))
        eph_r = x25519.X25519PublicKey.from_public_bytes(b64d(r["eph"]))
        ss_ee = self._eph.exchange(eph_r)
        ss_es = self._eph.exchange(load_public("x25519", issuer["x25519"]))
        keys = _session_keys(_ikm(suite, self._ss_pq, ss_ee, ss_es), th2, self.cid, suite)
        verify_parts(issuer, SUITES[suite]["sig"], LABEL + b" responder|" + th2, r["sig"])
        if not hmac.compare_digest(mac(keys["confirm_r"], th2), b64d(r["confirm"])):
            raise LanguageError("key confirmation failed")
        th3 = _transcript(th2, canon(r["sig"]), b64d(r["confirm"]))
        fin = {"step": "finish", "sig": sign_parts(self.keys, SUITES[suite]["sig"], LABEL + b" initiator|" + th3),
               "confirm": b64e(mac(keys["confirm_i"], th3)), "charter": self.cid}
        self.session = Session(keys["sid"], "initiator", self.cid, suite, keys,
                               self.body["limits"]["epoch_messages"], self.body["partner"]["id"])
        del self._eph, self._ss_pq
        return self.greet.encode(fin)


class Responder:
    """AHP's side. Holds AHP's keys and every partner charter it has issued."""

    MAX_CLOCK_SKEW = 600  # seconds

    def __init__(self, my_keys: KeySet, charters: list[dict], pinned_root: str):
        self.keys = my_keys
        self.charters = {}
        self.greetings = {}
        for c in charters:
            self.add_charter(c, pinned_root)

    def add_charter(self, charter: dict, pinned_root: str) -> None:
        body = verify_charter(charter, pinned_root)
        if body["issuer"]["keys"] != self.keys.public():
            raise LanguageError("this charter was issued for different AHP keys")
        self.charters[charter["id"]] = body
        self.greetings[charter["id"]] = greeting_dialect(charter["id"])

    def _which(self, wire: dict):
        for cid, d in self.greetings.items():
            if d.names["charter"] in wire and wire.get(d.names["charter"]) == cid:
                return cid, d
        raise LanguageError("no charter speaks this greeting")

    def refusal(self, wire: dict, reason: str) -> dict:
        try:
            _, d = self._which(wire)
        except LanguageError:
            return {"refused": reason}
        return d.encode({"step": "refuse", "confirm": reason})

    @_refuse_malformed
    def accept(self, wire: dict, now: float | None = None) -> tuple[dict, dict]:
        cid, d = self._which(wire)
        body = self.charters[cid]
        if calendar.timegm(time.strptime(body["expires"], "%Y-%m-%d")) + 86400 <= (now or time.time()):
            raise LanguageError("this charter has expired")
        h = d.decode(wire, required=("step", "charter", "suites", "eph", "who", "nonce", "time"))
        if h["step"] != "hello" or h["who"] != body["partner"]["id"]:
            raise LanguageError("greeting is not a hello from this charter's partner")
        if abs(int(h["time"]) - int(now or time.time())) > self.MAX_CLOCK_SKEW:
            raise LanguageError("greeting is too old or from the future")
        if not isinstance(h["suites"], list):
            raise LanguageError("suites must be a list")
        suite = best_suite(body, h["suites"], now)
        ss_pq = b""
        if suite == "AHP-H1":
            if "kem" not in h:
                raise LanguageError("post-quantum part missing")
            ss_pq = self.keys.mlkem1024.decapsulate(b64d(h["kem"]))
        eph = x25519.X25519PrivateKey.generate()
        eph_i = x25519.X25519PublicKey.from_public_bytes(b64d(h["eph"]))
        ss_ee = eph.exchange(eph_i)
        ss_es = self.keys.x25519.exchange(eph_i)
        core = {"step": "reply", "suite": suite, "eph": b64e(eph.public_key().public_bytes_raw()),
                "nonce": b64e(secrets.token_bytes(32))}
        th1 = _transcript(canon(h))
        th2 = _transcript(th1, canon(core))
        keys = _session_keys(_ikm(suite, ss_pq, ss_ee, ss_es), th2, cid, suite)
        sig = sign_parts(self.keys, SUITES[suite]["sig"], LABEL + b" responder|" + th2)
        confirm = mac(keys["confirm_r"], th2)
        pending = {"cid": cid, "suite": suite, "keys": keys, "th3": _transcript(th2, canon(sig), confirm)}
        return pending, d.encode(dict(core, sig=sig, confirm=b64e(confirm)))

    @_refuse_malformed
    def finish(self, pending: dict, wire: dict) -> Session:
        cid = pending["cid"]
        body = self.charters[cid]
        f = self.greetings[cid].decode(wire, required=("step", "sig", "confirm"))
        if f["step"] != "finish":
            raise LanguageError("expected finish")
        th3 = pending["th3"]
        verify_parts(body["partner"]["keys"], SUITES[pending["suite"]]["sig"], LABEL + b" initiator|" + th3, f["sig"])
        if not hmac.compare_digest(mac(pending["keys"]["confirm_i"], th3), b64d(f["confirm"])):
            raise LanguageError("key confirmation failed")
        return Session(pending["keys"]["sid"], "responder", cid, pending["suite"], pending["keys"],
                       body["limits"]["epoch_messages"], body["partner"]["id"])
