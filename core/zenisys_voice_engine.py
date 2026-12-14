import asyncio
import os
import platform
import random
from typing import Optional

import numpy as np

try:
    from zenisys_feelings import distress_of
except ImportError:  # when imported as core.zenisys_voice_engine
    from .zenisys_feelings import distress_of

try:
    import pygame
except ImportError:
    pygame = None

try:
    import simpleaudio as sa
except ImportError:
    sa = None


def _audio_available() -> bool:
    return pygame is not None


def _ensure_mixer() -> bool:
    if pygame is None:
        return False
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=44100, size=-16, channels=2)
        return True
    except Exception as exc:
        print(f"[Zenisys] Audio mixer unavailable: {exc}")
        return False


def play_audio(file_path: str, wait: bool = False) -> bool:
    """Play a wave file when audio dependencies and devices are available."""
    if not os.path.exists(file_path):
        print(f"[Zenisys] Missing audio file: {file_path}")
        return False
    if sa is not None and file_path.lower().endswith(".wav"):
        try:
            play_obj = sa.WaveObject.from_wave_file(file_path).play()
            if wait:
                play_obj.wait_done()
            return True
        except Exception as exc:
            print(f"[Zenisys] simpleaudio playback failed: {exc}")
    if _ensure_mixer():
        try:
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            return True
        except Exception as exc:
            print(f"[Zenisys] pygame playback failed: {exc}")
    print(f"[Zenisys] Audio unavailable; playback skipped for {file_path}")
    return False


class ZenisysSound:
    """
    Therapeutic audio response engine.

    It is intentionally safe to import on machines without pygame, simpleaudio,
    speakers, or audio clips. In that case methods report that playback was skipped.
    """

    def __init__(self, base_path: str = "audio_clips"):
        self.base_path = base_path
        self.voice_responses = {
            "greeting": ["greeting_1.wav", "greeting_2.wav"],
            "encouragement": ["encourage_1.wav", "encourage_2.wav"],
            "calming": ["calming_1.wav", "calming_2.wav"],
            "crisis": ["crisis_1.wav", "crisis_2.wav"],
        }
        self.genres = {
            "ambient": {"freq_range": (100, 300), "tempo": 60},
            "classical": {"freq_range": (200, 500), "tempo": 80},
            "nature": {"freq_range": (50, 200), "tempo": 50},
        }
        self.distress_level = None  # unknown until the person says how they feel
        self.audio_enabled = _audio_available()
        print("[Zenisys] ZenisysSound initialized.")

    def play_voice_clip(self, category: str) -> bool:
        clips = self.voice_responses.get(category, [])
        if not clips:
            print(f"[Zenisys] No clips found for category: {category!r}")
            return False
        selected_clip = random.choice(clips)
        full_path = os.path.join(self.base_path, category, selected_clip)
        return play_audio(full_path, wait=True)

    def play_voice(self, category: str) -> bool:
        return self.play_voice_clip(category)

    def generate_therapeutic_sound(self, genre: str = "ambient", duration: int = 5) -> bool:
        if not _ensure_mixer():
            print(f"[Zenisys] Audio unavailable; {genre} tone skipped for {duration}s.")
            return False

        genre = genre.lower()
        params = self.genres.get(genre, self.genres["ambient"])
        freq_min, freq_max = params["freq_range"]
        # Unknown distress uses the middle of the range (a tone choice only;
        # it is not a reading of the person).
        level = self.distress_level if self.distress_level is not None else 5
        freq = freq_min + (freq_max - freq_min) * (1 - level / 10)
        sample_rate = 44100
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        base_wave = 0.5 * np.sin(2 * np.pi * freq * t)
        overtone = 0.2 * np.sin(2 * np.pi * (freq * 2) * t)
        audio = ((base_wave + overtone) * 32767).astype(np.int16)
        stereo_audio = np.column_stack((audio, audio))
        sound = pygame.sndarray.make_sound(stereo_audio)
        sound.play()
        pygame.time.wait(int(duration * 1000))
        return True

    def detect_distress(self, face_data=None, voice_data=None, user_input: Optional[str] = None):
        """Distress from 0 to 10, read from the person's own words by
        zenisys_feelings.py. Returns None when it is unknown: no words, or
        words that do not say how the person feels. It never makes up a
        number. (face_data and voice_data are accepted for older callers;
        they are not read here.)"""
        self.distress_level = distress_of(user_input) if user_input else None
        return self.distress_level

    def adjust_soundscape(self, emotional_score):
        severity = emotional_score.get("severity", 5) if isinstance(emotional_score, dict) else 5
        self.distress_level = max(0, min(10, int(severity)))
        return {"status": "adjusted", "distress_level": self.distress_level}

    def trigger_scene(self, emotional_score, culture_profile: str = "unknown"):
        category = emotional_score.get("category", "neutral") if isinstance(emotional_score, dict) else "neutral"
        return {"status": "scene_selected", "emotion": category, "culture": culture_profile}

    async def therapy_session(self, genre: str = "ambient", duration: int = 5,
                              user_input: Optional[str] = None,
                              interactive: bool = False):
        """One short session. On a server, pass the person's words as
        user_input. Only when interactive=True (running this file yourself)
        does it ask in the console. It never stops a server to wait for
        typing."""
        if user_input is None and interactive:
            try:
                user_input = input("How are you feeling? ")
            except Exception:
                user_input = None
        if user_input is None:
            return {"status": "needs_input", "prompt": "How are you feeling?"}
        level = self.detect_distress(user_input=user_input)
        if level is not None and level > 7:
            clip = "calming"
        elif level is not None and level > 4:
            clip = "encouragement"
        else:
            clip = "greeting"
        played_clip = self.play_voice_clip(clip)
        played_tone = self.generate_therapeutic_sound(genre=genre, duration=duration)
        return {"status": "done", "distress_level": level, "clip": clip,
                "clip_played": played_clip, "tone_played": played_tone}


ZenisysVoiceEngine = ZenisysSound


async def main():
    engine = ZenisysSound()
    print(await engine.therapy_session(genre="nature", duration=5, interactive=True))


if platform.system() == "Emscripten":
    asyncio.ensure_future(main())
elif __name__ == "__main__":
    asyncio.run(main())
