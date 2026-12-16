#!/usr/bin/env python3
"""relock_omega_records.py
Back up, then re-lock, the older records that Toshay Zeigler's
Axiom Harmony Protocol (axiom_harmony_omega.py) locked before the
December 11, 2026 fix.

What it does, in order:
  1. LOOK.     Reads every text file in the folder you choose and finds
               the omega records in it. Changes nothing.
  2. BACKUP.   Copies every file that will change into a new backup
               folder, and checks each copy against the original.
  3. RE-LOCK.  Opens each older record and locks it again with the UTC
               key that the fixed omega builds first. Each new record is
               opened again with the UTC key alone before it is saved.
  4. CHECK.    Reads each saved file back from the disk and opens every
               re-locked record again. If anything does not match, the
               file is put back from the backup and the tool stops.

Your birth input is typed hidden. It is never written to the screen,
to the report or to any file. Your record text is never shown or saved.

Run it:   py relock_omega_records.py
   or:    py relock_omega_records.py "C:\\path\\to\\your\\folder"

Needs:    py -m pip install cryptography tzdata

Written December 16, 2026 for Toshay Zeigler (God's Love for Us LLC).
The key recipe below is the one in Toshay's axiom_harmony_omega.py,
copied exactly so the keys match. Nothing in it was changed.
"""

import base64
import getpass
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

TOOL_VERSION = "1.0 (December 16, 2026)"

# --------------------------------------------------------------------------
# Packages
# --------------------------------------------------------------------------

def _missing_packages():
    missing = []
    try:
        import cryptography  # noqa: F401
    except ImportError:
        missing.append("cryptography")
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo("America/Los_Angeles")
    except Exception:
        # On Windows, Python has no time zone list of its own. The tzdata
        # package supplies it. Without it, records locked on a computer set
        # to another US zone cannot be opened.
        missing.append("tzdata")
    return missing


try:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives import hashes, padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
except ImportError:  # handled in main(), with the exact command to run
    InvalidTag = Exception

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

# --------------------------------------------------------------------------
# The omega key recipe (the same as axiom_harmony_omega.py, fixed Dec 11)
# --------------------------------------------------------------------------

KEY_ZONE = "UTC"
OLD_RECORD_ZONES = ("America/Los_Angeles", "UTC", "America/New_York",
                    "America/Chicago", "America/Denver", "America/Phoenix",
                    "Pacific/Honolulu", "America/Anchorage")
LABELS = ("NSBD", "MDNR", "ICNG", "MYGL", "KBLH")
GCM_VERSION = "AHP-OMEGA-AES256-GCM-v1"
SHARE_VERSION = "AHP-SHARE-PACKAGE-v1"

_ENTRY = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?$")


def parse_birth_input(birth_input):
    try:
        birthdate, entry = birth_input.strip().split("+")
    except ValueError:
        raise ValueError("It must look like 01/31/1990+2025-01-01 12:00:00.123456789") from None
    dt_birth = datetime.strptime(birthdate.strip(), "%m/%d/%Y")
    m = _ENTRY.match(entry.strip())
    if not m:
        raise ValueError("The entry time must look like 2025-01-01 12:00:00.123456789 "
                         "(up to 9 digits after the dot)")
    digits = (m.group(2) or "").ljust(9, "0")
    dt_entry = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(
        microsecond=int(digits[:6]))
    return dt_birth, dt_entry, int(digits[6:])


def seed_for(birth_input, zone):
    """zone: a time zone name, or None for this computer's own clock."""
    dt_birth, dt_entry, extra_ns = parse_birth_input(birth_input)
    if zone is not None:
        if zone == "UTC":
            tz = timezone.utc
        else:
            if ZoneInfo is None:
                raise ValueError("no time zone data")
            try:
                tz = ZoneInfo(zone)
            except Exception:  # ZoneInfoNotFoundError is a KeyError
                raise ValueError("no time zone data for " + zone) from None
        dt_birth = dt_birth.replace(tzinfo=tz)
        dt_entry = dt_entry.replace(tzinfo=tz)
    combined_ns = (int(dt_birth.timestamp() * 1e9) + int(dt_entry.timestamp() * 1e9)
                   + extra_ns)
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


def unb64(text):
    """Read base64 in either alphabet (omega writes URL-safe; older CBC
    records were written in the standard one)."""
    t = text.strip().replace("-", "+").replace("_", "/")
    t += "=" * (-len(t) % 4)
    return base64.b64decode(t, validate=True)


def try_gcm(data, key):
    try:
        payload = json.loads(data.decode())
        nonce = base64.urlsafe_b64decode(payload["nonce"])
        encrypted = base64.urlsafe_b64decode(payload["ciphertext"])
        return AESGCM(key).decrypt(nonce, encrypted, payload["version"].encode()).decode()
    except (InvalidTag, UnicodeDecodeError, ValueError, KeyError, TypeError, AttributeError):
        return None


def try_cbc(data, key):
    if len(data) < 32 or len(data) % 16:
        return None
    try:
        iv, body = data[:16], data[16:]
        dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        padded = dec.update(body) + dec.finalize()
        unpadder = padding.PKCS7(128).unpadder()
        text = (unpadder.update(padded) + unpadder.finalize()).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None
    if not text or any(ord(c) < 32 and c not in "\t\r\n" for c in text):
        return None
    return text


def lock_gcm(key, plaintext):
    """The same output as omega's _encrypt_segment."""
    nonce = secrets.token_bytes(12)
    ct = AESGCM(key).encrypt(nonce, plaintext.encode(), GCM_VERSION.encode())
    payload = {
        "version": GCM_VERSION,
        "nonce": base64.urlsafe_b64encode(nonce).decode(),
        "ciphertext": base64.urlsafe_b64encode(ct).decode(),
    }
    return base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()


class KeyRing:
    """Every key omega could have used for one birth input. The UTC key
    is the only one used to lock. The older keys are used only to open,
    never to lock (NIST calls this a "deactivated" key)."""

    def __init__(self, birth_input):
        parse_birth_input(birth_input)  # refuses a malformed birth input
        self.birth_input = birth_input
        self.new_seed = seed_for(birth_input, KEY_ZONE)
        self.new_key = derive_key(self.new_seed, fingerprint_parts(self.new_seed)[0].encode()[:16])
        self.zones_skipped = []
        self._seeds = []          # (zone name, seed), UTC first, no repeats
        seen = set()
        for zone in [KEY_ZONE, None] + [z for z in OLD_RECORD_ZONES if z != KEY_ZONE]:
            try:
                s = seed_for(birth_input, zone)
            except ValueError:
                self.zones_skipped.append(zone)
                continue
            if s in seen:
                continue
            seen.add(s)
            self._seeds.append((zone or "this computer's clock", s))
        self._cache = {}

    def _key(self, seed, label, part):
        if (seed, label) not in self._cache:
            self._cache[(seed, label)] = derive_key(seed, part.encode()[:16])
        return self._cache[(seed, label)]

    def candidates(self, cbc):
        for zone, seed in self._seeds:
            parts = fingerprint_parts(seed)
            pairs = list(zip(LABELS, parts)) if cbc else [(LABELS[0], parts[0])]
            for label, part in pairs:
                yield zone, label, seed, self._key(seed, label, part)

    def open_all(self, data):
        """Try every key. Returns (is_gcm, list of (zone, label, seed, text))
        for every key that opens it. More than one different text means the
        record is ambiguous and is left alone."""
        is_gcm = data[:1] == b"{"
        hits = []
        for zone, label, seed, key in self.candidates(cbc=not is_gcm):
            text = try_gcm(data, key) if is_gcm else try_cbc(data, key)
            if text is not None:
                hits.append((zone, label, seed, text))
        return is_gcm, hits

    def opens_with_new_key_only(self, token):
        try:
            return try_gcm(unb64(token), self.new_key)
        except Exception:
            return None


# --------------------------------------------------------------------------
# Finding records in a file
# --------------------------------------------------------------------------

B64 = r"[A-Za-z0-9+/_-]"
EDEN_V1 = re.compile(r"EDEN:v1:(" + B64 + r"{24,}={0,2})")
EDEN_OLD = re.compile(r"EDEN<([^<>\r\n]{1,80})>:(" + B64 + r"{24,}={0,2})")
BARE = re.compile(r"(?<![A-Za-z0-9+/_=<:-])(" + B64 + r"{24,}={0,2})(?![A-Za-z0-9+/_=-])")

SKIP_DIRS = {".git", "__pycache__", "node_modules", "venv", ".venv", "env",
             "site-packages", ".idea", ".vscode"}
SKIP_EXT = {".py", ".pyc", ".pyw", ".js", ".ts", ".jsx", ".tsx", ".css", ".html", ".htm",
            ".exe", ".dll", ".so", ".zip", ".7z", ".rar", ".gz", ".png", ".jpg", ".jpeg",
            ".gif", ".webp", ".mp3", ".wav", ".mp4", ".mov", ".pdf", ".docx", ".xlsx",
            ".pptx", ".ico", ".ttf", ".woff", ".woff2"}
DB_EXT = {".db", ".sqlite", ".sqlite3"}
MAX_BYTES = 50 * 1024 * 1024
BACKUP_PREFIX = "omega_backup_"


class Record:
    def __init__(self, start, end, kind, token, outer_birth=None):
        self.start, self.end = start, end        # span of the whole match in the text
        self.kind = kind                         # "eden_v1", "eden_old" or "bare"
        self.token = token                       # the base64 record itself
        self.outer_birth = outer_birth           # the birth input written in EDEN<...>
        self.status = None                       # see classify()
        self.text_hash = None
        self.text = None
        self.new_token = None


def find_records(text):
    """Every omega record in the text, as Record objects, in order."""
    found, taken = [], []

    def overlaps(a, b):
        return any(not (b <= s or a >= e) for s, e in taken)

    for m in EDEN_OLD.finditer(text):
        found.append(Record(m.start(), m.end(), "eden_old", m.group(2), m.group(1)))
        taken.append((m.start(), m.end()))
    for m in EDEN_V1.finditer(text):
        if not overlaps(m.start(), m.end()):
            found.append(Record(m.start(), m.end(), "eden_v1", m.group(1)))
            taken.append((m.start(), m.end()))
    for m in BARE.finditer(text):
        if overlaps(m.start(), m.end()):
            continue
        try:
            data = unb64(m.group(1))
        except Exception:
            continue
        if data[:1] == b"{":
            try:
                version = json.loads(data.decode()).get("version")
            except Exception:
                continue
            if version == GCM_VERSION:
                found.append(Record(m.start(), m.end(), "bare", m.group(1)))
            elif version == SHARE_VERSION:
                r = Record(m.start(), m.end(), "share", m.group(1))
                r.status = "share_package"
                found.append(r)
        elif len(data) >= 32 and len(data) % 16 == 0:
            found.append(Record(m.start(), m.end(), "bare", m.group(1)))
    found.sort(key=lambda r: r.start)
    return found


def classify(record, ring):
    """Sets record.status to one of:
         new             already locked with the UTC key (nothing to do)
         relock          opened with an older key: will be locked again
         not_opened      did not open with this birth input (left alone;
                         for a bare CBC-shaped string this is usually just
                         a string that is not a record at all)
         ambiguous       two different keys gave two different texts (left alone)
         other_birth     an EDEN<...> record for a different birth input (left alone)
         share_package   a sharing package (left alone; it needs the share key)"""
    if record.status == "share_package":
        return
    if record.kind == "eden_old" and record.outer_birth.strip() != ring.birth_input.strip():
        record.status = "other_birth"
        return
    try:
        data = unb64(record.token)
    except Exception:
        record.status = "not_opened"
        return
    is_gcm, hits = ring.open_all(data)
    texts = {h[3] for h in hits}
    if not hits:
        record.status = "not_opened"
    elif len(texts) > 1:
        record.status = "ambiguous"
    else:
        zone, label, seed, text = hits[0]
        record.text = text
        record.text_hash = hashlib.sha256(text.encode()).hexdigest()
        if is_gcm and any(h[2] == ring.new_seed and h[1] == "NSBD" for h in hits):
            record.status = "new"
        else:
            record.status = "relock"
            record.opened_zone = zone
            record.opened_format = "AES-GCM" if is_gcm else "AES-CBC (older)"


# --------------------------------------------------------------------------
# Files
# --------------------------------------------------------------------------

def read_text_file(path):
    """Returns (bom, text) or None when the file is not UTF-8 text."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw:
        return None
    bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        text = raw[3:].decode("utf-8") if bom else raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return bom, text


def walk_files(folder):
    """Every file under folder, skipping backups made by this tool."""
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs
                         if d not in SKIP_DIRS and not d.startswith(BACKUP_PREFIX))
        for name in sorted(files):
            yield Path(root) / name


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def replace_with_retry(src, dst, tries=8):
    """os.replace swaps the file in one step. On Windows it can be refused
    for a moment while antivirus, OneDrive or an editor has the file open,
    so it waits and tries again."""
    delay = 0.25
    for attempt in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt == tries - 1:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 3.0)


def write_safely(path, data):
    """Write to a new file beside the old one, push it to the disk, then
    swap it in. If the computer stops halfway, the old file is still whole."""
    tmp = path.with_name("." + path.name + ".relock-" + secrets.token_hex(4))
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            shutil.copystat(path, tmp)
        except OSError:
            pass
        replace_with_retry(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    if hasattr(os, "O_DIRECTORY"):  # Mac and Linux: make the swap itself last
        try:
            fd = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass


# --------------------------------------------------------------------------
# The three steps
# --------------------------------------------------------------------------

class Plan:
    def __init__(self, folder):
        self.folder = folder
        self.files = []            # (path, bom, text, [Record])
        self.db_files = []
        self.counts = {k: 0 for k in ("new", "relock", "not_opened", "ambiguous",
                                      "other_birth", "share_package")}
        self.eden_old_count = 0
        self.unopened_cbc_shaped = 0   # strings shaped like an older record that did not open

    @property
    def to_change(self):
        return [f for f in self.files if any(r.status == "relock" for r in f[3])]


def look(folder, ring, progress=print):
    plan = Plan(folder)
    for path in walk_files(folder):
        ext = path.suffix.lower()
        if ext in DB_EXT:
            plan.db_files.append(path)
            continue
        if ext in SKIP_EXT or path.name.startswith(".") and ".relock-" in path.name:
            continue
        got = read_text_file(path)
        if got is None:
            continue
        bom, text = got
        records = find_records(text)
        if not records:
            continue
        for r in records:
            classify(r, ring)
            plan.counts[r.status] += 1
            if r.kind == "eden_old" and r.status == "relock":
                plan.eden_old_count += 1
        # A CBC-shaped string that does not open is almost always not a
        # record at all, so it is not counted as a record that failed.
        kept = [r for r in records
                if not (r.kind == "bare" and r.status == "not_opened"
                        and not r.token.startswith("eyJ"))]
        for r in records:
            if r not in kept:
                plan.counts["not_opened"] -= 1
                plan.unopened_cbc_shaped += 1
        if kept:
            plan.files.append((path, bom, text, kept))
    return plan


def make_backup(plan, stamp):
    """Copy every file that will change. Each copy is checked against the
    original byte for byte (by its SHA-256 fingerprint)."""
    folder = plan.folder
    parent = folder.parent if folder.parent != folder else folder
    backup = parent / f"{BACKUP_PREFIX}{folder.name or 'drive'}_{stamp}"
    backup.mkdir(parents=True, exist_ok=False)
    manifest = {"tool": "relock_omega_records.py " + TOOL_VERSION,
                "made": datetime.now().isoformat(timespec="seconds"),
                "folder": str(folder), "files": []}
    for path, _bom, _text, _records in plan.to_change:
        rel = path.relative_to(folder)
        dest = backup / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
        before, after = sha256_file(path), sha256_file(dest)
        if before != after:
            raise RuntimeError(f"The backup copy of {rel} does not match the original.")
        manifest["files"].append({"file": str(rel), "sha256_before": before})
    (backup / "backup_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return backup


def relock_file(entry, ring, convert_old_eden):
    """Builds the new file text. Every new record is opened again with the
    UTC key alone, and must give exactly the same text, before it is used."""
    path, bom, text, records = entry
    out, pos, changed = [], 0, 0
    for r in records:
        if r.status != "relock":
            continue
        new_token = lock_gcm(ring.new_key, r.text)
        check = ring.opens_with_new_key_only(new_token)
        if check is None or hashlib.sha256(check.encode()).hexdigest() != r.text_hash:
            raise RuntimeError(f"A re-locked record in {path.name} did not open again. "
                               "Nothing was saved for this file.")
        r.new_token = new_token
        if r.kind == "eden_old":
            replacement = (f"EDEN:v1:{new_token}" if convert_old_eden
                           else f"EDEN<{r.outer_birth}>:{new_token}")
        elif r.kind == "eden_v1":
            replacement = f"EDEN:v1:{new_token}"
        else:
            replacement = new_token
        out.append(text[pos:r.start])
        out.append(replacement)
        pos = r.end
        changed += 1
    out.append(text[pos:])
    new_text = "".join(out)
    data = (b"\xef\xbb\xbf" if bom else b"") + new_text.encode("utf-8")
    return data, changed


def verify_saved(path, expected_bytes, records, ring):
    raw = path.read_bytes()
    if raw != expected_bytes:
        return False
    for r in records:
        if r.status != "relock":
            continue
        if r.new_token not in raw.decode("utf-8-sig"):
            return False
        check = ring.opens_with_new_key_only(r.new_token)
        if check is None or hashlib.sha256(check.encode()).hexdigest() != r.text_hash:
            return False
    return True


def restore(path, backup, folder):
    src = backup / path.relative_to(folder)
    shutil.copy2(src, path)


def relock(plan, ring, backup, convert_old_eden, progress=print):
    done = []
    for entry in plan.to_change:
        path = entry[0]
        data, changed = relock_file(entry, ring, convert_old_eden)
        write_safely(path, data)
        if not verify_saved(path, data, entry[3], ring):
            restore(path, backup, plan.folder)
            raise RuntimeError(f"{path.name} did not check out after saving. "
                               "It was put back from the backup. Nothing after it was changed.")
        done.append((path, changed))
        progress(f"   Re-locked {changed} record(s) in {path.relative_to(plan.folder)}")
    return done


# --------------------------------------------------------------------------
# Talking to Toshay
# --------------------------------------------------------------------------

LINE = "-" * 66


def say(*lines):
    for line in lines:
        print(line)


def find_omega_files(folder):
    here = Path(__file__).resolve().parent
    seen, found = set(), []
    for base in (folder, here):
        for path in walk_files(base):
            if path.name == "axiom_harmony_omega.py" and path.resolve() not in seen:
                seen.add(path.resolve())
                found.append(path)
    return found


def omega_is_fixed(path):
    try:
        return 'KEY_ZONE = "UTC"' in path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def summary_lines(plan):
    c = plan.counts
    lines = [
        f"   Older records to re-lock:            {c['relock']}",
        f"   Already on the new UTC key:          {c['new']}",
        f"   Did not open with this birth input:  {c['not_opened']}",
    ]
    if c["ambiguous"]:
        lines.append(f"   Left alone, more than one key fit:   {c['ambiguous']}")
    if c["other_birth"]:
        lines.append(f"   EDEN<...> records for another birth input (left alone): {c['other_birth']}")
    if c["share_package"]:
        lines.append(f"   Sharing packages (left alone):       {c['share_package']}")
    lines.append(f"   Files that will change:              {len(plan.to_change)}")
    return lines


def ask(prompt):
    try:
        return input(prompt)
    except EOFError:
        return ""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    say("", "Omega records: back up, then re-lock with the UTC key",
        "Tool version " + TOOL_VERSION, LINE)

    missing = _missing_packages()
    if missing:
        say("First, one thing is needed on this computer. Type this and press Enter:",
            "", "   py -m pip install " + " ".join(missing), "",
            "Then run this tool again.")
        return 2

    # Which folder
    if argv:
        folder = Path(argv[0]).expanduser()
    else:
        typed = ask("Folder that holds your omega records (press Enter for the folder\n"
                    "this tool is in): ").strip().strip('"')
        folder = Path(typed).expanduser() if typed else Path(__file__).resolve().parent
    folder = folder.resolve()
    if not folder.is_dir():
        say(f"I can't find that folder: {folder}", "Check the path and run the tool again.")
        return 2

    # The fixed omega must be the one in use, or re-locked records won't open.
    omegas = find_omega_files(folder)
    old = [p for p in omegas if not omega_is_fixed(p)]
    if old:
        say("STOP: this copy of axiom_harmony_omega.py is the version from before",
            "the December 11 fix:", *("   " + str(p) for p in old), "",
            "Records re-locked now would not open with it. Replace it with the",
            "fixed file from GitHub (tszglr/innerlight, folder ahp_omega), then",
            "run this tool again. Nothing was changed.")
        return 3
    if not omegas:
        say("I did not find axiom_harmony_omega.py in this folder.",
            "Re-locked records open with the fixed omega (December 11, 2026) and",
            "with E.D.E.N. version 1. They do not open with an older omega file.")
        if ask("Type yes to go on, or press Enter to stop: ").strip().lower() != "yes":
            say("Stopped. Nothing was changed.")
            return 0

    # Birth input, typed hidden
    say("", "Type the birth input that locked these records. It stays hidden as",
        "you type, and it is never saved. Its shape (made-up numbers):",
        "   01/31/1990+2025-01-01 12:00:00.123456")
    birth_input = getpass.getpass("Birth input: ").strip()
    try:
        ring = KeyRing(birth_input)
    except ValueError as exc:
        say(f"That birth input was not understood. {exc}", "Nothing was changed.")
        return 2
    if ring.zones_skipped:
        say("Note: no time zone data for " + ", ".join(ring.zones_skipped) +
            ". Run: py -m pip install tzdata")

    # 1. LOOK
    say("", "Step 1 of 4: looking. Nothing is changed in this step...")
    plan = look(folder, ring)
    say("", "What I found:", *summary_lines(plan))
    if plan.db_files:
        say(f"   Database files not opened (omega does not use them): {len(plan.db_files)}")
    total_found = sum(plan.counts.values())
    if plan.counts["relock"] == 0:
        if total_found == 0 and plan.unopened_cbc_shaped:
            say("", f"I found {plan.unopened_cbc_shaped} string(s) shaped like older records, but",
                "none opened with this birth input. They may be other text, or the",
                "birth input may be different. Check it and run the tool again.")
        elif total_found == 0:
            say("", "No omega records were found in this folder. Nothing to do.",
                "If your records are somewhere else, run the tool again on that folder.")
        elif plan.counts["new"] and not plan.counts["not_opened"]:
            say("", "Every record here is already on the new UTC key. Nothing to do.")
        else:
            say("", "Nothing to re-lock with this birth input. If you expected records",
                "to open, check the birth input and run the tool again.")
        return 0

    convert = False
    if plan.eden_old_count:
        n = plan.eden_old_count
        say("", (f"{n} of these is" if n == 1 else f"{n} of these are") +
            " the June 2026 EDEN<...> kind, which writes",
            "your birth input in plain text in front of the record.",
            "A suggestion, for your approval: change them to the EDEN:v1",
            "kind, which does not show the birth input. Your eden_module.py and",
            "E.D.E.N. version 1 both open EDEN:v1.")
        convert = ask("Type change to switch them to EDEN:v1, or press Enter to keep\n"
                      "them as they are: ").strip().lower() == "change"

    say("", "Next: I make a backup copy of every file that will change, then",
        "re-lock. Each file is checked after it is saved.")
    if ask("Type RELOCK to go on, or press Enter to stop: ").strip() != "RELOCK":
        say("Stopped. Nothing was changed.")
        return 0

    # 2. BACKUP
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    say("", "Step 2 of 4: backing up...")
    try:
        backup = make_backup(plan, stamp)
    except Exception as exc:
        say(f"The backup did not finish: {exc}", "Nothing was changed.")
        return 4
    say(f"   Backup made and checked: {backup}")

    # 3 and 4. RE-LOCK and CHECK
    say("", "Steps 3 and 4 of 4: re-locking and checking each file...")
    try:
        done = relock(plan, ring, backup, convert)
    except Exception as exc:
        say("", f"STOPPED: {exc}", f"Your backup is here: {backup}")
        write_report(backup, plan, [], convert, error=str(exc))
        return 5
    write_report(backup, plan, done, convert)

    total = sum(n for _p, n in done)
    say("", LINE, f"Done. {total} record(s) in {len(done)} file(s) are now on the UTC key.",
        "", "What to do next:",
        "   1. Open your records with your program the way you always do.",
        "   2. Keep the backup folder until you have checked them:",
        f"      {backup}",
        "   3. The backup still holds the records with their older locks. Once",
        "      you are satisfied, you can delete the backup folder.",
        "   A short report (no birth input, no record text) is in the backup folder.")
    return 0


def write_report(backup, plan, done, convert, error=None):
    lines = ["Omega re-lock report", "Tool version " + TOOL_VERSION,
             "Made " + datetime.now().isoformat(timespec="seconds"),
             "Folder " + str(plan.folder), "", *summary_lines(plan), ""]
    if plan.eden_old_count:
        lines.append("EDEN<...> records changed to EDEN:v1: " + ("yes" if convert else "no"))
    for path, n in done:
        lines.append(f"Re-locked {n} record(s) in {path.relative_to(plan.folder)}")
    if error:
        lines += ["", "Stopped: " + error]
    lines += ["", "No birth input and no record text are in this report."]
    (backup / "relock_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        code = main()
    except KeyboardInterrupt:
        print("\nStopped by you. If this happened during step 3, every file is either",
              "\nwhole and old or whole and new; your backup folder has the originals.")
        code = 1
    if os.name == "nt" and sys.stdin.isatty():
        input("\nPress Enter to close this window.")
    sys.exit(code)
