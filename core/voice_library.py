"""
Voices for many backgrounds, in every site language.

December 15, 2026. The founder asked for voices that help everyone feel
comfortable, without stereotyping anyone: African American voices,
Spanish-accented and Chinese-accented English, all kinds of accents, native
voices in each of the site's languages, and an even balance of women and men.

How the voices are chosen (from the founder's layered research rule):

- They come from the voice service's shared library of real people's voices
  ("professional" voices recorded by the speakers themselves), because
  listeners in published studies said voices made up by a computer often
  sounded like a stereotype of their accent rather than a real person.
  (FAccT 2025, "It's not a representation of me"; arXiv 2403.11209 on
  building an African American voice: no slang, no forced dialect, the real
  texture and intonation of a real speaker, and the community involved.)
- Every accent the service offers for English gets its own small group with
  women and men in equal number, and the accents the founder named get two
  of each. Every other site language gets four women and four men, spread
  across that language's own regional accents.
- Left out on purpose: character, comedy, cartoon or parody voices, any
  voice described with words that mock a group, whispering or seductive
  voices, children's voices, voices that cost extra per word, voices whose
  owner checks every line (a crisis line could be blocked), and voices that
  could vanish without at least 30 days' notice.
- The person always chooses. No voice is ever picked for anyone because of
  their language, their name or how they look.
- The founder can hear every voice on a private page and hide any voice he
  or the people he asks feel is not right. Hidden voices are never offered.

The list is built in the background, kept on the server's lasting disk, and
refreshed once a week. Listing voices and their free samples costs no voice
credits; speaking costs the same per word with any of these voices.
"""

from __future__ import annotations

import json
import math
import os
import threading
import time
import urllib.parse
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional

API = "https://api.elevenlabs.io"
DATA_DIR = os.environ.get("VOICE_DATA_DIR") or ("/var/data" if os.path.isdir("/var/data") else "/tmp")
CATALOG_FILE = os.path.join(DATA_DIR, "voice_catalog.json")
CHOICES_FILE = os.path.join(DATA_DIR, "voice_founder_choices.json")
REFRESH_EVERY = 7 * 24 * 3600
RETRY_AFTER_FAIL = 30 * 60
PAUSE = 0.35            # between calls while building, to be gentle with the service
AUTOSTART = True        # tests switch this off

# Site language -> the service's language code. Tongan is not spoken by the
# service, so it has no voices here and the site uses the device voice.
LANGS = {"en": "en", "es": "es", "zh": "zh", "hi": "hi", "pa": "pa", "bn": "bn",
         "tl": "fil", "sw": "sw", "am": "am", "ha": "ha", "ru": "ru", "uk": "uk", "bs": "bs"}

# English accents the founder named, plus the two most common: two women and
# two men each. Every other accent: one woman and one man.
ENGLISH_TWO_EACH = ("african-american", "american", "british", "latino", "hispanic",
                    "mexican", "spanish", "chinese", "indian", "nigerian", "filipino")
OTHER_LANG_EACH = 4

# Used only if the service's own accent list cannot be read.
FALLBACK_ENGLISH_ACCENTS = (
    "american", "african-american", "british", "australian", "canadian", "irish",
    "scottish", "welsh", "new-zealand", "south-african", "nigerian", "ghanaian",
    "kenyan", "jamaican", "caribbean", "indian", "pakistani", "filipino", "chinese",
    "korean", "japanese", "vietnamese", "latino", "mexican", "puerto-rican", "spanish",
    "brazilian", "arabic", "middle-eastern", "russian", "polish", "german", "french",
    "italian", "southern-american", "new-york")

KIND_WORDS = ("warm", "calm", "soft", "soothing", "gentle", "reassuring", "comforting",
              "friendly", "kind", "caring", "smooth", "relaxed", "mellow", "natural",
              "conversational", "clear", "deep", "confident", "pleasant", "grounded")

# A voice whose name, description or use mentions any of these is never offered.
BLOCK_WORDS = (
    "character", "cartoon", "anime", "animation", "comedy", "comedic", "funny", "meme",
    "parody", "impression", "impersonat", "caricature", "stereotyp", "exaggerat",
    "mock", "fake accent", "broken english", "ghetto", " hood ", "gangsta", "gangster",
    "thug", "ebonics", "slang", "ratchet", "villain", "evil", "demon", "monster",
    "horror", "creepy", "scary", "pirate", "drunk", "crazy", "angry", "aggressive",
    "shout", "scream", "yelling", "seductive", "sexy", "sensual", "sultry", "flirt",
    "erotic", "nsfw", "asmr", "whisper", "child", " kid ", " kids", "toddler", "baby",
    " teen", "cowboy", "wizard", "robot", "alien", "goblin", "hype", "trailer",
    "announcer", "auctioneer", "sassy", "raspy", "gravel", "old-timey", "old timey",
    "game ", "gaming", "tiktok")
BLOCK_USE_CASES = ("characters", "characters_animation", "asmr", "entertainment_tv",
                   "advertisement")

_lock = threading.Lock()
_building = False
_catalog: Optional[Dict[str, Any]] = None
_choices: Optional[Dict[str, Any]] = None
_last_fail = 0.0


# ---------------------------------------------------------------------------
# Lasting files
# ---------------------------------------------------------------------------
def _read(path: str, default: Dict[str, Any]) -> Dict[str, Any]:
    try:
        with open(path) as f:
            d = json.load(f)
            return d if isinstance(d, dict) else default
    except Exception:
        return default


def _write(path: str, data: Dict[str, Any]) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except Exception as e:
        print(f"[Voice] could not save {os.path.basename(path)}: {e}")


def catalog() -> Dict[str, Any]:
    global _catalog
    if _catalog is None:
        _catalog = _read(CATALOG_FILE, {"built": 0, "langs": {}})
    return _catalog


def choices() -> Dict[str, Any]:
    """The founder's own choices: voices he hid, and voices the service
    could not speak with (set aside automatically)."""
    global _choices
    if _choices is None:
        _choices = _read(CHOICES_FILE, {"hidden": {}, "broken": {}})
        _choices.setdefault("hidden", {})
        _choices.setdefault("broken", {})
    return _choices


def set_hidden(voice_id: str, hidden: bool) -> None:
    with _lock:
        c = choices()
        if hidden:
            c["hidden"][voice_id] = time.time()
        else:
            c["hidden"].pop(voice_id, None)
        _write(CHOICES_FILE, c)


def mark_broken(voice_id: str, why: str) -> None:
    with _lock:
        c = choices()
        c["broken"][voice_id] = {"at": time.time(), "why": why[:200]}
        _write(CHOICES_FILE, c)
    print(f"[Voice] library voice {voice_id} set aside: {why[:120]}")


def find(voice_id: str) -> Optional[Dict[str, Any]]:
    for vs in catalog().get("langs", {}).values():
        for v in vs:
            if v.get("id") == voice_id:
                return v
    return None


# ---------------------------------------------------------------------------
# Reading the shared library
# ---------------------------------------------------------------------------
def _get(path: str, params: Dict[str, Any]) -> Dict[str, Any]:
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}, doseq=True)
    headers = {"Accept": "application/json"}
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if key:
        headers["xi-api-key"] = key
    req = urllib.request.Request(API + path + ("?" + q if q else ""), headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())


def _shared(lang: str, gender: str, accent: Optional[str], category: Optional[str]) -> List[Dict[str, Any]]:
    params = {"language": lang, "gender": gender, "accent": accent, "category": category,
              "include_custom_rates": "false", "include_live_moderated": "false",
              "min_notice_period_days": 30, "sort": "usage_character_count_1y",
              "page_size": 60 if accent else 100}
    return list(_get("/v1/shared-voices", params).get("voices") or [])


def _accents(lang: str) -> List[Dict[str, str]]:
    try:
        d = _get("/v1/voices/accents", {"language": lang})
        out = [{"slug": a.get("accent", ""), "name": a.get("name", "")}
               for a in d.get("accents") or [] if a.get("accent")]
        if out:
            return out
    except Exception as e:
        print(f"[Voice] could not read the accent list for {lang}: {e}")
    if lang == "en":
        return [{"slug": s, "name": ""} for s in FALLBACK_ENGLISH_ACCENTS]
    return []


def _text(v: Dict[str, Any]) -> str:
    return " " + " ".join(str(v.get(k) or "") for k in
                          ("name", "description", "descriptive", "use_case", "category")).lower() + " "


def acceptable(v: Dict[str, Any]) -> bool:
    if not v.get("voice_id") or not v.get("public_owner_id"):
        return False
    # only voices cloned from a real person's own recordings, never made up
    if (v.get("category") or "") not in ("professional", "high_quality"):
        return False
    if v.get("live_moderation_enabled"):
        return False
    if (v.get("category") or "") == "famous":
        return False
    try:
        if v.get("rate") not in (None, "", 0) and float(v.get("rate")) > 1:
            return False
    except (TypeError, ValueError):
        return False
    if (v.get("use_case") or "").lower() in BLOCK_USE_CASES:
        return False
    t = _text(v)
    return not any(b in t for b in BLOCK_WORDS)


def score(v: Dict[str, Any], lang: str) -> float:
    t = _text(v)
    s = 3.0 * sum(1 for w in KIND_WORDS if w in t)
    s += {"conversational": 6, "narrative_story": 3, "informative_educational": 3,
          "social_media": 1}.get((v.get("use_case") or "").lower(), 0)
    if (v.get("category") or "") == "professional":
        s += 3
    for vl in v.get("verified_languages") or []:
        if (vl.get("language") or "") == lang:
            s += 3
            break
    s += min(8.0, math.log10(1 + float(v.get("usage_character_count_1y") or 0)))
    return s


def _clean_name(raw: str) -> str:
    n = (raw or "Voice")
    for sep in (" - ", " | ", "|", "(", ",", " – ", " — ", ":"):
        n = n.split(sep)[0]
    n = "".join(ch for ch in n if ch.isalpha() or ch in " '-").strip()
    words = n.split()
    if not words:
        return "Voice"
    return (words[0] if len(words) > 2 or len(n) > 18 else n).strip()[:18].title()


def _accent_name(slug: str, given: str) -> str:
    if given:
        return given
    return " ".join(w.capitalize() for w in (slug or "").replace("_", "-").split("-")) or "Voice"


def entry(v: Dict[str, Any], lang: str, accent_slug: str, accent_name: str) -> Dict[str, Any]:
    gender = (v.get("gender") or "").lower()
    who = {"female": "woman", "male": "man"}.get(gender, "voice")
    t = (str(v.get("descriptive") or "") + " " + str(v.get("description") or "")).lower()
    kind = next((w for w in KIND_WORDS if w in t and w not in ("conversational", "natural", "deep",
                                                                  "confident", "clear")), "")
    name = _clean_name(v.get("name") or "")
    preview = v.get("preview_url") or ""
    for vl in v.get("verified_languages") or []:
        if (vl.get("language") or "") == lang and vl.get("preview_url"):
            preview = vl["preview_url"]
            break
    return {"id": v["voice_id"], "owner": v["public_owner_id"], "name": name,
            "gender": gender if gender in ("female", "male") else "",
            "accent": accent_slug or (v.get("accent") or ""),
            "group": accent_name or _accent_name(v.get("accent") or "", ""),
            "label": f"{name} - {(kind + ' ') if kind else ''}{who}",
            "preview": preview, "category": v.get("category") or "",
            "use": v.get("use_case") or ""}


def _pick(cands: List[Dict[str, Any]], lang: str, n: int, taken: set) -> List[Dict[str, Any]]:
    ok = [v for v in cands if acceptable(v) and v["voice_id"] not in taken]
    ok.sort(key=lambda v: score(v, lang), reverse=True)
    return ok[:n]


def _build_english() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    taken: set = set()
    for a in _accents("en"):
        slug, nm = a["slug"], _accent_name(a["slug"], a["name"])
        n = 2 if slug in ENGLISH_TWO_EACH else 1
        for g in ("female", "male"):
            got: List[Dict[str, Any]] = []
            for cat in ("professional", "high_quality"):
                try:
                    got = _pick(_shared("en", g, slug, cat), "en", n, taken)
                except Exception as e:
                    print(f"[Voice] library read failed (en/{slug}/{g}): {e}")
                    got = []
                time.sleep(PAUSE)
                if got:
                    break
            for v in got:
                taken.add(v["voice_id"])
                out.append(entry(v, "en", slug, nm))
    return out


def _build_other(lang: str) -> List[Dict[str, Any]]:
    names = {a["slug"]: _accent_name(a["slug"], a["name"]) for a in _accents(lang)}
    time.sleep(PAUSE)
    out: List[Dict[str, Any]] = []
    taken: set = set()
    for g in ("female", "male"):
        pool: List[Dict[str, Any]] = []
        for cat in ("professional", "high_quality"):
            try:
                pool = [v for v in _shared(lang, g, None, cat) if acceptable(v)]
            except Exception as e:
                print(f"[Voice] library read failed ({lang}/{g}): {e}")
                pool = []
            time.sleep(PAUSE)
            if len(pool) >= OTHER_LANG_EACH:
                break
        pool.sort(key=lambda v: score(v, lang), reverse=True)
        # spread across the language's own regional accents: best of each
        # accent first, then the next best, until there are enough
        by: Dict[str, List[Dict[str, Any]]] = {}
        for v in pool:
            by.setdefault((v.get("accent") or "").lower(), []).append(v)
        picked: List[Dict[str, Any]] = []
        while len(picked) < OTHER_LANG_EACH and any(by.values()):
            for acc in list(by.keys()):
                if by[acc] and len(picked) < OTHER_LANG_EACH:
                    v = by[acc].pop(0)
                    if v["voice_id"] not in taken:
                        picked.append(v)
                        taken.add(v["voice_id"])
        for v in picked:
            slug = (v.get("accent") or "").lower()
            out.append(entry(v, lang, slug, names.get(slug, "") or _accent_name(slug, "")))
    return out


def build() -> bool:
    """Read the shared library and save a fresh list. Keeps the old list for
    any language that comes back empty."""
    global _building, _catalog, _last_fail
    with _lock:
        if _building:
            return False
        _building = True
    try:
        old = catalog()
        langs: Dict[str, List[Dict[str, Any]]] = {}
        for site, code in LANGS.items():
            try:
                got = _build_english() if site == "en" else _build_other(code)
                if site != "en" and not got and code == "fil":
                    got = _build_other("tl")
            except Exception as e:
                print(f"[Voice] building {site} voices failed: {e}")
                got = []
            langs[site] = got or list(old.get("langs", {}).get(site, []))
        total = sum(len(v) for v in langs.values())
        if total == 0:
            _last_fail = time.time()
            print("[Voice] the shared voice list came back empty; keeping the old list")
            return False
        new = {"built": time.time(), "langs": langs}
        with _lock:
            _catalog = new
            _write(CATALOG_FILE, new)
        women = sum(1 for vs in langs.values() for v in vs if v["gender"] == "female")
        men = sum(1 for vs in langs.values() for v in vs if v["gender"] == "male")
        print(f"[Voice] voice list ready: {total} voices ({women} women, {men} men) "
              f"in {sum(1 for v in langs.values() if v)} languages")
        return True
    except Exception as e:
        _last_fail = time.time()
        print(f"[Voice] building the voice list failed: {e}")
        return False
    finally:
        _building = False


def refresh_if_due() -> None:
    """Start a background build when the list is missing or a week old."""
    if not AUTOSTART or _building:
        return
    if not os.environ.get("ELEVENLABS_API_KEY", "").strip():
        return
    if time.time() - _last_fail < RETRY_AFTER_FAIL:
        return
    if time.time() - float(catalog().get("built") or 0) < REFRESH_EVERY:
        return
    threading.Thread(target=build, name="voice-library", daemon=True).start()


def offered(site_lang: str) -> List[Dict[str, Any]]:
    """Voices to offer for one site language, hidden and broken ones left
    out, grouped by accent (groups in alphabetical order, no accent ranked
    above another), women and men side by side in each group."""
    c = choices()
    vs = [v for v in catalog().get("langs", {}).get(site_lang, [])
          if v.get("id") not in c["hidden"] and v.get("id") not in c["broken"]]
    vs.sort(key=lambda v: ((v.get("group") or "").lower(),
                           {"female": 0, "male": 1}.get(v.get("gender", ""), 2), v.get("name", "")))
    return [{"id": v["id"], "label": v["label"], "gender": v["gender"], "group": v["group"]}
            for v in vs]


def add_to_account(voice_id: str) -> bool:
    """Only if the service will not speak with a library voice directly:
    save it to the account (library voices use no custom voice slots)."""
    v = find(voice_id)
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not v or not key:
        return False
    req = urllib.request.Request(
        f"{API}/v1/voices/add/{urllib.parse.quote(v['owner'])}/{urllib.parse.quote(voice_id)}",
        data=json.dumps({"new_name": f"InnerLight {v['name']} {v['accent']}"[:60]}).encode(),
        method="POST", headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20):
            return True
    except Exception as e:
        print(f"[Voice] could not save library voice {voice_id}: {e}")
        return False


def preview_audio(voice_id: str) -> Optional[bytes]:
    """The voice owner's own free sample, fetched by the server (the site's
    page rules allow sound only from the site itself)."""
    v = find(voice_id)
    url = (v or {}).get("preview") or ""
    host = urllib.parse.urlparse(url).hostname or ""
    if not url.startswith("https://") or not (host == "storage.googleapis.com"
                                               or host.endswith(".elevenlabs.io")):
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(url), timeout=20) as resp:
            data = resp.read(3_000_000)
            return data
    except Exception as e:
        print(f"[Voice] sample for {voice_id} could not be read: {e}")
        return None
