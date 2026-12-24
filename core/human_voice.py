"""
Human Voice (Text-to-Speech) for InnerLight.

The browser's built-in speech sounds robotic. This module produces genuinely
human-sounding audio on the server, then the browser just plays the audio file.

It is provider-flexible. If a voice-service API key is configured (environment
variable), it uses that service for a real human voice. If no key is set, or
the service fails, the endpoint returns "use_browser": true and the app falls
back to the BEST neural voice already on the person's machine (front end).

Supported providers (set ONE of these env vars with your key):
  ELEVENLABS_API_KEY   — ElevenLabs (most human; Eleven v4 speaks 90+ languages)
  OPENAI_API_KEY       — OpenAI TTS (very natural)

December 14, 2026 (founder report: choosing a voice kept the same voice, and
none sounded human): the Hume Octave service this module used first was
RETIRED by Hume on November 13, 2026, and every call returned "404 retired".
Because Hume was checked before ElevenLabs, the site never reached the
ElevenLabs key it already had, and every spoken line fell back to one device
voice. Hume is removed. A service that fails is now set aside for a while and
the next one is tried, and the voice list only offers voices from a service
that is actually working, so a choice always changes the voice you hear.

Nothing is hard-coded with a paid key. The app works without one (browser
voice), and sounds fully human the moment a working key is present.
"""

from __future__ import annotations

import os
import json
import threading
import time
import urllib.request
import urllib.error
from typing import Optional, Dict, Any, List

try:
    import voice_library as _library
except ImportError:  # imported as core.human_voice
    from core import voice_library as _library  # type: ignore


# ---------------------------------------------------------------------------
# Service health: a service that refuses (bad key, no credits, retired, too
# many requests) is set aside for a while so the next one is tried, and so the
# voice list never offers voices that cannot actually be heard.
# ---------------------------------------------------------------------------
_DOWN_FOR_SECONDS = 15 * 60
_down_until: Dict[str, float] = {}
_last_reason: Dict[str, str] = {}


def _mark_down(provider: str, reason: str) -> None:
    _down_until[provider] = time.time() + _DOWN_FOR_SECONDS
    _last_reason[provider] = reason
    print(f"[Voice] {provider} set aside for {_DOWN_FOR_SECONDS // 60} min: {reason}")


def _is_down(provider: str) -> bool:
    return time.time() < _down_until.get(provider, 0)


def _mark_up(provider: str) -> None:
    _down_until.pop(provider, None)


def _configured() -> List[str]:
    out = []
    if os.environ.get("ELEVENLABS_API_KEY", "").strip():
        out.append("elevenlabs")
    if os.environ.get("OPENAI_API_KEY", "").strip():
        out.append("openai")
    return out


def voice_provider() -> Optional[str]:
    """The first configured voice service that is not currently set aside."""
    for p in _configured():
        if not _is_down(p):
            return p
    return None


def provider_report() -> Dict[str, Any]:
    """Plain status of each configured service, for the founder's check."""
    return {p: {"working": not _is_down(p), "last_problem": _last_reason.get(p, "")}
            for p in _configured()}


# ---------------------------------------------------------------------------
# ElevenLabs
# ---------------------------------------------------------------------------
ELEVEN_VOICE = os.environ.get("ELEVENLABS_VOICE_ID", "EXAVITQu4vr4xnSDxMaL")  # "Sarah": soft, reassuring
# Eleven v4 Turbo: the newest ElevenLabs model built for live conversation
# (low delay), 90+ languages. Can be changed with ELEVENLABS_MODEL, e.g.
# "eleven_v4" (most expressive, slower, twice the cost).
ELEVEN_MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_v4_turbo")
ELEVEN_FALLBACK_MODEL = "eleven_flash_v2_5"
# Privacy for people in crisis: ElevenLabs keeps each spoken line (text and
# audio) in the account's history unless it is deleted. We delete it right
# after it is made, unless ELEVENLABS_KEEP_HISTORY=1.
ELEVEN_DELETE_HISTORY = os.environ.get("ELEVENLABS_KEEP_HISTORY", "") != "1"

# Site language code -> ElevenLabs language code. Tongan ("to") is not spoken
# by any ElevenLabs model, so it is left out on purpose: the site then stays
# silent in Tongan rather than speak the wrong language.
_ELEVEN_LANG = {"en": "en", "es": "es", "zh": "zh", "hi": "hi", "pa": "pa", "bn": "bn",
                "tl": "fil", "sw": "sw", "am": "am", "ha": "ha", "ru": "ru",
                "uk": "uk", "bs": "bs"}
# Dec 24, 2026: six of the nine new languages. Haitian Creole ("ht") and
# Yoruba ("yo") are left out on purpose for now, the same way as Tongan: the
# site then stays silent rather than risk speaking the wrong language.
_ELEVEN_LANG.update({"vi": "vi", "ar": "ar", "ko": "ko", "fr": "fr", "pt": "pt", "fa": "fa", "so": "so"})
# Languages the older fallback model (Flash v2.5) can speak.
_FLASH_LANGS = {"en", "es", "zh", "hi", "fil", "ru", "uk", "vi", "ar", "ko", "fr", "pt"}

# Warm, calm voices from the standard ElevenLabs set, offered if the account's
# own list cannot be read. Women and men, varied accents, never stereotyped.
CURATED_ELEVEN_VOICES = [
    {"id": "EXAVITQu4vr4xnSDxMaL", "label": "Sarah - soft, reassuring woman", "gender": "female"},
    {"id": "XrExE9yKIg1WjnnlVkGX", "label": "Matilda - friendly woman", "gender": "female"},
    {"id": "pFZP5JQG7iQjIQuC4Bku", "label": "Lily - warm woman (British)", "gender": "female"},
    {"id": "cgSgspJ2msm6clMCkdW9", "label": "Jessica - friendly woman", "gender": "female"},
    {"id": "nPczCjzI2devNBz1zQrb", "label": "Brian - deep, comforting man", "gender": "male"},
    {"id": "JBFqnCBsd6RMkjVDRZzb", "label": "George - warm man (British)", "gender": "male"},
    {"id": "iP95p4xoKVk53GoZ742B", "label": "Chris - easygoing man", "gender": "male"},
    {"id": "cjVigY5qzO86Huf0OWal", "label": "Eric - friendly man", "gender": "male"},
]

_WARM_WORDS = ("warm", "calm", "soft", "sooth", "gentle", "reassur", "comfort", "friendly",
               "kind", "smooth", "relax", "mellow", "caring", "natural", "conversational")
_HARSH_WORDS = ("intense", "aggressive", "shout", "excited", "energetic", "hyped", "raspy",
                "gravel", "authoritative", "villain", "dramatic", "spooky", "announcer", "news",
                "seductive", "sultry", "flirt", "sassy")

# Words worth showing next to a voice's name on a crisis site. Others the
# service uses ("sassy", "cute", "crisp", "classy"...) are left off the label.
_KIND_WORDS = ("warm", "calm", "soft", "soothing", "gentle", "reassuring", "comforting",
               "friendly", "kind", "smooth", "relaxed", "mellow", "caring", "natural",
               "conversational", "deep", "clear", "professional", "mature", "casual")

_eleven_voice_cache: Optional[List[Dict[str, Any]]] = None
_eleven_voice_cache_at = 0.0


def _eleven_get(path: str) -> Dict[str, Any]:
    req = urllib.request.Request("https://api.elevenlabs.io" + path,
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _warmth(v: Dict[str, Any]) -> int:
    labels = v.get("labels") or {}
    text = " ".join(str(x) for x in [v.get("description", ""), *labels.values()]).lower()
    score = sum(3 for w in _WARM_WORDS if w in text) - sum(4 for w in _HARSH_WORDS if w in text)
    if (v.get("category") or "") in ("premade", "professional", "cloned"):
        score += 1
    return score


def _label(v: Dict[str, Any]) -> str:
    labels = v.get("labels") or {}
    gender = (labels.get("gender") or "").lower()
    who = {"female": "woman", "male": "man"}.get(gender, "voice")
    desc = (labels.get("description") or labels.get("descriptive") or "").strip().lower()
    if desc not in _KIND_WORDS:
        desc = ""
    accent = (labels.get("accent") or "").strip()
    name = (v.get("name") or "Voice").split(" - ")[0].strip()
    bits = name + " - " + ((desc + " ") if desc and desc not in ("young", "old", "middle aged") else "") + who
    if accent and accent.lower() not in ("american", "us", "en-us"):
        bits += f" ({accent.title()})"
    return bits


def _fetch_eleven_voices() -> List[Dict[str, Any]]:
    """The account's own voices, warmest first, up to 5 women and 5 men."""
    global _eleven_voice_cache, _eleven_voice_cache_at
    if _eleven_voice_cache is not None and time.time() - _eleven_voice_cache_at < 3600:
        return _eleven_voice_cache
    data = _eleven_get("/v1/voices")
    voices = [v for v in data.get("voices", []) if v.get("voice_id")]
    voices.sort(key=_warmth, reverse=True)
    picked, per = [], {"female": 0, "male": 0, "": 0}
    for v in voices:
        g = ((v.get("labels") or {}).get("gender") or "").lower()
        g = g if g in ("female", "male") else ""
        if per[g] >= (5 if g else 2):
            continue
        per[g] += 1
        picked.append({"id": v["voice_id"], "label": _label(v), "gender": g})
    # women first then men, each already warmest first
    picked.sort(key=lambda x: {"female": 0, "male": 1}.get(x["gender"], 2))
    _eleven_voice_cache, _eleven_voice_cache_at = picked, time.time()
    return picked


def _eleven_tts(text: str, voice_id: str, model: str, lang_code: Optional[str]) -> Dict[str, Any]:
    import base64
    key = os.environ["ELEVENLABS_API_KEY"]
    payload: Dict[str, Any] = {
        "text": text,
        "model_id": model,
        # a little below the middle lets the voice sound alive and caring
        # rather than flat; similarity keeps it the same person every line.
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.75},
    }
    if lang_code:
        payload["language_code"] = lang_code
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        data=json.dumps(payload).encode(), method="POST",
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        audio = resp.read()
        hist = resp.headers.get("history-item-id") or ""
    if ELEVEN_DELETE_HISTORY:
        if hist:
            _forget_queue(hist)
        else:
            print("[Voice] the voice service sent no history id, so this line cannot be erased")
    return {"audio_b64": base64.b64encode(audio).decode(), "mime": "audio/mpeg",
            "provider": "elevenlabs", "model": model}


# Erasing each spoken line (privacy).
# The service sends the audio back BEFORE it has saved the line to the
# account's history, so a delete sent at once is answered "not found" (404)
# even though the line is about to be kept. A 404 therefore means "not there
# yet", never "erased". So each line's history id goes into a small waiting
# list kept on the server's lasting disk (only the id and times, never the
# words), and a quiet helper keeps trying: after 3 s, 10 s, 30 s, 90 s, 5 min,
# then every 15 min for up to a day. After a delete is accepted it asks for
# the line again, and only when the service no longer has it is the id
# crossed off. Because the list is on disk, a restart of the site does not
# lose a line that still has to be erased.
_FORGET_WAITS = (3, 10, 30, 90, 300, 900)
_FORGET_GIVE_UP = 24 * 3600
_FORGET_AUTOSTART = True
_FORGET_FILE = os.path.join(
    os.environ.get("VOICE_DATA_DIR") or ("/var/data" if os.path.isdir("/var/data") else "/tmp"),
    "voice_erase_pending.json")
_forget_lock = threading.Lock()
_forget_pending: Optional[Dict[str, Dict[str, float]]] = None
_forget_thread: Optional[threading.Thread] = None


def _forget_load() -> Dict[str, Dict[str, float]]:
    global _forget_pending
    if _forget_pending is None:
        try:
            with open(_FORGET_FILE) as f:
                data = json.load(f)
            _forget_pending = {str(k): dict(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except Exception:
            _forget_pending = {}
    return _forget_pending


def _forget_save() -> None:
    try:
        tmp = _FORGET_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(_forget_pending or {}, f)
        os.replace(tmp, _FORGET_FILE)
    except Exception as e:
        print(f"[Voice] could not save the erase list ({type(e).__name__})")


def _forget_queue(history_item_id: str) -> None:
    now = time.time()
    with _forget_lock:
        _forget_load()[history_item_id] = {"since": now, "tries": 0, "next": now + _FORGET_WAITS[0]}
        _forget_save()
    if _FORGET_AUTOSTART:
        _forget_start()


def _forget_try(history_item_id: str) -> str:
    """One try. Returns 'gone', 'wait' (try again later) or 'stop'."""
    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not key:
        return "wait"
    url = f"https://api.elevenlabs.io/v1/history/{history_item_id}"
    try:
        urllib.request.urlopen(urllib.request.Request(
            url, method="DELETE", headers={"xi-api-key": key}), timeout=15).read()
    except urllib.error.HTTPError as e:
        if e.code in (404, 409, 425, 429) or e.code >= 500:
            return "wait"  # not saved yet, busy, or a passing problem
        print(f"[Voice] erasing a spoken line was refused (HTTP {e.code}); "
              "the voice key may not be allowed to change history")
        return "stop"
    except Exception:
        return "wait"
    # Accepted. Make sure it is really gone before crossing it off.
    try:
        urllib.request.urlopen(urllib.request.Request(
            url, method="GET", headers={"xi-api-key": key}), timeout=15).read()
        return "wait"  # still there: delete again later
    except urllib.error.HTTPError as e:
        return "wait" if e.code >= 500 or e.code == 429 else "gone"
    except Exception:
        return "gone"  # the delete was accepted; a network hiccup on the check


def _forget_run_due(now: Optional[float] = None) -> None:
    """Try every line whose turn has come. Safe to call at any time."""
    now = time.time() if now is None else now
    with _forget_lock:
        due = [k for k, v in _forget_load().items() if v.get("next", 0) <= now]
    for hid in due:
        result = _forget_try(hid)
        with _forget_lock:
            item = _forget_load().get(hid)
            if item is None:
                continue
            if result == "gone":
                del _forget_pending[hid]
            elif result == "stop" or now - item.get("since", now) > _FORGET_GIVE_UP:
                print("[Voice] a spoken line could not be erased from the voice history")
                del _forget_pending[hid]
            else:
                item["tries"] = item.get("tries", 0) + 1
                step = _FORGET_WAITS[min(int(item["tries"]), len(_FORGET_WAITS) - 1)]
                item["next"] = now + step
            _forget_save()


def _forget_loop() -> None:
    while True:
        time.sleep(1)
        try:
            _forget_run_due()
        except Exception as e:  # never let the helper die
            print(f"[Voice] erase helper problem ({type(e).__name__})")


def _forget_start() -> None:
    global _forget_thread
    with _forget_lock:
        if _forget_thread is not None and _forget_thread.is_alive():
            return
        _forget_thread = threading.Thread(target=_forget_loop, daemon=True, name="voice-erase")
        _forget_thread.start()


def _eleven_forget(history_item_id: str, waits=None) -> bool:
    """Erase one line now, waiting between tries (used by tests and tools)."""
    for wait in (_FORGET_WAITS if waits is None else waits):
        time.sleep(wait)
        result = _forget_try(history_item_id)
        if result == "gone":
            return True
        if result == "stop":
            return False
    return False


# After a restart, pick up any lines still waiting to be erased.
if os.environ.get("ELEVENLABS_API_KEY") and _forget_load():
    _forget_start()


def _elevenlabs(text: str, voice_id: str = "", lang: str = "en") -> Dict[str, Any]:
    site_lang = (lang or "en")[:2].lower()
    code = _ELEVEN_LANG.get(site_lang)
    if not code:
        return {"use_browser": True, "reason": f"language_not_spoken_by_service:{site_lang}"}
    vid = voice_id or ELEVEN_VOICE
    # Each try: (model, language hint, voice). Later tries only run when an
    # earlier one is refused as a bad request (e.g. a model or voice the plan
    # does not include), never when the key itself is refused.
    tries = [(ELEVEN_MODEL, code, vid), (ELEVEN_MODEL, None, vid)]
    if vid != ELEVEN_VOICE:
        tries.append((ELEVEN_MODEL, code, ELEVEN_VOICE))
    if code in _FLASH_LANGS:
        tries.append((ELEVEN_FALLBACK_MODEL, code, vid))
    last = None
    lib = _library.find(vid) if vid != ELEVEN_VOICE else None
    saved = False
    for model, lc, v in tries:
        try:
            out = _eleven_tts(text, v, model, lc)
            if lib and v != vid:
                # the chosen library voice could not speak; the default spoke
                _library.mark_broken(vid, "the service would not speak with this voice")
            return out
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 422):
                body = _detail(e)
                # A refused key can come back as 400 (for example, the key's ID
                # saved in place of the key itself). Retrying cannot help.
                if "authentication" in body or "api_key" in body:
                    raise _KeyRefused(body)
                # A library voice the service will not use directly: save it
                # to the account once (no custom voice slot used), try again.
                if lib and v == vid and not saved and "voice" in body.lower():
                    saved = True
                    if _library.add_to_account(vid):
                        try:
                            return _eleven_tts(text, v, model, lc)
                        except urllib.error.HTTPError:
                            pass
                last = urllib.error.HTTPError(e.url, e.code, e.msg, e.hdrs, None)
                last.read = lambda b=body.encode(): b  # keep the reason readable
                continue
            raise
    raise last  # type: ignore[misc]


class _KeyRefused(Exception):
    """The voice service refused the key itself."""


# ---------------------------------------------------------------------------
# OpenAI (unchanged choice set)
# ---------------------------------------------------------------------------
OPENAI_VOICE = os.environ.get("OPENAI_TTS_VOICE", "shimmer")  # warm, soft
OPENAI_VOICES = [
    {"id": "shimmer", "label": "Shimmer - warm woman", "gender": "female"},
    {"id": "nova",    "label": "Nova - bright woman",  "gender": "female"},
    {"id": "alloy",   "label": "Alloy - neutral voice", "gender": ""},
    {"id": "echo",    "label": "Echo - calm man",      "gender": "male"},
    {"id": "onyx",    "label": "Onyx - deep man",      "gender": "male"},
    {"id": "fable",   "label": "Fable - man (British)", "gender": "male"},
]


def _openai(text: str, voice_id: str = "", lang: str = "en") -> Dict[str, Any]:
    import base64
    key = os.environ["OPENAI_API_KEY"]
    url = "https://api.openai.com/v1/audio/speech"
    body = json.dumps({"model": "tts-1", "voice": voice_id or OPENAI_VOICE, "input": text}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=20) as resp:
        audio = resp.read()
    return {"audio_b64": base64.b64encode(audio).decode(), "mime": "audio/mpeg",
            "provider": "openai"}


_SPEAKERS = {"elevenlabs": _elevenlabs, "openai": _openai}


# ---------------------------------------------------------------------------
# Public functions used by the app
# ---------------------------------------------------------------------------
def _with_groups(voices: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The account's own voices, each placed in its accent's group."""
    out = []
    for v in voices:
        label = v.get("label", "")
        group = "British" if "(British)" in label else (
            label[label.rfind("(") + 1:-1] if label.endswith(")") and "(" in label else "American")
        out.append({**v, "label": label.split(" (")[0] if label.endswith(")") else label,
                    "group": group})
    return out


def _merge(own: List[Dict[str, Any]], lib: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen, out = set(), []
    for v in lib + own:
        if v["id"] in seen:
            continue
        seen.add(v["id"])
        out.append(v)
    out.sort(key=lambda v: ((v.get("group") or "").lower(),
                            {"female": 0, "male": 1}.get(v.get("gender", ""), 2)))
    return out


def list_voices(lang: str = "en") -> Dict[str, Any]:
    """Voices the person can choose from, ONLY from a service that is working
    right now, so every choice shown really changes the voice heard.

    December 15, 2026: each site language now has its own voices from many
    backgrounds and accents, women and men in equal number (voice_library).
    Tongan has none, because no voice service speaks it yet: the device voice
    is used there."""
    site = (lang or "en")[:2].lower()
    for provider in _configured():
        if _is_down(provider):
            continue
        if provider == "elevenlabs":
            if site not in _ELEVEN_LANG:
                return {"provider": "elevenlabs", "voices": []}
            try:
                _library.refresh_if_due()
                lib = _library.offered(site)
            except Exception as e:
                print(f"[Voice] could not read the voice list: {e}")
                lib = []
            own: List[Dict[str, Any]] = []
            if site == "en" or not lib:
                try:
                    own = _with_groups(_fetch_eleven_voices())
                    _mark_up("elevenlabs")
                except urllib.error.HTTPError as e:
                    detail = _detail(e)
                    # A key made only for speaking (no permission to read the
                    # voice list) still speaks: offer the standard warm voices.
                    if not (e.code == 401 and "permission" in detail.lower()):
                        _mark_down("elevenlabs", f"http_{e.code}: {detail}")
                        continue
                    own = _with_groups(CURATED_ELEVEN_VOICES)
                except Exception as e:
                    print(f"[Voice] could not list ElevenLabs voices: {e}")
                    own = _with_groups(CURATED_ELEVEN_VOICES)
            return {"provider": "elevenlabs", "voices": _merge(own, lib) if lib else own}
        if provider == "openai":
            return {"provider": "openai", "voices": OPENAI_VOICES}
    return {"provider": None, "voices": []}


def _detail(e: urllib.error.HTTPError) -> str:
    try:
        return e.read().decode()[:300]
    except Exception:
        return ""


def synthesize(text: str, voice_id: str = "", lang: str = "en") -> Dict[str, Any]:
    """
    Return {"audio_b64": <mp3 base64>, "provider": ...} when a real voice
    service works, or {"use_browser": True, "reason": ...} so the browser uses
    the best voice on the person's own device. voice_id picks the voice; lang
    is the site language so the voice speaks the person's language.
    """
    text = (text or "").strip()
    if not text:
        return {"use_browser": True, "reason": "empty"}
    reason = "no_voice_service_configured"
    for provider in _configured():
        if _is_down(provider):
            reason = f"{provider}_set_aside: {_last_reason.get(provider, '')}"
            continue
        # a voice id from one service means nothing to another
        vid = voice_id if (provider == "elevenlabs" and voice_id not in _OPENAI_IDS) or \
            (provider == "openai" and voice_id in _OPENAI_IDS) else ""
        try:
            out = _SPEAKERS[provider](text, vid, lang)
            if out.get("audio_b64"):
                _mark_up(provider)
            return out
        except urllib.error.HTTPError as e:
            reason = f"{provider}_http_{e.code}: {_detail(e)}"
            # key refused, no credits, retired, or too many requests:
            # set this service aside and try the next one.
            if e.code in (401, 402, 403, 404, 410, 429) or e.code >= 500:
                _mark_down(provider, reason)
                continue
            print(f"[Voice] {reason}")
            return {"use_browser": True, "reason": reason}
        except _KeyRefused as e:
            reason = f"{provider}_key_refused: {e}"
            _mark_down(provider, reason)
            continue
        except Exception as e:
            reason = f"{provider}_error: {e}"
            _mark_down(provider, reason)
            continue
    return {"use_browser": True, "reason": reason}


_OPENAI_IDS = {v["id"] for v in OPENAI_VOICES}


if __name__ == "__main__":
    print("Voice provider configured:", voice_provider() or "none (browser fallback)")
    r = synthesize("I am here with you. You are not alone.")
    print("Result keys:", list(r.keys()))
    print(r.get("reason", "audio generated"))
