"""What people said: anonymous feedback grouped into plain themes, with
anything that sounds like serious distress shown first.

Standalone (no Flask), so it can be tested on its own. It never sends,
stores or changes feedback; it only reads it and sorts it for the founder.

The word lists and the 20-response line are starting values, suggested for the
founder's approval. Word lists miss things and catch things wrongly, so every
note stays readable in full, and a person reads the distress notes first.
"""
from __future__ import annotations

import hashlib
import re
import time

import live_now

# Under this many responses a percent is too shaky to show; counts are shown
# instead ("3 of 7"). National health statisticians do not publish results
# based on fewer than 20 cases.
PERCENT_FLOOR = 20
DISTRESS_DAYS = 7
SHOW_QUOTES = 3

# Phrases that can mean someone is in serious danger. Read as a person would:
# a match is a reason to read the note first, not a judgement about anyone.
_DISTRESS = [
    "kill myself", "killing myself", "end my life", "ending my life", "take my life",
    "want to die", "wanna die", "wish i was dead", "wish i were dead", "better off dead",
    "suicid*", "don't want to be here", "dont want to be here", "do not want to be here",
    "don't want to live", "dont want to live", "no reason to live", "nothing to live for",
    "hurt myself", "hurting myself", "self harm", "self-harm", "selfharm", "cut myself",
    "cutting myself", "overdose", "can't go on", "cant go on", "cannot go on",
    "end it all", "no way out", "give up on life", "not safe", "unsafe at home",
]

# (key, title, kind, words, suggestion). kind "fix" = something to change;
# kind "keep" = something that is working. Suggestions are Claude's, offered for
# the founder's approval; none of them changes anything by itself.
THEMES = [
    ("wait", "Waiting, slow or stuck", "fix",
     ["wait", "slow", "loading", "took too long", "too long", "stuck", "froze", "freeze",
      "lag", "crash", "didn't load", "didnt load", "won't load", "wont load", "glitch"],
     "Check what loads slowest on a phone first. Waiting is where people are lost."),
    ("hard", "Hard to use or confusing", "fix",
     ["confus*", "hard to", "couldn't find", "couldnt find", "could not find", "didn't understand",
      "didnt understand", "don't understand", "dont understand", "too many", "too small",
      "where do i", "how do i"],
     "Find the step they mean and make it one plain button."),
    ("person", "Wanted a real person", "fix",
     ["talk to someone", "talk to a person", "real person", "human", "counselor", "counsellor",
      "therapist", "someone to talk", "no one answered", "nobody answered", "call someone"],
     "Check that the human-help buttons were in front of them from the start, and what happened when they tapped."),
    ("privacy", "Camera, privacy and trust", "fix",
     ["camera", "privacy", "private", "watching me", "recorded", "recording", "my data",
      "creepy", "tracked", "tracking", "my face"],
     "Make the camera's off switch, and what is kept, easier to see."),
    ("language", "Language", "fix",
     ["spanish", "espa\u00f1ol", "language", "translat*", "english"],
     "Note which language they asked for; translations are paused until you turn them back on."),
    ("calm", "Felt calmer, could breathe", "keep",
     ["calm*", "breathe", "breath", "relax*", "slowed", "slow down", "settled", "peace*", "lighter"],
     "This is working. Note which part they named, and keep it."),
    ("company", "Not alone, not judged", "keep",
     ["not alone", "less alone", "didn't feel alone", "didnt feel alone", "company",
      "not judged", "didn't feel judged", "didnt feel judged", "no judg*", "without judg*",
      "listened", "heard me", "someone was there", "cared", "felt understood", "felt safe"],
     "This tone is what people name most in crisis care. Keep it."),
    ("reached", "Reached someone afterward", "keep",
     ["called my", "call my", "texted my", "reached out", "988", "my sister", "my brother",
      "my mom", "my mother", "my dad", "my friend", "talked to my"],
     "This is the outcome InnerLight aims for: a real person. Keep the path that led there."),
    ("music", "Music and sound", "keep",
     ["music", "song*", "sound*", "track*", "beat*", "melod*", "zenisys"],
     "Note which tracks people name; Music control shows the play log."),
]

_NOT_HELPED = {"no"}
_WORSE = {"worse"}


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", str(t or "").lower().replace("\u2019", "'"))


def note_key(r: dict) -> str:
    raw = "%s|%s" % (r.get("when", ""), str(r.get("words", ""))[:200])
    return hashlib.sha1(raw.encode("utf-8", "ignore")).hexdigest()[:12]


_PAT_CACHE: dict = {}


def _has(text: str, phrase: str) -> bool:
    """Whole-word match. A phrase ending in * matches any word that starts
    with it (confus* finds confused and confusing)."""
    pat = _PAT_CACHE.get(phrase)
    if pat is None:
        stem = phrase.endswith("*")
        core = re.escape(phrase.rstrip("*"))
        pat = re.compile(r"(?<![a-z0-9])" + core + ("" if stem else r"(?![a-z0-9])"))
        _PAT_CACHE[phrase] = pat
    return bool(pat.search(text))


def sounds_distressed(words: str) -> bool:
    w = _norm(words)
    return any(_has(w, p) for p in _DISTRESS)


def note_time(r: dict) -> float | None:
    if r.get("ts"):
        try:
            return float(r["ts"])
        except Exception:
            pass
    s = str(r.get("when") or "")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return time.mktime(time.strptime(s, fmt))
        except Exception:
            continue
    return None


def note_when(r: dict) -> str:
    ts = note_time(r)
    if ts is None:
        return str(r.get("when") or "")
    if len(str(r.get("when") or "")) == 10 and not r.get("ts"):
        dt = time.strptime(str(r["when"]), "%Y-%m-%d")
        return time.strftime("%b %d", dt).replace(" 0", " ")
    return live_now.pacific_date_clock(ts)


def share(n: int, total: int) -> str:
    if not total:
        return "0"
    if total < PERCENT_FLOOR:
        return "%d of %d" % (n, total)
    return "%d%%" % round(100.0 * n / total)


def board(fb: list, seen: set | None = None, now: float | None = None) -> dict:
    """Sort feedback into what needs the founder first, then themes.

    fb: stored feedback rows {when, ts?, helped, feeling, words}.
    seen: keys of distress notes the founder has marked read.
    """
    now = time.time() if now is None else now
    seen = set(seen or ())
    rows = [r for r in (fb or []) if isinstance(r, dict)]
    total = len(rows)
    helped = {"yes": 0, "somewhat": 0, "no": 0}
    for r in rows:
        if r.get("helped") in helped:
            helped[r["helped"]] += 1
    worded = [r for r in rows if str(r.get("words") or "").strip()]
    worded.sort(key=lambda r: note_time(r) or 0, reverse=True)

    def view(r):
        return {"key": note_key(r), "words": str(r.get("words") or "").strip(),
                "when": note_when(r), "helped": r.get("helped") or "",
                "seen": note_key(r) in seen}

    d_rows = [r for r in worded if sounds_distressed(r.get("words", ""))]
    distress = [view(r) for r in d_rows]
    fresh = [d for d, r in zip(distress, d_rows)
             if not d["seen"] and (now - (note_time(r) or 0)) <= DISTRESS_DAYS * 86400]
    unread_any = [d for d in distress if not d["seen"]]
    not_helped = [r for r in rows if r.get("helped") in _NOT_HELPED or r.get("feeling") in _WORSE]
    not_helped_words = [view(r) for r in worded if r.get("helped") in _NOT_HELPED or r.get("feeling") in _WORSE]

    themes = []
    matched = set()
    for key, title, kind, words, step in THEMES:
        pool = worded if kind == "fix" else [r for r in worded if r not in d_rows]
        hits = [r for r in pool if any(_has(_norm(r.get("words")), w) for w in words)]
        for r in hits:
            matched.add(note_key(r))
        if not hits:
            continue
        themes.append({"key": key, "title": title, "kind": kind, "count": len(hits),
                       "share": share(len(hits), len(worded)),
                       "share_label": share(len(hits), len(worded)) + (
                           " notes" if len(worded) < PERCENT_FLOOR else " of notes"),
                       "step": step,
                       "last": note_when(hits[0]),
                       "quotes": [view(r) for r in hits]})
    other = [view(r) for r in worded if note_key(r) not in matched and r not in d_rows]
    themes.sort(key=lambda t: (0 if t["kind"] == "fix" else 1, -t["count"]))

    if fresh:
        n = len(fresh)
        top = {"colour": "red",
               "line": "%s like someone in serious distress." % (
                   "One note sounds" if n == 1 else "%d notes sound" % n),
               "step": "Read it first, below. Feedback is anonymous, so no one can be reached from it. "
                       "If it came in within the last hour, open Live now to see whether anyone is still here.",
               "jump": "sec-live"}
    elif not_helped and total:
        n = len(not_helped)
        top = {"colour": "amber",
               "line": "%s it did not help, or that they felt worse." % (
                   "1 person said" if n == 1 else "%d people said" % n),
               "step": "Their own words are first in the list below. Look for a theme you can fix.",
               "jump": ""}
    elif total:
        top = {"colour": "green",
               "line": "%d %s, and nothing needs you right now." % (total, "response" if total == 1 else "responses"),
               "step": "", "jump": ""}
    else:
        top = {"colour": "green", "line": "No feedback yet. Nothing needs you.", "step": "", "jump": ""}

    return {"total": total, "worded": len(worded), "helped": helped,
            "helped_share": {k: share(v, total) for k, v in helped.items()},
            "small": total < PERCENT_FLOOR, "top": top,
            "distress": distress, "distress_unread": len(unread_any),
            "not_helped": not_helped_words, "themes": themes, "other": other}
