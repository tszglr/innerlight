"""Checks for the December 2026 Zenisys fixes.
Run from the repo folder:  python -m unittest tests/test_zenisys.py -v"""

import asyncio
import os
import random
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "core"))
sys.path.insert(0, str(HERE))

os.environ.pop("ZENISYS_FREESOUND", None)

import zenisys_feelings as feelings  # noqa: E402
import zenisys_music_engine as music  # noqa: E402
import zenisys_symphonic_engine as symphony  # noqa: E402
import zenisys_voice_engine as voice  # noqa: E402
from zenisys_outcomes import OutcomeLog  # noqa: E402
from zenisys_feeling_samples import SAMPLES, HELD_OUT, CRISIS_SENTENCES  # noqa: E402


class TestFeelings(unittest.TestCase):
    def test_samples(self):
        misses = [(t, e, feelings.emotion_of(t)) for t, e in SAMPLES
                  if feelings.emotion_of(t) != e]
        self.assertEqual(misses, [])

    def test_held_out(self):
        right = sum(feelings.emotion_of(t) == e for t, e in HELD_OUT)
        self.assertGreaterEqual(right / len(HELD_OUT), 0.8)

    def test_crisis_words_always_noted(self):
        for t in CRISIS_SENTENCES:
            r = feelings.read(t)
            self.assertTrue(r["crisis_words"], t)
            self.assertEqual(r["emotion"], "despair", t)

    def test_old_mistakes_fixed(self):
        self.assertEqual(feelings.emotion_of("I made dinner"), "neutral")
        self.assertEqual(feelings.emotion_of("I am not calm"), "anxiety")
        self.assertEqual(feelings.emotion_of("I still feel scared"), "fear")

    def test_distress_never_guessed(self):
        self.assertIsNone(feelings.distress_of(""))
        self.assertIsNone(feelings.distress_of("what time is it"))
        self.assertEqual(feelings.distress_of("I want to kill myself"), 10)


class TestMusicEngine(unittest.TestCase):
    def test_no_key_in_code(self):
        src = (HERE.parent / "core" / "zenisys_music_engine.py").read_text()
        self.assertNotIn("fobd3", src)

    def test_freesound_off_by_default(self):
        called = []
        old = music.search_freesound
        music.search_freesound = lambda *a, **k: called.append(1) or []
        try:
            out = music.ZenisysSound().detect_and_fetch("I feel anxious")
        finally:
            music.search_freesound = old
        self.assertEqual(called, [])
        self.assertEqual(out["emotion"], "anxiety")
        self.assertEqual(out["status"], "local_tracks")


class TestVoiceEngine(unittest.TestCase):
    def test_unknown_not_random(self):
        e = voice.ZenisysSound()
        self.assertIsNone(e.detect_distress())
        self.assertEqual(e.detect_distress(user_input="I'm stressed"), 7)

    def test_no_console_wait(self):
        e = voice.ZenisysSound()
        self.assertEqual(asyncio.run(e.therapy_session())["status"], "needs_input")


class TestSymphony(unittest.TestCase):
    def test_no_race_or_ethnicity(self):
        src = (HERE.parent / "core" / "zenisys_symphonic_engine.py").read_text().lower()
        self.assertNotIn("detect_ethnicity", src)
        self.assertNotIn("culturaldetector", src)

    def test_mood_and_choice(self):
        s = symphony.ZenisysSymphony()
        self.assertEqual(s.generate_scene("I'm so angry")["lane"], "deepcalm")
        self.assertEqual(s.generate_scene("I feel empty")["lane"], "lifting")
        picked = s.generate_scene("I'm so angry", preferred_lane="calm")
        self.assertEqual((picked["lane"], picked["chosen_by"]), ("calm", "person"))

    def test_first_track_even(self):
        names = [f"x_{i}.mp3" for i in range(10)]
        rng = random.Random(7)
        first = Counter(symphony.order_tracks(names, True, rng)[0] for _ in range(20000))
        self.assertLess(max(first.values()) / min(first.values()), 1.2)


class TestOutcomes(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            log = OutcomeLog(os.path.join(d, "checks.json"))
            cid = log.start(3, "deepcalm")
            self.assertTrue(log.finish(cid, 7))
            self.assertFalse(log.finish(cid, 9))
            self.assertIsNone(log.start(0))
            s = log.summary()
            self.assertEqual(s["all"]["average_change"], 4.0)
            self.assertEqual(set(log._load()[0]), {"id", "at", "lane", "before", "after", "minutes"})


if __name__ == "__main__":
    unittest.main()
