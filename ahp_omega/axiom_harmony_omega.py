# axiom_harmony_omega.py
# Revolutionary Sovereign Encryption Framework for Sacred Data
#
# Fixed December 11, 2026 (two fixes Toshay asked for):
#   1. The entry time may now have up to 9 digits after the dot (nanoseconds).
#      Before, only 6 were accepted, so the dashboard's sign-up step failed.
#   2. The key is now built in UTC, the clock Render uses, so the same
#      birth_input makes the same key on every computer.
# Records locked before these fixes still open: _decrypt_segment also tries
# the key the old version made (this computer's own time zone, then common
# US zones). See "Keys for records made before the fix" below.

import hashlib
import re
import secrets
import time
from datetime import datetime, timezone
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import json

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python before 3.9
    ZoneInfo = None

KEY_ZONE = "UTC"  # the zone every new key is built in, the same as Render

# Zones tried, after this computer's own zone, for records made before the fix.
OLD_RECORD_ZONES = ("America/Los_Angeles", "UTC", "America/New_York",
                    "America/Chicago", "America/Denver", "America/Phoenix",
                    "Pacific/Honolulu", "America/Anchorage")

FINGERPRINT_LABELS = ("NSBD", "MDNR", "ICNG", "MYGL", "KBLH")

_ENTRY = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?$")


def parse_birth_input(birth_input):
    """Split "MM/DD/YYYY+YYYY-MM-DD HH:MM:SS.fffffffff" into its parts.
    Up to 9 digits after the dot are accepted. Returns the birth date, the
    entry time to the microsecond (6 digits), and digits 7 to 9 as a
    number of nanoseconds."""
    try:
        birthdate, entry_timestamp = birth_input.strip().split("+")
    except ValueError:
        raise ValueError("birth_input must look like 07/12/1975+2025-03-31 14:33:45.273849123")
    dt_birth = datetime.strptime(birthdate.strip(), "%m/%d/%Y")
    m = _ENTRY.match(entry_timestamp.strip())
    if not m:
        raise ValueError("The entry time must look like 2025-03-31 14:33:45.273849123 "
                         "(up to 9 digits after the dot)")
    digits = (m.group(2) or "").ljust(9, "0")
    dt_entry = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(
        microsecond=int(digits[:6]))
    extra_ns = int(digits[6:])
    return dt_birth, dt_entry, extra_ns


def seed_for(birth_input, zone=KEY_ZONE):
    """The seed. zone is a time zone name, or None for this computer's own
    zone (how every version before the fix worked)."""
    dt_birth, dt_entry, extra_ns = parse_birth_input(birth_input)
    if zone is not None:
        if zone == "UTC":
            tz = timezone.utc
        elif ZoneInfo is not None:
            try:
                tz = ZoneInfo(zone)
            except Exception:
                # Windows has no time zone list of its own. Without the
                # tzdata package (py -m pip install tzdata) this zone is
                # skipped instead of stopping the program.
                raise ValueError("This Python has no time zone data for " + zone) from None
        else:
            raise ValueError("This Python has no time zone data for " + zone)
        dt_birth = dt_birth.replace(tzinfo=tz)
        dt_entry = dt_entry.replace(tzinfo=tz)
    # Same arithmetic as before the fix. Digits 7 to 9 are added on as
    # nanoseconds, so a 6-digit entry time gives exactly the old number.
    combined_ns = int(dt_birth.timestamp() * 1e9) + int(dt_entry.timestamp() * 1e9) + extra_ns
    return hashlib.sha512(str(combined_ns).encode()).hexdigest()


def fingerprint_parts(seed):
    s = seed.encode()
    return [
        f"NSBD-{hashlib.sha3_256(s).hexdigest()}",
        f"MDNR-{hashlib.blake2b(s).hexdigest()}",
        f"ICNG-{hashlib.sha256(s).hexdigest()}",
        f"MYGL-{hashlib.sha3_512(s).hexdigest()}",
        f"KBLH-{hashlib.sha384(s).hexdigest()}",
    ]


def derive_key(seed, salt):
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100000)
    return kdf.derive(seed.encode())


def _local_zone_name():
    return time.tzname[0] if time.tzname else "this computer's zone"


def try_gcm(data, key):
    try:
        payload = json.loads(data.decode())
        nonce = base64.urlsafe_b64decode(payload["nonce"])
        encrypted = base64.urlsafe_b64decode(payload["ciphertext"])
        return AESGCM(key).decrypt(nonce, encrypted, payload["version"].encode()).decode()
    except (InvalidTag, UnicodeDecodeError, ValueError, KeyError, TypeError):
        return None


def try_cbc(data, key):
    if len(data) < 32 or len(data) % 16:
        return None
    try:
        iv, legacy_ciphertext = data[:16], data[16:]
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        padded_data = decryptor.update(legacy_ciphertext) + decryptor.finalize()
        unpadder = padding.PKCS7(128).unpadder()
        text = (unpadder.update(padded_data) + unpadder.finalize()).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None
    # A wrong key can pass the padding check by chance. Real records are
    # readable text, so anything with control characters is refused.
    if any(ord(c) < 32 and c not in "\t\r\n" for c in text):
        return None
    return text


class AxiomHarmonyProtocol:
    def __init__(self, birth_input):
        self.birth_input = birth_input  # e.g., "07/12/1975+2025-03-31 14:33:45.273849123"
        self.seed = self._generate_seed(birth_input)
        self.fingerprint = self._create_ethereal_fingerprint()
        self.key = self._derive_key()
        self.opened_with = None  # after a decrypt: which key opened the record
        self._old_keys = None
        self._key_cache = {}

    def _generate_seed(self, birth_input):
        # Built in UTC, so every computer and Render make the same seed.
        return seed_for(birth_input, KEY_ZONE)

    def _derive_key(self):
        return derive_key(self.seed, self.fingerprint.encode()[:16])

    def _create_ethereal_fingerprint(self):
        components = [
            self._encode_nsibidi(),
            self._encode_medu_neter(),
            self._encode_i_ching(),
            self._encode_maya_glyphs(),
            self._encode_kabbalah()
        ]
        return "::".join(components)

    def _encode_nsibidi(self):
        return f"NSBD-{hashlib.sha3_256(self.seed.encode()).hexdigest()}"

    def _encode_medu_neter(self):
        return f"MDNR-{hashlib.blake2b(self.seed.encode()).hexdigest()}"

    def _encode_i_ching(self):
        return f"ICNG-{hashlib.sha256(self.seed.encode()).hexdigest()}"

    def _encode_maya_glyphs(self):
        return f"MYGL-{hashlib.sha3_512(self.seed.encode()).hexdigest()}"

    def _encode_kabbalah(self):
        return f"KBLH-{hashlib.sha384(self.seed.encode()).hexdigest()}"

    # ---- Keys for records made before the fix -------------------------------
    def _keys_for_old_records(self):
        """Keys the version before the fix could have made: this computer's
        own zone first, then common US zones. Built only when a record does
        not open with the UTC key, and only once."""
        if self._old_keys is None:
            keys, seen = [], {self.seed}
            zones = [None] + [z for z in OLD_RECORD_ZONES]
            for zone in zones:
                try:
                    seed = seed_for(self.birth_input, zone)
                except ValueError:
                    continue
                if seed in seen:
                    continue
                seen.add(seed)
                keys.append((zone or _local_zone_name(), seed))
            self._old_keys = keys
        return self._old_keys

    def _cached_key(self, seed, label, part):
        if (seed, label) not in self._key_cache:
            self._key_cache[(seed, label)] = derive_key(seed, part.encode()[:16])
        return self._key_cache[(seed, label)]

    def _all_keys(self, cbc):
        """(zone, salt label, key) in the order they are tried."""
        labels = FINGERPRINT_LABELS if cbc else FINGERPRINT_LABELS[:1]
        yield (KEY_ZONE, "NSBD", self.key)
        if cbc:
            parts = fingerprint_parts(self.seed)
            for label, part in zip(labels[1:], parts[1:]):
                yield (KEY_ZONE, label, self._cached_key(self.seed, label, part))
        for zone, seed in self._keys_for_old_records():
            parts = fingerprint_parts(seed)
            for label, part in zip(labels, parts):
                yield (zone, label, self._cached_key(seed, label, part))

    def _encrypt_segment(self, plaintext):
        nonce = secrets.token_bytes(12)
        ciphertext = AESGCM(self.key).encrypt(nonce, plaintext.encode(), b"AHP-OMEGA-AES256-GCM-v1")
        payload = {
            "version": "AHP-OMEGA-AES256-GCM-v1",
            "nonce": base64.urlsafe_b64encode(nonce).decode(),
            "ciphertext": base64.urlsafe_b64encode(ciphertext).decode(),
        }
        return base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()

    def _decrypt_segment(self, ciphertext):
        data = base64.urlsafe_b64decode(ciphertext)
        is_gcm = data[:1] == b"{"
        for zone, label, key in self._all_keys(cbc=not is_gcm):
            text = try_gcm(data, key) if is_gcm else try_cbc(data, key)
            if text is not None:
                self.opened_with = {"time_zone": zone, "salt_label": label,
                                    "format": "AES-GCM" if is_gcm else "AES-CBC (older)",
                                    "made_before_fix": (zone, label) != (KEY_ZONE, "NSBD")}
                return text
        if is_gcm:
            raise InvalidTag("This record did not open with this birth_input.")
        raise ValueError("This record did not open with this birth_input.")

    def upgrade_segment(self, ciphertext):
        """Open a record (old or new) and lock it again with the UTC key."""
        return self._encrypt_segment(self._decrypt_segment(ciphertext))

    def encrypt_records(self, records):
        encrypted_records = {}
        for category, data in records.items():
            encrypted_records[category] = self._encrypt_segment(data)
        return encrypted_records

    def decrypt_records(self, encrypted_records, authorized_categories=None):
        decrypted_records = {}
        categories = authorized_categories or encrypted_records.keys()
        for category in categories:
            if category in encrypted_records:
                decrypted_records[category] = self._decrypt_segment(encrypted_records[category])
        return decrypted_records

    def encrypt(self, plaintext):
        composite = f"{self.fingerprint}::{plaintext}"
        return hashlib.sha3_512(composite.encode()).hexdigest()

    def summary(self):
        return {
            "seed": self.seed[:16] + "...",
            "fingerprint": self.fingerprint,
        }
