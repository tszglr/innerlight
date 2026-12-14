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
# Languages the older fallback model (Flash v2.5) can speak.
_FLASH_LANGS = {"en", "es", "zh", "hi", "fil", "ru", "uk"}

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
                "seductive", "sultry", "flirt")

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
    if ELEVEN_DELETE_HISTORY and hist:
        threading.Thread(target=_eleven_forget, args=(hist,), daemon=True).start()
    return {"audio_b64": base64.b64encode(audio).decode(), "mime": "audio/mpeg",
            "provider": "elevenlabs", "model": model}


def _eleven_forget(history_item_id: str) -> None:
    """Delete the spoken line from the ElevenLabs history (privacy)."""
    try:
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/history/{history_item_id}", method="DELETE",
            headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]})
        urllib.request.urlopen(req, timeout=15).read()
    except Exception as e:  # best effort; never affects the person
        print(f"[Voice] could not clear ElevenLabs history item: {e}")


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
    for model, lc, v in tries:
        try:
            return _eleven_tts(text, v, model, lc)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 422):
                last = e
                continue
            raise
    raise last  # type: ignore[misc]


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
def list_voices(lang: str = "en") -> Dict[str, Any]:
    """Voices the person can choose from, ONLY from a service that is working
    right now, so every choice shown really changes the voice heard. Both
    services speak every supported language with the same voices."""
    for provider in _configured():
        if _is_down(provider):
            continue
        if provider == "elevenlabs":
            try:
                live = _fetch_eleven_voices()
                _mark_up("elevenlabs")
                if live:
                    return {"provider": "elevenlabs", "voices": live}
            except urllib.error.HTTPError as e:
                detail = _detail(e)
                # A key made only for speaking (no permission to read the voice
                # list) still speaks: offer the standard warm voices instead.
                if e.code == 401 and "permission" in detail.lower():
                    return {"provider": "elevenlabs", "voices": CURATED_ELEVEN_VOICES}
                _mark_down("elevenlabs", f"http_{e.code}: {detail}")
                continue
            except Exception as e:
                print(f"[Voice] could not list ElevenLabs voices: {e}")
            return {"provider": "elevenlabs", "voices": CURATED_ELEVEN_VOICES}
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
