"""
Zenisys feelings reader: reads how a person says they feel from their words.

This replaces the old keyword check in zenisys_music_engine, which matched
pieces of words. That old check read "I made dinner" as anger (it found
"mad" inside "made"), read "I am not calm" as calm, and read
"I still feel scared" as peaceful.

What this reader does instead:
  * matches whole words and short phrases only ("made" is not "mad");
  * understands "not", "never", "no longer", "don't" and similar words that
    flip a feeling ("not calm" counts as unsettled, not as calm);
  * reads "very", "so", "really" as a stronger feeling;
  * gives more weight to what comes after "but" or "now", because people
    often end with how they feel right now;
  * when two feelings tie, leans toward the harder feeling, so a person in
    distress is not read as fine.

It returns the same feeling names the rest of InnerLight already uses:
calm, peaceful, hopeful, happy, sadness, fear, anxiety, anger, despair,
numb, neutral.

What it does not do: it is not a crisis check. InnerLight's crisis reader
still makes every crisis decision. This reader only notes when crisis words
appear, so nothing that depends on them is missed.

Standard library only. Runs alone:  python zenisys_feelings.py
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

# Feeling names, in the order used to break ties: harder feelings first.
TIE_ORDER = [
    "despair", "fear", "anxiety", "anger", "sadness", "numb",
    "hopeful", "happy", "peaceful", "calm",
]

# Single words for each feeling. Whole words only.
WORDS: Dict[str, List[str]] = {
    "calm": ["calm", "calmer", "relaxed", "content", "serene", "settled",
             "okay", "ok", "fine", "alright", "good", "better", "steady",
             "grounded", "rested", "safe"],
    "peaceful": ["peaceful", "tranquil", "peace", "quiet"],
    "hopeful": ["hopeful", "optimistic", "encouraged", "inspired", "hope",
                "motivated"],
    "happy": ["happy", "joyful", "glad", "excited", "cheerful", "grateful",
              "thankful", "blessed", "great", "wonderful", "amazing", "joy"],
    "sadness": ["sad", "down", "blue", "unhappy", "melancholy", "crying",
                "cry", "cried", "tears", "heartbroken", "grief", "grieving",
                "lonely", "alone", "hurt", "hurting", "depressed", "miserable",
                "low", "lost", "tired", "exhausted", "drained"],
    "fear": ["afraid", "scared", "fearful", "terrified", "frightened",
             "panic", "panicking", "unsafe", "danger"],
    "anxiety": ["anxious", "worried", "worry", "worrying", "nervous",
                "stressed", "stress", "tense", "overwhelmed", "restless",
                "uneasy", "shaking", "shaky", "racing", "jittery"],
    "anger": ["angry", "furious", "rage", "mad", "upset", "irritated",
              "annoyed", "frustrated", "pissed", "livid", "resentful"],
    "despair": ["hopeless", "despair", "worthless", "suicidal", "pointless",
                "helpless", "trapped"],
    "numb": ["numb", "empty", "blank", "disconnected", "nothing", "detached",
             "hollow"],
}

# Short phrases. Checked before single words; the words inside a matched
# phrase are not counted again.
PHRASES: Dict[str, List[str]] = {
    "anxiety": ["can't breathe", "cannot breathe", "cant breathe",
                "freaking out", "on edge", "calm down", "heart is racing",
                "heart racing", "mind is racing", "falling apart",
                "too much", "losing it", "can't sleep", "cannot sleep"],
    "despair": ["kill myself", "end it all", "end my life", "want to die",
                "don't want to live", "dont want to live", "no reason to live",
                "better off dead", "ending it all", "ending my life",
                "take my own life", "take my life", "killing myself",
                "suicide", "nothing matters", "no point anymore",
                "no point in living", "no point in trying",
                "no point in anything", "what's the point anymore",
                "what's the point of living", "what's the point of anything",
                "there's no point $", "what's the point $", "no point $",
                "give up", "giving up", "no way out",
                "can't go on", "cannot go on", "hurt myself"],
    "anger": ["fed up", "pissed off", "sick of", "had enough"],
    "sadness": ["nobody cares", "no one cares", "broken hearted", "worn out", "let down", "fell apart",
                "miss them", "miss her", "miss him"],
    "calm": ["at ease", "at peace", "doing well", "doing better",
             "doing good", "feel better", "feeling better"],
    "hopeful": ["looking forward", "things will get better"],
    "fear": ["scared to death", "fear for my"],
}

# Words that mark crisis language. Only noted, never decided here.
CRISIS_PHRASES = {
    "kill myself", "end it all", "end my life", "want to die",
    "don't want to live", "dont want to live", "no reason to live",
    "better off dead", "hurt myself", "suicidal", "ending it all",
    "ending my life", "take my own life", "take my life", "killing myself",
    "suicide",
}

NEGATORS = {
    "not", "never", "no", "dont", "don't", "doesnt", "doesn't", "didnt",
    "didn't", "isnt", "isn't", "wasnt", "wasn't", "aint", "ain't", "cant",
    "can't", "cannot", "wont", "won't", "hardly", "barely", "nor", "neither",
    "without", "aren't", "arent", "haven't", "havent",
}
STRONGER = {"very", "so", "really", "extremely", "super", "too", "completely",
            "totally", "deeply", "incredibly", "terribly", "awfully"}
SOFTER = {"little", "bit", "slightly", "somewhat", "kinda", "kind", "sort"}
NEEDS_CUE = {"good", "fine", "ok", "okay", "alright", "better", "great",
             "low", "lost", "down", "nothing", "quiet", "hope", "peace",
             "stress", "worry", "cry", "joy", "danger", "racing", "blue",
             "tired", "hurt", "settled", "content", "steady", "blank",
             "empty", "upset", "mad", "trapped", "pointless", "amazing",
             "wonderful", "safe"}
FEELING_CUES = {"feel", "feels", "feeling", "felt", "am", "i'm", "im", "was",
                "been", "being", "be", "so", "very", "really", "pretty",
                "kinda", "too", "not", "never", "doing", "getting", "get",
                "got", "seem", "seems", "just", "still", "bit", "little",
                "become", "became", "grow", "growing", "and", "more", "less",
                "extremely", "super", "totally", "completely", "deeply",
                "is", "are", "it's", "life", "mostly", "quite", "pretty", "all"}
TURN_WORDS = {"but", "now", "however", "though", "although", "yet"}

# What a flipped good feeling most likely means. "Not calm" reads as
# unsettled; "not okay" or "not happy" reads as low.
FLIPPED_TO = {"calm": "anxiety", "peaceful": "anxiety", "happy": "sadness",
              "hopeful": "sadness"}
FLIPPED_WORD_TO = {"okay": "sadness", "ok": "sadness", "fine": "sadness",
                   "alright": "sadness", "good": "sadness",
                   "better": "sadness", "great": "sadness",
                   "safe": "fear"}
# Feelings whose flip means the person is fine for now ("not scared").
FLIP_TO_EASE = {"fear", "anxiety", "anger", "sadness", "numb", "despair"}

_TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?|[,.;:!?]")
BREAKS = {",", ".", ";", ":", "!", "?"}


def _tokens(text: str) -> List[str]:
    text = (text or "").lower().replace("’", "'")
    return _TOKEN.findall(text)


def _negated(tokens: List[str], start: int) -> bool:
    """True when a flip word comes within three words before position start,
    with no turn word ("but") in between. "no longer" also counts."""
    lo = max(0, start - 3)
    for j in range(start - 1, lo - 1, -1):
        w = tokens[j]
        if w in TURN_WORDS or w in BREAKS:
            return False
        if w in NEGATORS:
            return True
        if w == "longer" and j > 0 and tokens[j - 1] in ("no", "not"):
            return True
    return False


def _strength(tokens: List[str], start: int) -> float:
    """1.0 normally, more after "very/so/really", less after "a little"."""
    s = 1.0
    for j in range(max(0, start - 2), start):
        if tokens[j] in STRONGER:
            s = 1.5
        elif tokens[j] in SOFTER:
            s = min(s, 0.6)
    return s


def read(text: str) -> Dict[str, object]:
    """Read one message. Returns:
        emotion      the main feeling (one of the names above, or "neutral")
        intensity    0.0 to 1.0, how strongly it reads
        scores       every feeling found, with its weight
        found        the words or phrases that were counted
        crisis_words True if crisis language appeared (for the crisis reader)
    """
    tokens = _tokens(text)
    scores: Dict[str, float] = {}
    found: List[str] = []
    crisis = False
    used = [False] * len(tokens)

    # Weight goes up for words after the last turn word ("I was scared but
    # now I feel calm" reads as calm).
    # A turn word only counts when words follow it ("...but I'm calmer now"
    # turns at "but", not at the final "now").
    last_turn = -1
    for i, w in enumerate(tokens):
        if w in TURN_WORDS and any(t not in BREAKS for t in tokens[i + 1:]) \
                and not all(t in TURN_WORDS or t in BREAKS
                            for t in tokens[i + 1:]):
            last_turn = i

    def add(feeling: str, start: int, label: str, weight: float) -> None:
        nonlocal crisis
        if start > last_turn >= 0:
            weight *= 1.5
        if _negated(tokens, start):
            if feeling in FLIPPED_TO:
                target = FLIPPED_WORD_TO.get(label, FLIPPED_TO[feeling])
                scores[target] = scores.get(target, 0.0) + weight * 0.8
                found.append("not " + label)
            elif feeling in FLIP_TO_EASE:
                scores["calm"] = scores.get("calm", 0.0) + weight * 0.4
                found.append("not " + label)
            return
        scores[feeling] = scores.get(feeling, 0.0) + weight
        found.append(label)

    # Phrases first.
    for feeling, phrases in PHRASES.items():
        for phrase in phrases:
            # A phrase ending in "$" counts only at the end of a sentence
            # ("what's the point" alone, not "what's the point of this form").
            at_end = phrase.endswith("$")
            ptoks = _tokens(phrase.rstrip("$ "))
            n = len(ptoks)
            for i in range(len(tokens) - n + 1):
                if at_end and i + n < len(tokens) and tokens[i + n] not in BREAKS:
                    continue
                if tokens[i:i + n] == ptoks and not any(used[i:i + n]):
                    for k in range(i, i + n):
                        used[k] = True
                    if phrase in CRISIS_PHRASES:
                        crisis = True
                    # Crisis phrases are never flipped by an earlier "not".
                    if feeling == "despair":
                        w = 2.0 * (1.5 if i > last_turn >= 0 else 1.0)
                        scores["despair"] = scores.get("despair", 0.0) + w
                        found.append(phrase)
                    else:
                        add(feeling, i, phrase, 1.2 * _strength(tokens, i))

    # Then single words.
    lookup = {}
    for feeling, words in WORDS.items():
        for word in words:
            lookup[word] = feeling
    for i, w in enumerate(tokens):
        if used[i] or w not in lookup:
            continue
        feeling = lookup[w]
        if w in CRISIS_PHRASES:
            crisis = True
        # Some words are feelings only in feeling talk: "I feel good" is
        # calm, but "good morning" is not a feeling, and "download" or
        # "lost my keys" is not sadness. These count only with a feeling
        # cue ("feel", "I'm", "so", "not", and so on) just before them.
        if w in NEEDS_CUE and not any(x in FEELING_CUES
                                      for x in tokens[max(0, i - 3):i]):
            continue
        add(feeling, i, w, _strength(tokens, i))

    if not scores:
        return {"emotion": "neutral", "intensity": 0.0, "scores": {},
                "found": [], "crisis_words": False}

    top = max(scores.values())
    tied = [f for f, s in scores.items() if abs(s - top) < 1e-9]
    emotion = min(tied, key=lambda f: TIE_ORDER.index(f))
    total = sum(scores.values())
    intensity = round(min(1.0, 0.35 + 0.25 * top + 0.15 * (top / total)), 2)
    if crisis:
        emotion = "despair"
        intensity = 1.0
    return {
        "emotion": emotion,
        "intensity": intensity,
        "scores": {k: round(v, 2) for k, v in sorted(scores.items())},
        "found": found,
        "crisis_words": crisis,
    }


def emotion_of(text: str) -> str:
    """Just the main feeling name."""
    return str(read(text)["emotion"])


# How a feeling maps to a 0 to 10 distress number, for engines that need one.
DISTRESS = {
    "despair": 9, "fear": 8, "anxiety": 7, "anger": 7, "sadness": 6,
    "numb": 6, "neutral": None, "hopeful": 3, "happy": 2, "peaceful": 2,
    "calm": 2,
}


def distress_of(text: str):
    """0 to 10, or None when the words do not say how the person feels.
    None means unknown. It is never a guess."""
    r = read(text)
    base = DISTRESS.get(str(r["emotion"]))
    if base is None:
        return None
    if r["crisis_words"]:
        return 10
    if base >= 6 and float(r["intensity"]) >= 0.8:
        return min(10, base + 1)
    return base


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(read(" ".join(sys.argv[1:])))
    else:
        print("Type how you feel (empty line to stop).")
        while True:
            line = input("> ").strip()
            if not line:
                break
            r = read(line)
            print(f"  feeling: {r['emotion']}  strength: {r['intensity']}  "
                  f"found: {', '.join(r['found']) or 'nothing'}")


def lexicon_for_browser() -> Dict[str, object]:
    """The same word lists and rules, for the reader that runs in the
    person's browser. Sending them from here means the two readers can
    never drift apart: change a word here and both sides change."""
    return {
        "words": WORDS,
        "phrases": PHRASES,
        "crisis": sorted(CRISIS_PHRASES),
        "negators": sorted(NEGATORS),
        "stronger": sorted(STRONGER),
        "softer": sorted(SOFTER),
        "needs_cue": sorted(NEEDS_CUE),
        "cues": sorted(FEELING_CUES),
        "turn": sorted(TURN_WORDS),
        "flipped_to": FLIPPED_TO,
        "flipped_word_to": FLIPPED_WORD_TO,
        "flip_to_ease": sorted(FLIP_TO_EASE),
        "tie_order": TIE_ORDER,
    }
