"""Checks for the December 14 2026 voice fix (the voice choice kept the same
voice, and the first voice service had been retired).
Run from the repo folder:  python -m unittest tests/test_voice.py -v"""

import io
import json
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "core"))

import human_voice as hv  # noqa: E402


class _Resp:
    def __init__(self, body=b"", headers=None):
        self._b = body
        self.headers = headers or {}

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _http_error(url, code, msg="{}"):
    return urllib.error.HTTPError(url, code, "err", {}, io.BytesIO(msg.encode()))


VOICES = {"voices": [
    {"voice_id": "loud1", "name": "Max", "category": "premade",
     "labels": {"gender": "male", "description": "intense", "use_case": "announcer"}},
    {"voice_id": "warmF", "name": "Sarah", "category": "premade",
     "labels": {"gender": "female", "description": "soft", "use_case": "calm narration"}},
    {"voice_id": "warmM", "name": "Brian", "category": "premade",
     "labels": {"gender": "male", "description": "warm", "accent": "american"}},
]}


class Base(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "k"}, clear=False)
        self.env.start()
        os.environ.pop("OPENAI_API_KEY", None)
        os.environ.pop("HUME_API_KEY", None)
        hv._down_until.clear()
        hv._last_reason.clear()
        hv._eleven_voice_cache = None
        self.calls = []

    def tearDown(self):
        self.env.stop()


class TestVoices(Base):
    def fake(self, tts_status=200, list_status=200):
        def urlopen(req, timeout=0):
            url = req.full_url if hasattr(req, "full_url") else req
            self.calls.append((req.get_method(), url, req.data))
            if "/v1/voices" in url:
                if list_status != 200:
                    raise _http_error(url, list_status, '{"detail":{"status":"invalid_api_key"}}')
                return _Resp(json.dumps(VOICES).encode())
            if "/text-to-speech/" in url:
                if tts_status != 200:
                    raise _http_error(url, tts_status, '{"detail":"quota_exceeded"}')
                return _Resp(b"MP3", {"history-item-id": "h1"})
            if "/v1/history/" in url:
                return _Resp(b"{}")
            raise AssertionError(url)
        return urlopen

    def test_hume_is_no_longer_used(self):
        os.environ["HUME_API_KEY"] = "old"
        self.assertEqual(hv.voice_provider(), "elevenlabs")

    def test_choice_reaches_service(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake()):
            out = hv.synthesize("I am here with you.", "warmM", "en")
        self.assertEqual(out.get("provider"), "elevenlabs")
        tts = [c for c in self.calls if "/text-to-speech/" in c[1]]
        self.assertIn("/text-to-speech/warmM", tts[0][1])
        body = json.loads(tts[0][2])
        self.assertEqual(body["model_id"], hv.ELEVEN_MODEL)
        self.assertEqual(body["language_code"], "en")

    def test_different_choices_give_different_voices(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake()):
            hv.synthesize("one", "warmF", "en")
            hv.synthesize("two", "warmM", "en")
        ids = [c[1].split("/text-to-speech/")[1].split("?")[0] for c in self.calls if "/text-to-speech/" in c[1]]
        self.assertEqual(ids, ["warmF", "warmM"])

    def test_languages_passed(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake()):
            for site, code in (("uk", "uk"), ("ru", "ru"), ("bs", "bs"), ("tl", "fil")):
                self.calls.clear()
                hv.synthesize("text", "", site)
                body = json.loads([c for c in self.calls if "/text-to-speech/" in c[1]][0][2])
                self.assertEqual(body["language_code"], code)

    def test_tongan_stays_on_device(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake()):
            out = hv.synthesize("text", "", "to")
        self.assertTrue(out.get("use_browser"))

    def test_list_is_warm_first_and_balanced(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake()):
            d = hv.list_voices("en")
        ids = [v["id"] for v in d["voices"]]
        self.assertEqual(d["provider"], "elevenlabs")
        self.assertEqual(ids[0], "warmF")
        self.assertLess(ids.index("warmM"), ids.index("loud1"))

    def test_broken_service_offers_no_human_voices(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake(list_status=401)):
            d = hv.list_voices("en")
        self.assertEqual(d["voices"], [])
        self.assertIsNone(hv.voice_provider())

    def test_out_of_credits_falls_back_and_is_set_aside(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake(tts_status=401)):
            out = hv.synthesize("hello", "warmF", "en")
            self.assertTrue(out.get("use_browser"))
            n = len(self.calls)
            hv.synthesize("hello again", "warmF", "en")
        self.assertEqual(len(self.calls), n)   # not asked again while set aside
        self.assertEqual(hv.list_voices("en")["voices"], [])

    def test_history_is_cleared_for_privacy(self):
        with mock.patch.object(hv.urllib.request, "urlopen", self.fake()):
            hv.synthesize("private words", "warmF", "en")
            import time
            for _ in range(50):
                if any(c[0] == "DELETE" for c in self.calls):
                    break
                time.sleep(0.01)
        self.assertTrue(any(c[0] == "DELETE" and c[1].endswith("/v1/history/h1") for c in self.calls))

    def test_bad_model_tries_next(self):
        seen = []

        def urlopen(req, timeout=0):
            url = req.full_url
            if "/text-to-speech/" in url:
                body = json.loads(req.data)
                seen.append(body["model_id"])
                if body["model_id"] != hv.ELEVEN_FALLBACK_MODEL:
                    raise _http_error(url, 400, '{"detail":"model not available"}')
                return _Resp(b"MP3", {})
            return _Resp(b"{}")
        with mock.patch.object(hv.urllib.request, "urlopen", urlopen):
            out = hv.synthesize("hi", "warmF", "en")
        self.assertEqual(out.get("provider"), "elevenlabs")
        self.assertEqual(seen[-1], hv.ELEVEN_FALLBACK_MODEL)

    def test_no_key_uses_device(self):
        os.environ.pop("ELEVENLABS_API_KEY", None)
        self.assertTrue(hv.synthesize("hi").get("use_browser"))
        self.assertEqual(hv.list_voices("en")["voices"], [])


if __name__ == "__main__":
    unittest.main()
