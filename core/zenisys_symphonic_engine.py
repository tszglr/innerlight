"""
Zenisys symphonic engine: picks a set of real tracks for a person's mood.

December 2026 rebuild:
  * It uses the real music in this repo's audio/ folder (calm, deepcalm and
    lifting tracks). Before, it looked for .wav files in a folder on one
    Windows desktop, so on the server it never found any and reported
    "simulated".
  * It picks music by MOOD and by the person's own choice. Before, it
    picked a music style from a guess about a person's race or ethnicity.
    That guess is gone.
  * The first track is fully random. The tracks after it lean toward the
    measured calm scores in track_fingerprints.json (calm and deep-calm
    only), so the order changes every time.
  * On the server it does not play sound itself; it returns the track
    addresses for the browser to play. Running this file on your own
    computer with play=True plays the first track through pygame.

Runs alone:  python zenisys_symphonic_engine.py "I feel anxious"
"""

from __future__ import annotations

import json
import os
import random
from pathlib import Path
from typing import Dict, List, Optional

try:
    from zenisys_feelings import read as read_feelings
    from zenisys_voice_engine import play_audio
except ImportError:  # when imported as core.zenisys_symphonic_engine
    from .zenisys_feelings import read as read_feelings
    from .zenisys_voice_engine import play_audio

_HERE = Path(__file__).resolve().parent
AUDIO_PATH = os.environ.get("ZENISYS_AUDIO_PATH", str(_HERE.parent / "audio"))
LANES = ("calm", "deepcalm", "lifting")
LANE_NAMES = {"calm": "Calm", "deepcalm": "Deep calm", "lifting": "Lifting"}

# Which lane meets which mood (the same choices the app's music player makes).
AGITATED = {"fear", "anxiety", "anger", "despair"}
LOW = {"sadness", "numb"}


def _scan_lanes(path: str) -> Dict[str, List[str]]:
    bank: Dict[str, List[str]] = {lane: [] for lane in LANES}
    folder = Path(path)
    if folder.exists():
        for f in sorted(folder.glob("*.mp3")):
            prefix = f.name.rsplit("_", 1)[0]
            if prefix in bank:
                bank[prefix].append(f.name)
    return bank


# The tracks you have, by lane. The app's status page lists this.
INSTRUMENT_BANK: Dict[str, List[str]] = _scan_lanes(AUDIO_PATH)


def _load_fingerprints() -> Dict[str, dict]:
    try:
        with open(_HERE / "track_fingerprints.json") as fh:
            return json.load(fh)
    except Exception:
        return {}


FINGERPRINTS = _load_fingerprints()


def order_tracks(names: List[str], lean_calm: bool,
                 rng: Optional[random.Random] = None) -> List[str]:
    """First track fully random. If lean_calm, the rest are a weighted random
    order where calmer tracks tend to come sooner (calmest about four times
    as likely as the least calm to be next). Otherwise a plain shuffle."""
    rng = rng or random.Random()
    names = list(names)
    rng.shuffle(names)
    if not lean_calm or len(names) <= 2:
        return names

    def calm(n: str) -> float:
        try:
            return max(0.0, min(1.0, float(FINGERPRINTS.get(n, {}).get("calm_score", 0.5))))
        except (TypeError, ValueError):
            return 0.5

    keyed = sorted(((rng.random() ** (1.0 / (0.25 + calm(n))), n) for n in names[1:]),
                   reverse=True)
    return [names[0]] + [n for _, n in keyed]


def lane_for(emotion: str) -> str:
    if emotion in AGITATED:
        return "deepcalm"
    if emotion in LOW:
        return "lifting"
    return "calm"


class ZenisysSymphony:
    def __init__(self, audio_path: Optional[str] = None):
        self.audio_path = audio_path or AUDIO_PATH
        self.bank = _scan_lanes(self.audio_path) if audio_path else INSTRUMENT_BANK

    def generate_scene(self, user_input: str, voice_tone: str = None,
                       preferred_lane: Optional[str] = None,
                       play: bool = False) -> dict:
        """Pick tracks for the person's words. preferred_lane ("calm",
        "deepcalm" or "lifting") is the person's own choice and always wins."""
        reading = read_feelings(user_input)
        emotion = str(reading["emotion"])
        chosen_by = "mood"
        lane = lane_for(emotion)
        if preferred_lane in LANES:
            lane, chosen_by = preferred_lane, "person"
        tracks = order_tracks(self.bank.get(lane, []), lean_calm=lane != "lifting")
        # Agitated or low moods ease back to calm afterward, as in the app.
        then = order_tracks(self.bank.get("calm", []), lean_calm=True) if lane != "calm" else []
        played = False
        if play and tracks:
            played = play_audio(os.path.join(self.audio_path, tracks[0]))
        return {
            "status": "ready" if tracks else "no_tracks_found",
            "emotion": emotion,
            "intensity": reading["intensity"],
            "lane": lane,
            "lane_name": LANE_NAMES[lane],
            "chosen_by": chosen_by,
            "tracks": [f"/audio/{n}" for n in tracks],
            "then": [f"/audio/{n}" for n in then],
            "transition_after_seconds": {"deepcalm": 240, "lifting": 300}.get(lane, 0),
            "played_here": played,
            "voice_tone": voice_tone,
        }


if __name__ == "__main__":
    import sys
    text = " ".join(sys.argv[1:]) or "I feel anxious and disconnected"
    scene = ZenisysSymphony().generate_scene(text, voice_tone="soft")
    print(f"Feeling: {scene['emotion']}  ->  {scene['lane_name']} ({len(scene['tracks'])} tracks)")
    print("First three:", scene["tracks"][:3])
