"""Checks for the December 15 2026 voices for many backgrounds and languages.
Run from the repo folder:  python -m unittest tests/test_voice_library.py -v"""

import json
import os
import sys
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "core"))
sys.path.insert(0, str(HERE))

import human_voice as hv  # noqa: E402
import voice_library as vl  # noqa: E402
from test_voice import Base, _Resp, _http_error, VOICES  # noqa: E402


def V(vid, gender, accent="american", name=None, **kw):
    d = {"voice_id": vid, "public_owner_id": "own_" + vid, "name": name or vid.title(),
         "gender": gender, "accent": accent, "descriptive": "calm", "use_case": "conversational",
         "category": "professional", "usage_character_count_1y": 1000,
         "preview_url": "https://storage.googleapis.com/x/" + vid + ".mp3"}
    d.update(kw)
    return d


ACCENTS = {"en": [{"accent": "african-american", "name": "African American"},
                  {"accent": "british", "name": "British"},
                  {"accent": "jamaican", "name": "Jamaican"},
                  {"accent": "tamil", "name": "Tamil"}],
           "es": [{"accent": "mexican", "name": "Mexican"}, {"accent": "castilian", "name": "Castilian"}]}


def shared_pool(q):
    lang, g, acc = q.get("language", [""])[0], q.get("gender", [""])[0], q.get("accent", [None])[0]
    strict = "min_notice_period_days" in q
    out = []
    if lang == "en":
        if acc == "tamil" and g == "female":       # only a woman: group left out
            out.append(V("tamil-female-0", g, "tamil"))
        for a in ("african-american", "british", "jamaican"):
            if acc and acc != a:
                continue
            # the Jamaican man is found only by the looser second search
            if a == "jamaican" and g == "male" and strict:
                continue
            for i in range(3):
                out.append(V(f"{a}-{g}-{i}", g, a, name=f"N{i}"))
            out.append(V(f"{a}-{g}-bad", g, a, descriptive="comedy character voice",
                         usage_character_count_1y=10**9))
            out.append(V(f"{a}-{g}-mod", g, a, live_moderation_enabled=True, usage_character_count_1y=10**9))
            out.append(V(f"{a}-{g}-rate", g, a, rate=2, usage_character_count_1y=10**9))
    elif lang == "es":
        for a in ("mexican", "castilian"):
            for i in range(4):
                out.append(V(f"es-{a}-{g}-{i}", g, a))
    elif lang == "hr":                               # Bosnian borrows from Croatian
        for i in range(5):
            out.append(V(f"hr-{g}-{i}", g, "", name=f"Dr. Ivan{i} Horvat", language="hr"))
        # an American speaker who can also speak Croatian is not Croatian
        out.append(V(f"us-speaks-hr-{g}", g, "american", language="en", usage_character_count_1y=10**9))
    elif lang == "fil" and g == "female":           # only women: balance trims to none
        out.append(V("fil-female-0", g, ""))
    return out


class TestLibrary(Base):
    def lib_fake(self, tts=None):
        def urlopen(req, timeout=0):
            url = req.full_url if hasattr(req, "full_url") else req
            self.calls.append((req.get_method(), url, req.data))
            u = urllib.parse.urlparse(url)
            q = urllib.parse.parse_qs(u.query)
            if u.path == "/v1/voices/accents":
                return _Resp(json.dumps({"accents": [
                    {"accent": a["accent"], "name": a["name"], "language": q["language"][0]}
                    for a in ACCENTS.get(q["language"][0], [])]}).encode())
            if u.path == "/v1/shared-voices":
                self.assertEqual(q["include_custom_rates"], ["false"])
                self.assertEqual(q["include_live_moderated"], ["false"])
                self.assertIn(q.get("min_notice_period_days", ["30"]), (["30"],))
                return _Resp(json.dumps({"voices": shared_pool(q)}).encode())
            if u.path == "/v1/voices":
                return _Resp(json.dumps(VOICES).encode())
            if "/text-to-speech/" in u.path:
                vid = u.path.split("/text-to-speech/")[1]
                if tts:
                    r = tts(vid)
                    if r is not None:
                        raise r
                return _Resp(b"MP3", {"history-item-id": "h-" + vid})
            if u.path.startswith("/v1/voices/add/"):
                return _Resp(b'{"voice_id":"x"}')
            if "/v1/history/" in u.path:
                if req.get_method() == "GET":
                    raise _http_error(url, 400, '{"detail":{"status":"invalid_id"}}')
                return _Resp(b"{}")
            raise AssertionError(url)
        return urlopen

    def build(self):
        with mock.patch.object(vl.urllib.request, "urlopen", self.lib_fake()):
            self.assertTrue(vl.build())
        return vl.catalog()["langs"]

    def test_english_women_and_men_balanced_per_accent(self):
        langs = self.build()
        en = langs["en"]
        for acc, each in (("african-american", 2), ("british", 2), ("jamaican", 1)):
            vs = [v for v in en if v["accent"] == acc]
            self.assertEqual(sum(v["gender"] == "female" for v in vs), each, acc)
            self.assertEqual(sum(v["gender"] == "male" for v in vs), each, acc)

    def test_caricature_moderated_and_extra_cost_voices_left_out(self):
        ids = {v["id"] for vs in self.build().values() for v in vs}
        self.assertFalse([i for i in ids if i.endswith(("-bad", "-mod", "-rate"))])

    def test_other_language_spread_across_its_accents(self):
        es = self.build()["es"]
        self.assertEqual(sum(v["gender"] == "female" for v in es), 4)
        self.assertEqual(sum(v["gender"] == "male" for v in es), 4)
        self.assertEqual({v["accent"] for v in es}, {"mexican", "castilian"})
        self.assertIn("Mexican", {v["group"] for v in es})

    def test_saved_on_disk_and_survives_restart(self):
        self.build()
        with open(vl.CATALOG_FILE) as f:
            self.assertTrue(json.load(f)["langs"]["en"])
        vl._catalog = None
        self.assertTrue(vl.catalog()["langs"]["en"])

    def test_list_offers_groups_and_both_genders(self):
        self.build()
        with mock.patch.object(hv.urllib.request, "urlopen", self.lib_fake()):
            d = hv.list_voices("en")
        groups = {v["group"] for v in d["voices"]}
        self.assertTrue({"African American", "British", "Jamaican", "American"} <= groups)
        aa = [v for v in d["voices"] if v["group"] == "African American"]
        self.assertEqual(aa[0]["gender"], "female")
        g_order = [v["group"].lower() for v in d["voices"]]
        self.assertEqual(g_order, sorted(g_order))
        with mock.patch.object(hv.urllib.request, "urlopen", self.lib_fake()):
            es = hv.list_voices("es")["voices"]
        self.assertEqual(len(es), 8)          # Spanish gets its own native voices
        with mock.patch.object(hv.urllib.request, "urlopen", self.lib_fake()):
            self.assertEqual(hv.list_voices("to")["voices"], [])   # Tongan: device voice

    def test_hidden_voice_never_offered(self):
        langs = self.build()
        vid = langs["es"][0]["id"]
        vl.set_hidden(vid, True)
        with mock.patch.object(hv.urllib.request, "urlopen", self.lib_fake()):
            self.assertNotIn(vid, [v["id"] for v in hv.list_voices("es")["voices"]])
        vl.set_hidden(vid, False)
        with mock.patch.object(hv.urllib.request, "urlopen", self.lib_fake()):
            self.assertIn(vid, [v["id"] for v in hv.list_voices("es")["voices"]])

    def test_library_voice_speaks_in_its_language(self):
        langs = self.build()
        vid = langs["es"][0]["id"]
        with mock.patch.object(hv.urllib.request, "urlopen", self.lib_fake()):
            out = hv.synthesize("Estoy aquí contigo.", vid, "es")
        self.assertEqual(out["provider"], "elevenlabs")
        tts = [c for c in self.calls if "/text-to-speech/" in c[1]]
        self.assertIn(vid, tts[0][1])
        self.assertEqual(json.loads(tts[0][2])["language_code"], "es")

    def test_voice_not_usable_directly_is_saved_then_used(self):
        langs = self.build()
        vid = langs["en"][0]["id"]
        state = {"added": False}
        orig = self.lib_fake

        def tts(v):
            if v == vid and not state["added"]:
                return _http_error("u", 400, '{"detail":{"status":"voice_not_found"}}')
            return None
        fake = orig(tts)

        def urlopen(req, timeout=0):
            if "/v1/voices/add/" in req.full_url:
                state["added"] = True
            return fake(req, timeout)
        with mock.patch.object(hv.urllib.request, "urlopen", urlopen):
            out = hv.synthesize("Hello.", vid, "en")
        self.assertEqual(out["provider"], "elevenlabs")
        self.assertTrue(state["added"])
        self.assertNotIn(vid, vl.choices()["broken"])

    def test_voice_that_never_works_is_set_aside_and_default_speaks(self):
        langs = self.build()
        vid = langs["en"][0]["id"]

        def tts(v):
            if v == vid:
                return _http_error("u", 404, '{"detail":{"status":"voice_not_found"}}')
            return None
        with mock.patch.object(hv.urllib.request, "urlopen", self.lib_fake(tts)):
            out = hv.synthesize("Hello.", vid, "en")
            self.assertEqual(out["provider"], "elevenlabs")      # the default voice spoke
            self.assertIn(vid, vl.choices()["broken"])
            self.assertNotIn(vid, [v["id"] for v in hv.list_voices("en")["voices"]])
        self.assertFalse(hv._is_down("elevenlabs"))

    def test_empty_library_keeps_old_list(self):
        self.build()
        before = vl.catalog()["langs"]["en"]

        def empty(req, timeout=0):
            return _Resp(b'{"voices":[],"accents":[]}')
        with mock.patch.object(vl.urllib.request, "urlopen", empty):
            vl.build()
        self.assertEqual(vl.catalog()["langs"]["en"], before)

    def test_word_filter(self):
        ok = V("a", "female", descriptive="warm", description="speaks for herself, calm")
        self.assertTrue(vl.acceptable(ok))
        for bad in ("ghetto voice", "funny accent", "exaggerated accent", "seductive", "whisper asmr",
                    "a kid voice", "character for games"):
            self.assertFalse(vl.acceptable(V("b", "male", description=bad)), bad)
        self.assertFalse(vl.acceptable(V("c", "male", category="famous")))
        self.assertFalse(vl.acceptable(V("d", "female", category="generated")))   # made up, not a real person
        self.assertTrue(vl.acceptable(V("e", "female", category="high_quality")))

    def test_clean_names(self):
        self.assertEqual(vl._clean_name("Dan - African American calm & friendly"), "Dan")
        self.assertEqual(vl._clean_name("Maria Elena"), "Maria")          # first name only
        self.assertEqual(vl._clean_name("Dr Kendall"), "Kendall")         # no titles
        self.assertEqual(vl._clean_name("Dr. Tosin"), "Tosin")
        self.assertEqual(vl._clean_name("Mr Reyes"), "Reyes")
        self.assertEqual(vl._clean_name("Ladypatty"), "Patty")
        self.assertEqual(vl._clean_name("Blondie"), "")                   # looks, not a name
        self.assertEqual(vl._clean_name("Cobracal"), "")
        e = vl.entry(V("x", "female", "", name="Blondie", descriptive="warm"), "en", "", "Voice")
        self.assertEqual(e["label"], "Warm woman")
        self.assertEqual(e["group"], "English")                           # empty group named

    def test_every_group_balanced_and_lone_groups_left_out(self):
        en = self.build()["en"]
        self.assertNotIn("tamil", {v["accent"] for v in en})
        jm = [v for v in en if v["accent"] == "jamaican"]                # found by the 2nd search
        self.assertEqual(sorted(v["gender"] for v in jm), ["female", "male"])
        women = sum(v["gender"] == "female" for v in en)
        self.assertEqual(women, sum(v["gender"] == "male" for v in en))

    def test_language_with_no_voices_borrows_nearest(self):
        langs = self.build()
        bs = langs["bs"]
        self.assertEqual(sum(v["gender"] == "female" for v in bs), 4)
        self.assertEqual(sum(v["gender"] == "male" for v in bs), 4)
        self.assertEqual({v["group"] for v in bs}, {"Croatian"})
        self.assertTrue(all(not v["label"].startswith("Dr") for v in bs))
        self.assertFalse([v for v in bs if v["id"].startswith("us-speaks")])
        self.assertEqual(langs.get("tl"), [])                             # no lone women

    def test_old_list_rebuilt_when_the_way_of_choosing_changes(self):
        vl._catalog = {"built": time.time(), "langs": {"en": []}}
        started = []
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "k"}), \
                mock.patch.object(vl, "AUTOSTART", True), \
                mock.patch.object(vl.threading, "Thread",
                                  lambda **kw: type("T", (), {"start": lambda s: started.append(1)})()):
            vl.refresh_if_due()
            self.assertEqual(started, [1])
            vl._catalog["v"] = vl.CATALOG_VERSION
            vl.refresh_if_due()
            self.assertEqual(started, [1])

    def test_preview_only_from_known_hosts(self):
        self.build()
        vid = vl.catalog()["langs"]["en"][0]["id"]
        class R(_Resp):
            def read(self, n=None):
                return self._b
        with mock.patch.object(vl.urllib.request, "urlopen", lambda r, timeout=0: R(b"MP3")):
            self.assertEqual(vl.preview_audio(vid), b"MP3")
            vl.find(vid)["preview"] = "https://evil.example.com/x.mp3"
            self.assertIsNone(vl.preview_audio(vid))


if __name__ == "__main__":
    unittest.main()
