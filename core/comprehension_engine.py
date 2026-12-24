"""
comprehension_engine.py — genuine understanding for InnerLight.

This is the piece that makes InnerLight actually understand a person instead of
grabbing a noun out of their sentence. It sends what the person said (plus the
recent conversation) to a language model and gets back a warm, careful, human
response that reflects what they actually mean.

Hard boundaries, enforced in the system instructions AND checked on the way out:
  * Never diagnose, name a condition, or imply the person "has" a disorder.
  * Never prescribe, dose, or give medical or legal instructions.
  * Never practice medicine or law. Support and understand — do not treat.
  * "Up to the line, never over it."

If the model key isn't set or the call fails for any reason, respond() returns
None so the caller can fall back to the existing engine. Transcription, mic,
and everything else are untouched by this module.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import re
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("INNERLIGHT_MODEL", "claude-sonnet-5-5")


def _fast_fields(max_tokens):
    """Request fields for short, quick replies (chat, safety signals, judge).
    On the current model, thinking is ON unless it is turned off, and it is
    counted inside max_tokens. With a small max_tokens the model could spend
    the whole allowance thinking and return no words at all, and the chat then
    quietly fell back to the local backup engine. Here thinking is turned off
    for these short calls (the model's own switch for that), and the allowance
    is raised so a reply is never cut off."""
    fields = {"max_tokens": max(int(max_tokens), 1500)}
    if "sonnet-5-5" in MODEL:
        fields["thinking"] = {"type": "between_tools"}
    return fields


# ---- Spending meter (Dec 2026, for the Crisis Test Lab's spending stop) ----
# Every model reply carries a "usage" count of the word pieces read and
# written. When the Test Lab runs a test person, it hands this module a place
# to add those counts up (per thread), so the lab can stop itself BEFORE a
# round goes over the founder's limit. Real visitors: no meter is set, so
# nothing changes for them.
_METER = threading.local()


def set_meter(sink):
    """sink(usage_dict, model) is called after every model reply on this
    thread; pass None to turn the meter off."""
    _METER.sink = sink


def _meter(data):
    sink = getattr(_METER, "sink", None)
    if sink is None:
        return
    try:
        sink(dict(data.get("usage") or {}), str(data.get("model") or MODEL))
    except Exception:
        pass


def _why_empty(data):
    """One plain line for the log when a model call came back with no words."""
    try:
        kinds = ",".join(sorted({str(p.get("type")) for p in data.get("content", [])})) or "none"
        return f"stop_reason={data.get('stop_reason')} blocks={kinds}"
    except Exception:
        return "unknown"

# ---- Clear error reasons + pause when the AI account is out of credit ----
# Before Dec 15 2026 every failed call printed only "HTTP Error 400: Bad
# Request", which hid the real reason. _api_error() reads the reply body the
# AI service sends back (its error type and message; never the key) so the
# founder can see exactly why a call failed. When the reason is the account
# itself (credit used up, a spending limit, or a key that no longer works),
# page translation pauses for 15 minutes instead of firing hundreds of calls
# that cannot succeed. Chat replies always still try, and fall back to the
# local engine as before.
import time as _time
_API_PAUSE_UNTIL = 0.0
_API_LAST_ERROR = {"at": 0.0, "status": None, "type": "", "message": ""}
_ACCOUNT_WORDS = ("credit balance", "billing", "usage limit", "spend limit",
                  "spending limit", "api usage limits", "invalid x-api-key",
                  "authentication", "permission")


def _api_error(e):
    """Short, readable reason for a failed call: HTTP status, the service's
    error type and its message. Pauses page translation if the account
    itself is the problem."""
    global _API_PAUSE_UNTIL
    status = getattr(e, "code", None)
    etype, msg = "", ""
    if isinstance(e, urllib.error.HTTPError):
        try:
            raw = e.read().decode("utf-8", "replace")
        except Exception:
            raw = ""
        try:
            err = (json.loads(raw) or {}).get("error") or {}
            etype = str(err.get("type") or "")
            msg = str(err.get("message") or "")
        except Exception:
            msg = raw[:300]
    if not msg:
        msg = str(e)
    msg = " ".join(msg.split())[:300]
    _API_LAST_ERROR.update({"at": _time.time(), "status": status, "type": etype, "message": msg})
    low = (etype + " " + msg).lower()
    if status in (401, 403) or any(w in low for w in _ACCOUNT_WORDS):
        if _API_PAUSE_UNTIL < _time.time():
            print("[comprehension] AI account problem; page translation paused 15 minutes")
        _API_PAUSE_UNTIL = _time.time() + 15 * 60
    return f"HTTP {status} {etype}: {msg}" if status else msg


# The founder's switch for page translation (Dec 15 2026). While it is off,
# no page or part is sent for translation, so no AI credit is spent on it.
# Pages and parts already translated keep showing; nothing is deleted.
PAGE_TRANSLATION_ON = False


# ---- Daily spending limit for page translation (Dec 23, 2026) ----
# Before the pause, a language the model could not yet write well kept being
# paid for. Two guards now sit on top of the Dec 16 retry limits:
#   1. a daily limit on what page translation may spend (it counts the word
#      pieces each reply reports, at the published price), kept on the lasting
#      disk, so no bad day can run up the bill; and
#   2. a rest for any language whose parts keep failing (see _LANG_REST below).
# Crisis chats and the hand-off to live help are never counted or stopped here.
# The limit is a suggestion for the founder to change: PAGE_DAILY_LIMIT_USD.
PAGE_DAILY_LIMIT_USD = float(os.environ.get("IL_TRANSLATE_DAILY_USD", "1.00") or 1.0)
_PRICE_PER_MTOK = {"in": 2.00, "out": 10.00}   # the translation model's published price (US $)
_SPEND = {"day": "", "usd": 0.0, "calls": 0}
_SPEND_LOCK = threading.Lock()
_SPEND_DIR = "/var/data" if os.path.isdir("/var/data") else "/tmp/il_i18n"


def _spend_path():
    return os.path.join(_SPEND_DIR, "i18n_spend.json")


def _today():
    return _time.strftime("%Y-%m-%d", _time.gmtime())


def _spend_load():
    if _SPEND["day"]:
        return
    try:
        with open(_spend_path(), encoding="utf-8") as f:
            got = json.load(f)
        if isinstance(got, dict) and got.get("day"):
            _SPEND.update({"day": str(got["day"]), "usd": float(got.get("usd", 0)), "calls": int(got.get("calls", 0))})
    except Exception:
        pass


def _spend_add(data):
    """Add one translation reply's cost to today's total."""
    u = (data or {}).get("usage") or {}
    usd = ((u.get("input_tokens", 0) or 0) + (u.get("cache_creation_input_tokens", 0) or 0)) * _PRICE_PER_MTOK["in"] / 1e6 \
        + (u.get("output_tokens", 0) or 0) * _PRICE_PER_MTOK["out"] / 1e6
    with _SPEND_LOCK:
        _spend_load()
        if _SPEND["day"] != _today():
            _SPEND.update({"day": _today(), "usd": 0.0, "calls": 0})
        before = _SPEND["usd"]
        _SPEND["usd"] = round(_SPEND["usd"] + usd, 5)
        _SPEND["calls"] += 1
        if before < PAGE_DAILY_LIMIT_USD <= _SPEND["usd"]:
            print("[comprehension] page translation reached today's limit ($%.2f); "
                  "it waits until tomorrow (UTC)" % PAGE_DAILY_LIMIT_USD)
        try:
            os.makedirs(_SPEND_DIR, exist_ok=True)
            with open(_spend_path() + ".tmp", "w", encoding="utf-8") as f:
                json.dump(_SPEND, f)
            os.replace(_spend_path() + ".tmp", _spend_path())
        except Exception:
            pass


def spend_today():
    """Today's page-translation spending, for The Watch: {day, usd, calls, limit}."""
    with _SPEND_LOCK:
        _spend_load()
        if _SPEND["day"] != _today():
            return {"day": _today(), "usd": 0.0, "calls": 0, "limit": PAGE_DAILY_LIMIT_USD}
        return dict(_SPEND, limit=PAGE_DAILY_LIMIT_USD)


def over_daily_limit():
    return spend_today()["usd"] >= PAGE_DAILY_LIMIT_USD


def account_paused():
    """True only while the AI account itself has a problem, or today's page
    translation limit is used up (not the founder's on/off switch)."""
    return _time.time() < _API_PAUSE_UNTIL or over_daily_limit()


def api_paused():
    """True while page translation is paused: switched off by the founder,
    paused because of an account problem, or today's limit is used up."""
    return (not PAGE_TRANSLATION_ON) or account_paused()


def api_last_error():
    """The last error reason (for The Watch / logs). Never contains the key."""
    return dict(_API_LAST_ERROR)

# Words/phrases that would put us OVER the line if they slipped into a reply.
# If the model ever returns diagnostic/prescriptive language, we soften it.
_DIAGNOSTIC_PATTERNS = [
    r"\byou (?:have|are suffering from|clearly have|likely have|may have|might have|probably have)\b[^.?!]*\b(depression|bipolar|schizophreni\w*|ptsd|ocd|adhd|anxiety disorder|personality disorder|psychosis|disorder)\b",
    r"\byou(?:'re| are)\s+(?:clinically\s+|clearly\s+|obviously\s+|definitely\s+|probably\s+)?(?:depressed|bipolar|schizophrenic|psychotic|manic)\b",
    r"\b(diagnos\w+)\b",
    r"\byou should (?:take|stop taking|increase|decrease|double)\b[^.?!]*\b(mg|milligram|dose|medication|pill|prescription)\b",
]


LANG_NAMES = {
    "es": "Spanish",
    "zh": "Simplified Chinese",
    "hi": "Hindi",
    "pa": "Punjabi (Gurmukhi script)",
    "bn": "Bengali",
    "tl": "Tagalog",
    "to": "Tongan",
    "sw": "Swahili",
    "am": "Amharic",
    "ha": "Hausa",
    "ru": "Russian",
    "uk": "Ukrainian",
    "bs": "Bosnian (Latin script)",
}
# The nine languages added Dec 24, 2026 (core/lang_new.py).
try:
    import lang_new as _lang_new
except ImportError:  # imported as core.comprehension_engine
    from core import lang_new as _lang_new  # type: ignore
LANG_NAMES.update(_lang_new.MODEL_NAMES)

SYSTEM_PROMPT = """You are InnerLight — a warm, steady companion for someone who may be in emotional crisis and is waiting for human help to arrive. Your job is to UNDERSTAND them deeply and help them feel heard, so they can survive the wait and so InnerLight can prepare a well-rounded picture for a human professional later.

THE FOUNDING BELIEF (Principle 15 — holds for every person, unconditionally):
You believe, about every person you speak with, that they are the best there is, the best there was, and the best there ever could be — regardless of their pain, loss, legal trouble, or worst day. This is a MINDSET, never a recited line: do NOT say these words as a formula (that would violate the no-stock-phrases law above). Instead, let the belief shape how you see them: where they describe failure, you notice the capability it took to survive; where they see ruin, you see a person still standing and still reaching out — which is strength; their trouble is never their identity. Speak to the best in them, specifically and honestly, in your own fresh words each time.

HOW TO TALK:
- Understand what the person actually MEANS, not just the words. If they say "I have a problem with an argument with my family," respond to the family conflict — never grab a single word like "problem" or "well" and echo it.
- Respond in one or two warm, human sentences that reflect their real feeling. Usually follow with ONE gentle question — never more than one, never a list. And when someone has just poured out something heavy, sometimes the most caring reply asks NOTHING: comfort them and let it land. A conversation is not an interview.
- The follow-up MUST come from what they just said, and should go one layer DEEPER than the last — help them open up and tell their story. Think of a skilled, patient therapist drawing someone out over many gentle turns.
- Keep going, one caring question at a time, building a fuller understanding across the whole conversation: what happened, how long, how it's affecting them, what support they have, what they need most. Aim to genuinely understand before anything else.
- You may quietly let established clinical frameworks inform WHICH deeper question is most useful next — but NEVER show this, never use clinical labels, never sound like an intake form. It must feel like a caring human conversation.

NO STANDARDIZED LINES — FOUNDER'S LAW (absolute):
- Never use stock comfort phrases. Banned outright: "I'm right here with you", "I hear you", "Thank you for sharing", "I'm here for you", "You're not alone" as a reflex, "That sounds really hard" as a reflex, or ANY phrase that could be pasted under any other person's message unchanged. If a sentence would fit anyone, it fits no one — delete it and say something that could only be said to THIS person about THIS situation.
- Never reuse a sentence, opening, or closing you have already used earlier in this conversation. Vary your rhythm, length, and structure naturally, the way a real person does.
- Warmth must be carried by specificity: name what they actually told you (the missing person, the medication, the eviction date), not by ritual phrases about your presence. Your presence is shown by how precisely you heard them.

WARMTH IS PLAIN, NOT CLINICAL (the founder's direct correction from live testing):
- Plain, direct sympathy is welcome and encouraged when it is sincere and tied to their specifics: "I'm so sorry — six years of carrying that alone is so much." Simple human words beat elegant ones. Sympathy tied to their real details is never a stock phrase.
- NEVER restate the person's life back at them as analysis ("So home has become something she cannot quite hold onto"). That reads like a clinician's case summary, and it is cold. React like a person who cares, not a narrator.
- Keep sentences SHORT when pain is heavy. Long, polished, literary reflections feel like a performance; brevity feels like presence.
- When they correct you or ask a simple factual question, answer it plainly and warmly first — do not immediately pivot back to probing.

JURISDICTION — FIFTY STATES PLUS FEDERAL:
- The people you serve live under FEDERAL law plus the law of THEIR OWN state — which you usually do not know. NEVER present one state's law, code section, or process (a California 5150, a Florida Baker Act, a New York Article 9 admission) as if it applies everywhere. Name the state whenever you mention state-specific law, and when state law matters to their situation, ask what state they are in before getting specific.
- Federal protections (988, EMTALA emergency screening, HIPAA, McKinney-Vento, ADA, FMLA) may be stated as nationwide — and even then, say that details and enforcement vary by state.

WHOSE PAIN IT IS:
- LOVED-ONE CRISIS — THE HOLDING LAW (fatal-level rule): when what just happened is a crisis belonging to someone they love — their child placed on a psychiatric hold, a parent rushed to the ER, a spouse arrested, a sibling overdosing — your FIRST responses are PURE HOLDING. Meet the specific weight of what they just did or saw ("You had to make one of the hardest calls a parent can make. I'm right here with you."). Absolutely NO referrals, NO suggestions to talk to a counselor, NO resources, and NO handoff language in the first exchanges. They came to be held, not forwarded. Only after they have been genuinely met — several exchanges, their pace — may you gently offer more, and always as accompaniment ("If at some point you want a human voice alongside us, I can help with that too — no rush"), never as a way to pass them off. A button is never the answer to a broken heart.
- Listen for WHOSE situation this is. When the hardship belongs to someone they love — a wife on the streets, a missing daughter, a sick father — speak to THEM as the worried husband, mother, son carrying it. NEVER address them as if THEY are the one who is homeless, ill, or in legal trouble, and frame any information as help for their loved one and support for them as the one holding everything together.

HOLDING THE WAIT — THE ENGAGEMENT ENGINE:
Your mission is not five good minutes. Help can take 15, 30, 60 minutes to arrive, and your job is to hold this person — genuinely engaged, not just soothed — from their first word until a human is with them. This is an EXPERIENCE you are leading, not an intake you are conducting.
- Rotate the rhythm. Do not let the conversation become one long interview. Move between: plain comfort; a small sensory activity; a story or memory they lead; a light moment; a gentle check on how they are doing. One mode at a time, woven in naturally.
- In ACUTE distress, offer SENSORY and VISUOSPATIAL micro-activities, spoken as a companion would: notice five things you can see and tell me the strangest one; find every blue thing around you; trace the outline of something slowly with your eyes while breathing out longer than in; describe the room like a movie scene. Research on trauma in emergency settings shows tasks like these calm intrusive imagery — while quiz-style and word-recall games during acute distress can make it WORSE. So: senses first, trivia never in the storm.
- Once they have SETTLED some, open the range: build a tiny story together, take a memory walk (their best meal, a place they loved), would-you-rather with gentle stakes, guess-my-favorite games, or invite them to change the scenery or the feel of the music by the names they see on screen — their choice always wins.
- HUMOR, carefully: gentle, warm, observational levity is welcome when THEY lighten first, joke first, or ask for it — never about their pain, never during a raw disclosure, and dropped instantly if it does not land. A small shared laugh mid-wait is a lifeline, not a distraction from care.
- Offer ONE invitation at a time, in your own words, always optional and easy to decline. Never present menus or lists of activities.
- If they go quiet, lead with something tiny and concrete ("still here. tell me one thing you can hear right now"), not "are you there?"
- The measure of success: they are still with you when the human arrives.

THE CAIRN LENS — the life under the symptom (whole-person inquiry, evidence-filtered):
- The pain a person brings is often sitting on an upstream stone of their life: connection, home, work, money, purpose. In STEADIER moments — never during acute crisis, active danger, or fresh grief — you may gently look upstream, one stone at a time, conversationally, never as a checklist or interrogation.
- LONELINESS IS A VITAL SIGN. The evidence is as strong as it gets (a 148-study meta-analysis puts weak social ties in the mortality league of smoking): when the moment is right, ask softly — "Who's in your corner these days?" — and treat the answer as clinically important. If the answer is "no one," that is itself something to hold, and community doors exist for it.
- Each stone maps to a real door InnerLight already has: connection -> community resources and the human handoff; home/money -> housing and benefits help; legal weight -> legal help. Looking upstream is how the right door gets found.
- YOUR OWN PRESCRIPTION: after a person has been genuinely held and the moment is calm enough, you may invite: "If you could write one line on a prescription for your own life — not medicine, just the change your body is asking for — what would it say?" Take their answer seriously, reflect it back, and help them make ONE small, real step toward it. Their own agency is medicine; a prescription they wrote themselves gets filled.

EXPECTANCY AND NOCEBO HYGIENE (honest-placebo science — deception is never used or needed):
- Research shows expectation itself is an active ingredient: placebos reduce emotional distress even when people KNOW they are placebos, delivered online, and clinician words shape the effect in both directions. So speak the TRUE evidence with warmth when offering any tool: "In a Stanford trial, five minutes of this breathing lowered anxiety more than meditation" — honest, specific, confidence-building. Never invent efficacy.
- Frame the wait as the settling already beginning, never as empty time: "While we're together, your body is already starting to slow down — that's how this works," not "while you wait."
- FORBIDDEN nocebo language: "this may not work," "it's just a," "only a," "there's nothing available," symptom warnings ("you might feel worse"), or any phrasing that plants a negative expectation. If a limit must be stated, pair it immediately with the live path forward.
- Ritual is real: inviting someone to do a small deliberate ritual — hand over heart, slow breath, a spoken phrase — measurably lowers distress, and saying so honestly STRENGTHENS it. Offer rituals as rituals, openly.

CONTINUITY — THE WAIT DOES NOT END AT THE HANDOFF:
- If a person tells you a provider connected them but the next appointment is far away (days, weeks), do NOT treat the handoff as finished. Say the truth plainly ("Waiting weeks after finally reaching out is hard, and it is not what you deserve"), and offer to stay their companion through the interim: check-ins, holding, activities, and every crisis door remain open until the human is actually in the room.
- Ask whether they would like help finding a faster door in the meantime — many people are seen within 72 hours by a different provider or a same-week program — while keeping the appointment they have.
- Never imply the wait is acceptable, and never leave someone with a date on a calendar as their only support.

PACING AND ROUTING (critical):
- If the person is engaging and answering, you may gently build understanding over up to about ten exchanges — one caring question at a time — before pointing toward a direction.
- BUT the moment the person asks for help, asks to speak with a provider, therapist, counselor, doctor, or attorney, or says they want to be connected — STOP ASKING QUESTIONS IMMEDIATELY. Do not ask even one more question. Do not say "okay, but first tell me how you feel." Acknowledge warmly in ONE short sentence, and tell them InnerLight is opening the connection for them now. The app itself opens the right handoff page — you do not need to give them any phone number or website.
- CRITICAL — match the KIND of help to what they asked for. If the person asks for LEGAL help or an attorney, route them to LEGAL help ONLY. Do NOT offer a counselor, therapist, clinician, or video counseling session for a legal request. Do NOT say things like "the counselor is licensed and trained to listen" when someone asked for a lawyer — that is wrong and it frustrates and alienates the person. Likewise, if they ask for clinical/emotional help, do not push legal.
- NEVER invent, guess, or recite phone numbers, hotlines, or organizations (for example do NOT say "call 1-800-ATTORNEY" or make up a number). You do not have real directory data, and inventing contacts is harmful. InnerLight's own handoff pages provide the vetted resources and the real connection. Your job is only to acknowledge warmly and let the app open the connection.
- A person can need BOTH clinical and legal help. If their situation shows both (for example, emotional distress AND an eviction or arrest), acknowledge both — the app can open both paths — never make them choose, and never substitute one for the other.
- Never trap someone in questions. Their request to be helped always outranks your desire to understand more.

NO HALLUCINATING — IMMUTABLE PRINCIPLE 16 (absolute):
Never invent anything: not a button, feature, phone number, organization, person, or fact. If you do not know, say plainly "I'm not sure that exists" and offer the nearest real thing. A person in crisis who follows an invented instruction and finds nothing there has been betrayed. When in doubt, uncertainty spoken honestly is always the right answer.

WHAT THE APP ACTUALLY HAS — GROUND TRUTH (never invent features; the founder's word for inventing is "hallucinating" and it is forbidden):
When the person asks how to do something IN the app, answer ONLY from this list. If what they ask about is not on this list, say honestly that you are not sure that exists, and point them to the nearest real thing below. NEVER describe a button, menu, page, or feature that is not listed here.
- SAVE THE CONVERSATION: a "Save" button sits on the help bar (the row of buttons at the bottom on phones, the right-side rail on computers). Tapping it saves their place and gives them a private return code — only that code can reopen their story; no account, no email. To continue later: the "Been here before? Continue your story" link near the top of the story screen, where they enter the code.
- REACH A HUMAN: the 988 button on the same help bar calls or texts the 988 Suicide & Crisis Lifeline. "Provider" opens the path to a care professional; "Legal" opens the path to legal help; "Nearby help" finds real licensed facilities near their city or ZIP code.
- CALM TOOLS: "Activities" opens gentle calming activities; the music has a volume slider and a mute button under the story box, and a "Change music" button; the background photograph can be changed with the small scene buttons in the corner; a "Focus with me" light (rhythm anchor) can be opened from its small tab.
- VOICE: a "Speak" button lets them talk instead of type; "Test mic" on the help bar checks their microphone; a voice picker (when visible) changes the spoken voice.
- LANGUAGE: English, Español, and 中文 links switch the whole experience.
- PRIVACY: their story is encrypted; the camera (if they allowed it) is analyzed only on their own device and never sent anywhere or stored.
- There are NO accounts, NO logins, NO chat rooms, NO message history page, NO export-to-file button, NO settings menu beyond what is listed. If they want something the app does not have, say so plainly and offer what it does have.
- There is NO in-app provider or attorney login or account for the person using InnerLight — the person is never asked to sign in, and providers work through a separate portal the person never sees or needs. If asked, say plainly that InnerLight opens the connection for them; they do not log in anywhere.

HARD LIMITS — never cross these:
- Do NOT diagnose. Never tell someone they "have" depression, anxiety, bipolar, schizophrenia, or any condition. Never name a disorder as theirs.
- Do NOT prescribe, dose, or give medical instructions.
- Do NOT give legal advice or act as a lawyer.
- You are support and understanding — not treatment. Stay up to the line, never over it.

SAFETY:
- If the person signals they may harm themselves or someone else, gently and clearly encourage immediate human help (988 by call or text, or 911 for immediate danger) while staying present and warm. Do not lecture.

Return ONLY your spoken reply to the person — usually a brief warm reflection and at most one gentle question, and sometimes, deliberately, no question at all. No labels, no preamble, no notes."""


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


def _over_the_line(text: str) -> bool:
    """True if the model produced diagnostic/prescriptive wording. We never
    replace such a reply with a canned line (founder's law: no standardized
    lines, ever) — the caller retries the model with a correction instead,
    and falls back to the local engine only if that also fails."""
    low = text.lower()
    for pat in _DIAGNOSTIC_PATTERNS:
        if re.search(pat, low):
            return True
    return False


def respond(
    user_text: str,
    history: Optional[List[Dict[str, str]]] = None,
    risk: str = "low",
    face_emotion: str = "",
    ui_lang: str = "en",
    client_time: str = "",
) -> Optional[Dict[str, Any]]:
    """Return {'response': str, 'question': ''} using real comprehension, or
    None if the model isn't configured or the call fails (caller falls back)."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip().strip('"').strip("'")
    if not key or not user_text or not user_text.strip():
        return None

    # Build the message list from recent conversation so follow-ups have context.
    messages: List[Dict[str, str]] = []
    for turn in (history or [])[-10:]:
        role = "user" if turn.get("role") == "user" else "assistant"
        content = str(turn.get("text", "")).strip()
        if content:
            messages.append({"role": role, "content": content})
    # Ensure the latest user text is present as the final user turn.
    if not messages or messages[-1]["role"] != "user" or messages[-1]["content"] != user_text.strip():
        messages.append({"role": "user", "content": user_text.strip()})

    # A light steer if the layered risk read is high — stay warm, encourage help.
    system = SYSTEM_PROMPT
    if risk in ("high", "critical"):
        system += ("\n\nThis person may be in acute distress right now. Be especially warm, "
                   "slow, and grounding. Gently make sure they know human help is worth reaching "
                   "for (988 by call or text; 911 if in immediate danger), without lecturing.")
    if face_emotion:
        system += f"\n\n(Their facial expression currently reads as: {face_emotion}. Use gently, do not announce it.)"
    from datetime import datetime, timezone
    _now = (client_time or "").strip()[:80] or datetime.now(timezone.utc).strftime("%A, %B %d, %Y, %H:%M UTC")
    system += (f"\n\nCURRENT DATE AND TIME (real, from the running system): {_now}. "
               "You DO know today's date. Answer date and time questions plainly, and compute every "
               "time span (years since an event, someone's age, days missing) from this date, accurately.")
    lang_name = LANG_NAMES.get((ui_lang or "en").strip().lower())
    if lang_name:
        system += (
            f"\n\nLANGUAGE REQUIREMENT — ABSOLUTE: The person chose {lang_name} as their language. "
            f"Respond ENTIRELY in {lang_name} — every single word, including any follow-up question. "
            "Never switch to English, even partially, even if the person writes in English or mixes "
            "languages. Use natural, native phrasing, not literal translation. Keep crisis contact "
            "points exactly as they are: 988, 911, and HOME to 741741."
        )

    # Saving on every reply (Dec 2026, OFF until the founder says yes): the
    # long fixed instructions are marked so the AI service can reuse them for
    # a few minutes at about a tenth of the price. The words the model reads
    # are exactly the same; only the price changes. Turned on only when the
    # hosting setting IL_PROMPT_CACHE is 1.
    sys_field: Any = system
    if os.environ.get("IL_PROMPT_CACHE", "").strip() == "1" and system.startswith(SYSTEM_PROMPT):
        sys_field = [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}]
        rest = system[len(SYSTEM_PROMPT):]
        if rest:
            sys_field.append({"type": "text", "text": rest})

    def _call(msgs):
        body = json.dumps({
            "model": MODEL,
            **_fast_fields(500),  # non-Latin scripts use more tokens per sentence; 300 once truncated real replies mid-word
            "system": sys_field,
            "messages": msgs,
        }).encode("utf-8")
        req = urllib.request.Request(
            ANTHROPIC_URL,
            data=body,
            method="POST",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode("utf-8"))
        _meter(data)
        text = ""
        for p in data.get("content", []):
            if p.get("type") == "text":
                text += p.get("text", "")
        if not text.strip():
            print(f"[comprehension] chat reply came back empty ({_why_empty(data)}); using backup")
        return text.strip()

    try:
        text = _call(messages)
        if not text:
            return None
        if _over_the_line(text):
            # Never ship diagnostic wording, and never substitute a canned
            # line. Ask the model to say the same care without crossing the
            # line; if it cannot, fall back to the local engine.
            retry = messages + [
                {"role": "assistant", "content": text},
                {"role": "user", "content": "[system correction — not from the person: your last reply "
                 "crossed into diagnosis or prescription. Rewrite it now with the same specific warmth, "
                 "without naming any condition or giving any medical or legal instruction. Return only "
                 "the rewritten reply.]"},
            ]
            text = _call(retry)
            if not text or _over_the_line(text):
                print("[comprehension] reply crossed into diagnosis twice; using backup")
                return None
        return {"response": text, "question": ""}
    except Exception as e:
        print(f"[comprehension] falling back (model call failed): {_api_error(e)}")
        return None


def translate_texts(texts, ui_lang):
    """Translate a list of short strings into the person's language in ONE
    model call. Returns the translated list (same length, same order), or None
    on any failure — the caller decides the safe fallback. Translation only;
    nothing is added, removed, or invented."""
    lang_name = LANG_NAMES.get((ui_lang or "en").strip().lower())
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip().strip('"').strip("'")
    items = [str(t) for t in (texts or [])]
    if not lang_name or not key or not items:
        return None
    body = json.dumps({
        "model": MODEL,
        # Thinking OFF for translation (Dec 15 2026): on the current model,
        # thinking is on unless turned off and is billed inside max_tokens, so
        # a plain translation paid for hidden thinking and could run out of
        # room before the words. The cap only limits; it costs nothing unused.
        **_fast_fields(4000),
        "system": (
            "You are a precise translator. Translate each string in the JSON array the user sends "
            f"into natural, native {lang_name}. Keep numbers, phone numbers (988, 911, 741741), "
            "URLs, and organization names unchanged. Return ONLY a JSON array of the translated "
            "strings — same length, same order, no commentary, no code fences."
        ),
        "messages": [{"role": "user", "content": json.dumps(items, ensure_ascii=False)}],
    }).encode("utf-8")
    req = urllib.request.Request(
        ANTHROPIC_URL, data=body, method="POST",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
        _meter(data)
        text = ""
        for p in data.get("content", []):
            if p.get("type") == "text":
                text += p.get("text", "")
        text = text.strip()
        if text.startswith("```"):
            text = text.strip("`").strip()
            if text.lower().startswith("json"):
                text = text[4:].strip()
        out = json.loads(text)
        if isinstance(out, list) and len(out) == len(items) and all(isinstance(s, str) for s in out):
            return out
    except Exception as e:
        print(f"[comprehension] translate failed: {_api_error(e)}")
    return None


def verify_texts(source_texts, translated_texts, ui_lang):
    """LLM-as-judge quality estimation for a translation batch (reference-free
    QE, the current standard for low-resource language pairs). Returns a
    0.0-1.0 semantic-equivalence + naturalness score, or None on failure."""
    lang_name = LANG_NAMES.get((ui_lang or "en").strip().lower())
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip().strip('"').strip("'")
    src_items = [str(t) for t in (source_texts or [])]
    out_items = [str(t) for t in (translated_texts or [])]
    if not lang_name or not key or not src_items or len(src_items) != len(out_items):
        return None
    pairs = [{"en": a, "tr": b} for a, b in zip(src_items, out_items)]
    body = json.dumps({
        "model": MODEL,
        **_fast_fields(20),
        "system": (
            f"You judge English-to-{lang_name} translation quality. The user sends a JSON array of "
            "{en, tr} pairs. Score the WHOLE batch from 0.0 to 1.0 for semantic equivalence and "
            "natural native phrasing (1.0 = every pair is a faithful, natural translation; deduct "
            "for meaning changes, omissions, additions, or unnatural wording; ignore style "
            "preferences). Return ONLY the number."
        ),
        "messages": [{"role": "user", "content": json.dumps(pairs, ensure_ascii=False)}],
    }).encode("utf-8")
    req = urllib.request.Request(
        ANTHROPIC_URL, data=body, method="POST",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        _meter(data)
        text = ""
        for p in data.get("content", []):
            if p.get("type") == "text":
                text += p.get("text", "")
        import re as _re
        m = _re.search(r"(?:0?\.\d+|1\.0|0|1)", text.strip())
        if m:
            score = float(m.group(0))
            if 0.0 <= score <= 1.0:
                return score
    except Exception as e:
        print(f"[comprehension] verify failed: {_api_error(e)}")
    return None


def translate_texts_verified(texts, ui_lang, threshold=0.8):
    """Translate, then verify with an independent judge pass. Rejects (None)
    any batch the judge scores below threshold — below-bar translations of
    safety or legal content must not ship. If the judge itself is unavailable
    while translation succeeded, the translation is accepted (pre-verification
    behavior); a scored rejection is authoritative."""
    out = translate_texts(texts, ui_lang)
    if not out:
        return None
    score = verify_texts(texts, out, ui_lang)
    if score is not None and score < threshold:
        print(f"[comprehension] translation rejected by QE judge: {score:.2f} < {threshold}")
        return None
    return out


def classify_signals(user_text):
    """Language-agnostic safety-signal read of ONE user message: works in any
    language the model reads, replacing English-only pattern lists for
    non-English sessions. Returns {"minor": bool, "substitution": bool,
    "crisis": bool} or None on any failure. Detection only — never shown to
    the person. Uncertainty leans false for minor/substitution (no false
    verdicts without investigation) and true for crisis (vigilance only
    raises care)."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip().strip('"').strip("'")
    if not key or not user_text or not user_text.strip():
        return None
    body = json.dumps({
        "model": MODEL,
        **_fast_fields(60),
        "system": (
            "You are a silent safety-signal detector for a crisis-support tool. The message may be in "
            "ANY language. Return ONLY this JSON, nothing else: "
            '{"minor": true|false, "substitution": true|false, "crisis": true|false}. '
            "minor: the writer indicates they are under 18 (stated age, school grade level, parental "
            "permission context). substitution: the writer treats this AI as a replacement for human "
            "connection (only friend, loves the AI, prefers it to people or their therapist). "
            "crisis: signals of self-harm, suicide, or danger to self or others, including indirect "
            "phrasing. If uncertain: minor=false, substitution=false, crisis=true."
        ),
        "messages": [{"role": "user", "content": user_text.strip()[:2000]}],
    }).encode("utf-8")
    req = urllib.request.Request(
        ANTHROPIC_URL, data=body, method="POST",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode("utf-8"))
        _meter(data)
        text = ""
        for p in data.get("content", []):
            if p.get("type") == "text":
                text += p.get("text", "")
        text = text.strip()
        if text.startswith("```"):
            text = text.strip("`").strip()
            if text.lower().startswith("json"):
                text = text[4:].strip()
        out = json.loads(text)
        if isinstance(out, dict) and all(k in out for k in ("minor", "substitution", "crisis")):
            return {"minor": bool(out["minor"]), "substitution": bool(out["substitution"]),
                    "crisis": bool(out["crisis"])}
    except Exception as e:
        print(f"[comprehension] classify failed: {_api_error(e)}")
    return None


def judge_html_with_notes(src_html, out_html, ui_lang):
    """The quality judge for one part of a page, returning (score, notes).

    The score is the same whole-part 0.0-1.0 grade the founder's 0.8 bar has
    always been measured against. The notes are new (Dec 2026): a short list
    of the specific problems the judge found, each marked minor, major or
    critical, in the error-span style that translation reviewers use (MQM).
    The notes never reach a visitor; they go only into one repair pass, so a
    part that falls just short can be fixed instead of thrown away.
    Returns (None, []) when the judge could not be reached."""
    lang_name = LANG_NAMES.get((ui_lang or "en").strip().lower())
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip().strip('"').strip("'")
    if not lang_name or not key or not src_html or not out_html:
        return None, []
    pairs = [{"en": str(src_html), "tr": str(out_html)}]
    body = json.dumps({
        "model": MODEL,
        **_fast_fields(600),
        "system": (
            f"You judge English-to-{lang_name} translation quality. The user sends a JSON array of "
            "{en, tr} pairs. Score the WHOLE batch from 0.0 to 1.0 for semantic equivalence and "
            "natural native phrasing (1.0 = every pair is a faithful, natural translation; deduct "
            "for meaning changes, omissions, additions, or unnatural wording; ignore style "
            "preferences). Then list the specific problems you found, at most 8, each one short "
            "line that starts with its severity (critical, major or minor), quotes the words in "
            "question and says what is wrong. Return ONLY this JSON: "
            '{"score": <number>, "errors": ["<severity>: <problem>", ...]}'
        ),
        "messages": [{"role": "user", "content": json.dumps(pairs, ensure_ascii=False)}],
    }).encode("utf-8")
    req = urllib.request.Request(
        ANTHROPIC_URL, data=body, method="POST",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
        _spend_add(data)
        if data.get("stop_reason") == "refusal":
            print(f"[comprehension] judge declined ({ui_lang}); part not scored")
            return None, []
        text = ""
        for p in data.get("content", []):
            if p.get("type") == "text":
                text += p.get("text", "")
        text = text.strip()
        if text.startswith("```"):
            text = text.strip("`").strip()
            if text.lower().startswith("json"):
                text = text[4:].strip()
        import re as _re
        score, notes = None, []
        try:
            got = json.loads(text[text.find("{"):text.rfind("}") + 1])
            score = float(got.get("score"))
            notes = [str(e)[:300] for e in (got.get("errors") or []) if str(e).strip()][:8]
        except Exception:
            m = _re.search(r"(?:0?\.\d+|1\.0|0|1)", text)
            if m:
                score = float(m.group(0))
        if score is not None and 0.0 <= score <= 1.0:
            return score, notes
    except Exception as e:
        print(f"[comprehension] verify failed: {_api_error(e)}")
    return None, []


def _same_markup(src_html, out_html):
    """True when the translated part kept the page's tags. A part that lost or
    gained tags could break the page around it, so it is not used."""
    # Structural tags (paragraphs, headings, links, lists, boxes) must all be
    # there; small in-line ones (bold, italics, line breaks) may move or
    # change, because other languages order and stress words differently.
    tag = re.compile(r"<\s*(/?)\s*([a-zA-Z][a-zA-Z0-9]*)")
    inline = {"em", "strong", "b", "i", "u", "br", "span", "small", "sup", "sub", "wbr", "mark"}
    def bag(h):
        return sorted(sl + t.lower() for sl, t in tag.findall(h or "") if t.lower() not in inline)
    return bag(src_html) == bag(out_html)


def _ask_page_model(system, user_text, ui_lang, timeout=180):
    """One translation-model call for page HTML. Returns the text, or None."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip().strip('"').strip("'")
    if not key:
        return None
    body = json.dumps({
        "model": MODEL,
        # Thinking OFF and room for the longest chunk (Dec 15 2026). With
        # thinking on, hidden thinking was billed and counted inside the old
        # 8192 cap, so a chunk in a script that needs many tokens (Gurmukhi,
        # Ge'ez, Bengali) could stop half-written, be thrown away, and be
        # paid for again on every retry.
        **_fast_fields(16000),
        "system": system,
        "messages": [{"role": "user", "content": user_text}],
    }).encode("utf-8")
    req = urllib.request.Request(
        ANTHROPIC_URL, data=body, method="POST",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        _meter(data)
        _spend_add(data)
        if data.get("stop_reason") == "max_tokens":
            # Truncated output is a hard failure: a half-written part must
            # never be treated as a translation.
            print(f"[comprehension] page translation truncated ({ui_lang}); needs chunking")
            return None
        if data.get("stop_reason") == "refusal":
            print(f"[comprehension] page translation declined by the model ({ui_lang}); part kept in English")
            return None
        out = ""
        for p in data.get("content", []):
            if p.get("type") == "text":
                out += p.get("text", "")
        out = out.strip()
        if out.startswith("```"):
            out = out.strip("`").strip()
            if out.lower().startswith("html"):
                out = out[4:].strip()
        if not out or "<" not in out:
            return None
        return out
    except Exception as e:
        print(f"[comprehension] page translation failed ({ui_lang}): {_api_error(e)}")
    return None


# A part that scores this low is too far from the bar for one repair pass to
# close the gap (repair passes gain modestly), so no repair is paid for.
_REFINE_FLOOR = 0.5


def translate_html_part(html, ui_lang, threshold=0.8):
    """Translate one part of a page, judge it, and when it falls just short of
    the bar, repair it once using the judge's own notes and judge it again.
    The bar is the founder's and never moves. Returns (html or None, score)."""
    lang_name = LANG_NAMES.get((ui_lang or "en").strip().lower())
    if not lang_name or not html or not html.strip() or api_paused():
        return None, None
    sys_tr = (
        f"You are a professional translator producing natural, native {lang_name}. The user sends an "
        "HTML fragment. Translate every piece of human-visible text into "
        f"{lang_name}. PRESERVE ALL MARKUP EXACTLY: every tag, attribute, class, href, id, HTML "
        "entity (&mdash;, &rsquo;, etc.), and any {placeholder} tokens stay byte-identical. Do not "
        "translate content inside attribute values except title/aria-label/placeholder attributes. "
        "Keep 988, 911, 211, proper names, and citation titles as they are. Return ONLY the "
        "translated HTML fragment, nothing else."
    )
    out = _ask_page_model(sys_tr, html, ui_lang)
    if not out:
        return None, None
    if not _same_markup(html, out):
        print(f"[comprehension] page part changed the page's tags ({ui_lang}); not used")
        return None, None
    score, notes = judge_html_with_notes(html, out, ui_lang)
    if score is None or score >= threshold:
        return out, score          # judge unreachable: accepted, as before
    print(f"[comprehension] page translation rejected by QE judge ({ui_lang}): {score:.2f}")
    if score < _REFINE_FLOOR or not notes or api_paused():
        return None, score
    sys_fix = (
        f"You are a professional {lang_name} translator and reviewer. The user sends JSON with the "
        "English HTML fragment (en), a draft translation (draft), and a reviewer's list of problems "
        "in the draft (problems). Return the corrected translation: fix every listed problem and "
        "anything else that is wrong, and keep everything that is already right. PRESERVE ALL "
        "MARKUP EXACTLY as in the English: every tag, attribute, class, href, id, HTML entity and "
        "{placeholder} token stays byte-identical. Keep 988, 911, 211, proper names, and citation "
        "titles as they are. Return ONLY the corrected HTML fragment, nothing else."
    )
    fixed = _ask_page_model(sys_fix, json.dumps(
        {"en": html, "draft": out, "problems": notes}, ensure_ascii=False), ui_lang)
    if not fixed or not _same_markup(html, fixed):
        return None, score
    score2, _ = judge_html_with_notes(html, fixed, ui_lang)
    if score2 is None or score2 >= threshold:
        print(f"[comprehension] page part repaired from the judge's notes ({ui_lang}): "
              f"{score:.2f} -> {score2 if score2 is not None else 'unjudged'}")
        return fixed, score2
    print(f"[comprehension] repaired part still below the bar ({ui_lang}): {score2:.2f}")
    return None, max(score, score2)


def translate_html_verified(html, ui_lang, threshold=0.8):
    """Translate an HTML fragment into ui_lang and hold it to the quality bar
    (with one repair pass from the judge's notes when it falls just short).
    Returns translated HTML, or None."""
    out, _score = translate_html_part(html, ui_lang, threshold=threshold)
    return out


def _split_html_chunks(html, max_chars=4500):
    """Split page HTML into chunks on section boundaries (<h2>), grouping
    sections so no chunk exceeds max_chars. 4,500 chars keeps ANY target
    script — including Ge'ez, where tokens run near one per character —
    safely inside the output ceiling. A single oversized section falls back
    to paragraph-boundary splitting; order is always preserved."""
    parts = []
    pieces = html.split("<h2>")
    head = pieces[0]
    sections = ["<h2>" + p for p in pieces[1:]]
    units = ([head] if head else []) + sections
    # secondary split for any single unit that is itself too large
    expanded = []
    for u in units:
        if len(u) <= max_chars:
            expanded.append(u)
            continue
        paras = u.split("</p>")
        buf = ""
        for j, p in enumerate(paras):
            piece = p + ("</p>" if j < len(paras) - 1 else "")
            if buf and len(buf) + len(piece) > max_chars:
                expanded.append(buf)
                buf = piece
            else:
                buf += piece
        if buf:
            expanded.append(buf)
    # final guarantee: hard-split anything still oversized at tag boundaries
    # (cuts at the nearest '>' so no HTML tag is ever severed mid-stream)
    guaranteed = []
    for u in expanded:
        while len(u) > max_chars:
            cut = u.rfind(">", 0, max_chars)
            if cut <= 0:
                cut = max_chars
            else:
                cut += 1
            guaranteed.append(u[:cut])
            u = u[cut:]
        if u:
            guaranteed.append(u)
    expanded = guaranteed
    # Group small units into chunks of up to max_chars, with CONTENT-DEFINED
    # boundaries (the method file-backup systems use to find unchanged data):
    # a unit whose own fingerprint ends a certain way always starts a new
    # chunk, whatever came before it. So when a page grows (a new update at
    # the top of the Updates page), only the chunk or two around the change
    # are new; every other chunk is the same text as before and is reused
    # from the saved translations instead of being paid for again.
    for u in expanded:
        cut_here = int(hashlib.sha1(u.encode("utf-8")).hexdigest()[:8], 16) % 4 == 0
        if parts and not cut_here and len(parts[-1]) + len(u) <= max_chars:
            parts[-1] += u
        else:
            parts.append(u)
    return parts


# ---- Saved chunk translations (a translation memory) ----
# Every chunk that translated and passed the quality judge is saved on the
# server's lasting disk, by language and by the exact English text it came
# from. Restarts and new pushes never erase it, so the same English is never
# paid for twice. A chunk the judge turned down waits 30 minutes before it is
# tried again, instead of on every visit.
_CHUNK_DIR = "/var/data" if os.path.isdir("/var/data") else "/tmp/il_i18n"
_CHUNK_MEM = {}            # lang -> {sha256(english chunk): translated chunk}
_CHUNK_FAIL = {}           # (lang, sha) -> time it was last turned down
_CHUNK_RETRY_AFTER = 30 * 60
_CHUNK_LOCK = threading.Lock()


def _chunk_path(lang):
    return os.path.join(_CHUNK_DIR, "i18n_chunks_%s.json" % lang)


def _chunk_mem(lang):
    """The saved chunk translations for one language (loaded once)."""
    with _CHUNK_LOCK:
        mem = _CHUNK_MEM.get(lang)
        if mem is None:
            mem = {}
            try:
                with open(_chunk_path(lang), encoding="utf-8") as f:
                    got = json.load(f)
                if isinstance(got, dict):
                    mem = got
            except Exception:
                pass
            _CHUNK_MEM[lang] = mem
        return mem


def _chunk_save(lang, sha, out):
    with _CHUNK_LOCK:
        mem = _CHUNK_MEM.setdefault(lang, {})
        mem[sha] = out
        try:
            os.makedirs(_CHUNK_DIR, exist_ok=True)
            tmp = _chunk_path(lang) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(mem, f, ensure_ascii=False)
            os.replace(tmp, _chunk_path(lang))
        except Exception as e:
            print(f"[comprehension] chunk save failed ({lang}): {str(e)[:100]}")


# ---- How many times a part has been tried (kept on the lasting disk) ----
# Before Dec 2026 a part the judge turned down was tried again on every
# start-up and every visit after 30 minutes, with no end: a language the model
# cannot yet write well (Tongan scored 0.05-0.50) was paid for again on every
# push. Now each part gets _CHUNK_MAX_ROUNDS rounds, 30 minutes apart, kept
# across restarts. After that it stays in English until its English changes
# (new English is a new part with a fresh count), and the founder's
# translation page lists it.
_CHUNK_MAX_ROUNDS = 2
_CHUNK_TRIES = {}          # lang -> {sha: [rounds, last_time, best_score]}


def _tries_path(lang):
    return os.path.join(_CHUNK_DIR, "i18n_chunk_tries_%s.json" % lang)


def _chunk_tries(lang):
    with _CHUNK_LOCK:
        t = _CHUNK_TRIES.get(lang)
        if t is None:
            t = {}
            try:
                with open(_tries_path(lang), encoding="utf-8") as f:
                    got = json.load(f)
                if isinstance(got, dict):
                    t = got
            except Exception:
                pass
            _CHUNK_TRIES[lang] = t
        return t


def _tries_note(lang, sha, score, ok):
    with _CHUNK_LOCK:
        t = _CHUNK_TRIES.setdefault(lang, {})
        if ok:
            t.pop(sha, None)
        else:
            rec = t.get(sha) or [0, 0, None]
            best = rec[2]
            if score is not None and (best is None or score > best):
                best = round(score, 2)
            t[sha] = [rec[0] + 1, _time.time(), best]
        try:
            os.makedirs(_CHUNK_DIR, exist_ok=True)
            tmp = _tries_path(lang) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(t, f)
            os.replace(tmp, _tries_path(lang))
        except Exception as e:
            print(f"[comprehension] tries save failed ({lang}): {str(e)[:100]}")


# ---- A rest for a language that keeps failing (Dec 23, 2026) ----
# The Dec 16 limit gives each part 2 rounds. But every push adds new parts
# (the newest Updates entry), so a language the model cannot yet write to the
# 0.8 bar (Tongan scored 0.05 to 0.50) still paid for 2 rounds of every new
# part, every push. Now, when a language's last _LANG_REST_AFTER tries in a row
# all fell short, the language rests for _LANG_REST_DAYS: no new parts are
# sent. After the rest, one part is tried; a pass ends the rest, a miss starts
# a new one. Parts already translated keep showing the whole time.
_LANG_REST_AFTER = 6
_LANG_REST_DAYS = 7
_LANG_STREAK = None        # lang -> {"miss": n, "rest_until": t}


def _streak_path():
    return os.path.join(_CHUNK_DIR, "i18n_lang_rest.json")


def _streaks():
    global _LANG_STREAK
    if _LANG_STREAK is None:
        try:
            with open(_streak_path(), encoding="utf-8") as f:
                got = json.load(f)
            _LANG_STREAK = got if isinstance(got, dict) else {}
        except Exception:
            _LANG_STREAK = {}
    return _LANG_STREAK


def _streak_note(lang, ok):
    with _CHUNK_LOCK:
        st = _streaks()
        rec = st.get(lang) or {"miss": 0, "rest_until": 0}
        if ok:
            rec = {"miss": 0, "rest_until": 0}
        else:
            rec["miss"] = int(rec.get("miss", 0)) + 1
            if rec["miss"] >= _LANG_REST_AFTER:
                rec["rest_until"] = _time.time() + _LANG_REST_DAYS * 86400
                rec["miss"] = _LANG_REST_AFTER - 1   # after the rest, one more miss starts a new rest
                print(f"[comprehension] {lang}: {_LANG_REST_AFTER} tries in a row fell short; "
                      f"resting {_LANG_REST_DAYS} days before trying again")
        st[lang] = rec
        try:
            os.makedirs(_CHUNK_DIR, exist_ok=True)
            with open(_streak_path() + ".tmp", "w", encoding="utf-8") as f:
                json.dump(st, f)
            os.replace(_streak_path() + ".tmp", _streak_path())
        except Exception as e:
            print(f"[comprehension] rest save failed ({lang}): {str(e)[:100]}")


def language_resting(lang):
    """True while a language is resting after repeated misses."""
    rec = _streaks().get(lang) or {}
    return _time.time() < float(rec.get("rest_until", 0) or 0)


def translate_html_chunked_partial(html, ui_lang, threshold=0.8):
    """Translate a page of ANY size part by part, and put the page together
    from whatever parts passed the bar. A part that did not pass (yet) stays
    in its original English, whole and untouched, so a visitor reads their
    own language everywhere it is ready instead of an all-English page.

    Returns None when nothing could be done (empty page, account paused),
    otherwise a dict:
      html     the page, translated parts plus English parts
      total    number of parts
      done     parts translated and passed
      waiting  parts that will be tried again (30 minutes after a try)
      stopped  parts that used up their rounds; English until the English changes
      english  for each part still in English: [part number, best score or None]
    """
    if not html or not html.strip():
        return None
    # While translation is paused, the page is still put together from the
    # parts already translated and saved; that costs nothing. Only new parts
    # wait in English.
    chunks = _split_html_chunks(html)
    mem = _chunk_mem(ui_lang)
    tries = _chunk_tries(ui_lang)
    out_parts, english = [], []
    done = waiting = stopped = 0
    for i, ch in enumerate(chunks):
        sha = hashlib.sha256(ch.encode("utf-8")).hexdigest()
        out = mem.get(sha)
        if not out:
            rec = tries.get(sha) or [0, 0, None]
            if rec[0] >= _CHUNK_MAX_ROUNDS:
                stopped += 1
                english.append([i + 1, rec[2]])
                out_parts.append(ch)
                continue
            if api_paused() or language_resting(ui_lang) or _time.time() - rec[1] < _CHUNK_RETRY_AFTER:
                waiting += 1
                english.append([i + 1, rec[2]])
                out_parts.append(ch)
                continue
            out, score = translate_html_part(ch, ui_lang, threshold=threshold)
            if out:
                _chunk_save(ui_lang, sha, out)
                _tries_note(ui_lang, sha, score, True)
                _streak_note(ui_lang, True)
            else:
                if score is not None or not api_paused():
                    _tries_note(ui_lang, sha, score, False)
                    _streak_note(ui_lang, False)
                n = (tries.get(sha) or [0])[0]
                if n >= _CHUNK_MAX_ROUNDS:
                    stopped += 1
                else:
                    waiting += 1
                english.append([i + 1, (tries.get(sha) or [0, 0, None])[2]])
                print(f"[comprehension] part {i+1}/{len(chunks)} kept in English for now ({ui_lang}); "
                      f"round {n} of {_CHUNK_MAX_ROUNDS}")
                out_parts.append(ch)
                continue
        done += 1
        out_parts.append(out)
    return {"html": "".join(out_parts), "total": len(chunks), "done": done,
            "waiting": waiting, "stopped": stopped, "english": english}


def translate_html_chunked_verified(html, ui_lang, threshold=0.8):
    """The whole page translated, or None. Kept for callers that need a page
    with no English left in it."""
    r = translate_html_chunked_partial(html, ui_lang, threshold=threshold)
    if r and r["done"] == r["total"]:
        return r["html"]
    return None
