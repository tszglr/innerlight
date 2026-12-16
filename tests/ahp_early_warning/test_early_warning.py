"""Checks for the AHP early warning intelligence indicator.

Run:  python tools/run_early_warning.py test
Only kev_real_subset.json is real data; every madeup_ file is a made-up
example shaped like the real source (see fixtures/made_up_note.txt).
"""

import json
import os
import shutil
import sys
import tempfile
import time
import types
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "core"))

import ahp_early_warning as ew  # noqa: E402
from ahp_early_warning import engine, posture, sources, store  # noqa: E402

FX = os.path.join(HERE, "fixtures")
NOW = datetime(2026, 12, 16, 17, 0, tzinfo=timezone.utc)
REQ = os.path.join(HERE, "fixtures", "requirements_live.txt")


def fx(name, mode="r"):
    with open(os.path.join(FX, name), mode) as f:
        return f.read()


def kev_real():
    return sources.parse_kev(json.loads(fx("kev_real_subset.json")))


def osv_flask(running="3.1.3"):
    v = json.loads(fx("madeup_osv_flask.json"))
    return [sources.parse_osv_vuln(v, "flask", running)], {"checked": 4}


def none():
    return [], {}


def fail():
    raise sources.SourceError("unreachable in test")


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.environ.pop("EW_SECRET", None)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def run_check(self, fetchers, now=NOW, epss=None, **kw):
        return ew.check(self.dir, REQ, fetchers=fetchers, now=now,
                        epss_fetch=epss or (lambda c: {}), env={}, use_installed=False, **kw)


class TestSources(Base):
    def test_real_kev_reads(self):
        sigs, meta = kev_real()
        self.assertEqual(meta["count"], 141)
        self.assertTrue(all(s["kind"] == "exploited" and s["cves"] for s in sigs))

    def test_feed_keeps_only_cyber_headlines_and_drops_unsafe_links(self):
        items = sources.parse_rss(fx("madeup_axios.xml", "rb"), "axios", "news", keep_all=False)
        titles = [i["title"] for i in items]
        self.assertEqual(len(items), 3)
        self.assertFalse(any("park" in t for t in titles))
        scr = [i for i in items if "scrypt" in i["title"]][0]
        self.assertEqual(scr["link"], "")  # http link refused

    def test_entity_bomb_refused(self):
        with self.assertRaises(sources.SourceError):
            sources.parse_rss(fx("madeup_bomb.xml", "rb"), "x", "news", True)

    def test_only_https_is_read(self):
        with self.assertRaises(sources.SourceError):
            sources.http_get("http://example.com/feed")

    def test_threatfox_keeps_only_sure_valid_addresses(self):
        items = sources.parse_threatfox(json.loads(fx("madeup_threatfox.json")))
        self.assertEqual([i["extra"]["ip"] for i in items], ["203.0.113.7"])

    def test_threatfox_off_without_key(self):
        os.environ.pop("EW_ABUSECH_KEY", None)
        with self.assertRaises(sources.SourceError):
            sources.fetch_threatfox()

    def test_epss_reads(self):
        e = sources.parse_epss(json.loads(fx("madeup_epss.json")))
        self.assertAlmostEqual(e["CVE-2099-0001"]["epss"], 0.43)


class TestDecisions(Base):
    def test_real_kev_alone_is_calm_today(self):
        r = self.run_check({"cisa-kev": kev_real})
        self.assertEqual(r["level"], 1, r["reasons"])

    def test_flask_real_case_fixed_version_set_aside(self):
        # Real case: Flask CVE-2026-27205 was fixed in 3.1.3, which InnerLight runs.
        v = {"id": "GHSA-68rp-wp8r-4726", "aliases": ["CVE-2026-27205"], "summary": "Flask issue",
             "published": "2026-02-21", "affected": [{"package": {"name": "flask"},
             "ranges": [{"events": [{"introduced": "0"}, {"fixed": "3.1.3"}]}]}]}
        sig = sources.parse_osv_vuln(v, "flask", "3.1.3")
        inv = ew.inventory.build(REQ, {}, False)
        self.assertEqual(engine.relate(sig, inv)["tie"], "none")
        sig2 = sources.parse_osv_vuln(v, "flask", "3.1.2")
        self.assertEqual(engine.relate(sig2, inv)["tie"], "direct")

    def test_direct_weakness_likely_attacked_is_severe_with_steps(self):
        calls = []
        r = self.run_check({"cisa-kev": kev_real, "osv": osv_flask},
                           epss=lambda c: sources.parse_epss(json.loads(fx("madeup_epss.json"))),
                           on_severe=lambda res: calls.append(res["level"]))
        self.assertEqual(r["level"], 4, r["reasons"])
        self.assertTrue(any("Update flask from 3.1.3 to 3.1.4" in a["step"] for a in r["actions"]))
        self.assertEqual(calls, [4])
        # The phone is told once, not on every check.
        r2 = self.run_check({"cisa-kev": kev_real, "osv": osv_flask},
                            epss=lambda c: sources.parse_epss(json.loads(fx("madeup_epss.json"))),
                            now=NOW + timedelta(hours=1), on_severe=lambda res: calls.append(9))
        self.assertEqual(calls, [4])
        self.assertEqual(r2["posture"]["check_every_min"], 15)

    def test_breach_of_service_we_use_with_passwords_is_act(self):
        r = self.run_check({"hibp": lambda: (sources.parse_hibp(json.loads(fx("madeup_hibp.json"))), {})})
        acts = [i for i in r["items"] if i["tie"]["tie"] == "account"]
        self.assertEqual(len(acts), 1)  # old render breach is history; unrelated shop ignored
        self.assertEqual(acts[0]["decision"]["outcome"], "Act")
        self.assertTrue(any("github password" in a["step"] for a in r["actions"]))

    def test_news_about_ahp_method_is_attend(self):
        news = lambda: (sources.parse_rss(fx("madeup_axios.xml", "rb"), "axios", "news", False), {})
        r = self.run_check({"axios": news})
        self.assertEqual(r["level"], 3, r["reasons"])
        m = [i for i in r["items"] if i["tie"]["tie"] == "method"]
        self.assertEqual(m[0]["tie"]["matches"], ["scrypt"])

    def test_nvidia_theft_news_is_context_not_alarm(self):
        items = sources.parse_rss(fx("madeup_axios.xml", "rb"), "axios", "news", False)
        nv = [i for i in items if "Nvidia" in i["title"]][0]
        inv = ew.inventory.build(REQ, {}, False)
        self.assertEqual(engine.relate(nv, inv)["tie"], "none")

    def test_surge_math(self):
        self.assertLess(engine.poisson_tail(20, 7.0), 0.001)
        self.assertGreater(engine.poisson_tail(8, 7.0), 0.2)
        today = NOW.date()
        sigs = [{"date": (today - timedelta(days=d)).isoformat()} for d in range(7, 35)]
        sigs += [{"date": (today - timedelta(days=d % 7)).isoformat()} for d in range(25)]
        s = engine.surge(sigs, today)
        self.assertTrue(s["surge"])
        self.assertEqual(engine.raw_level([], {"exploited": s}, False)[0], 2)


class TestGuard(Base):
    def test_level_goes_up_at_once_and_down_one_step_after_calm_day(self):
        sev = {"cisa-kev": kev_real, "osv": osv_flask}
        epss = lambda c: sources.parse_epss(json.loads(fx("madeup_epss.json")))
        self.assertEqual(self.run_check(sev, epss=epss)["level"], 4)
        calm = {"cisa-kev": kev_real}
        self.assertEqual(self.run_check(calm, now=NOW + timedelta(hours=2))["level"], 4)
        self.assertEqual(self.run_check(calm, now=NOW + timedelta(hours=23))["level"], 4)
        self.assertEqual(self.run_check(calm, now=NOW + timedelta(hours=27))["level"], 3)
        self.assertEqual(self.run_check(calm, now=NOW + timedelta(hours=40))["level"], 3)
        self.assertEqual(self.run_check(calm, now=NOW + timedelta(hours=52))["level"], 2)
        self.assertEqual(self.run_check(calm, now=NOW + timedelta(hours=77))["level"], 1)

    def test_outage_keeps_last_good_copy_then_losing_sight_raises_care(self):
        self.run_check({"cisa-kev": kev_real})
        r = self.run_check({"cisa-kev": fail}, now=NOW + timedelta(hours=3))
        self.assertFalse(r["sources"]["cisa-kev"]["ok"])
        self.assertFalse(r["blind"])
        self.assertEqual(r["level"], 1)
        r = self.run_check({"cisa-kev": fail}, now=NOW + timedelta(hours=60))
        self.assertTrue(r["blind"])
        self.assertEqual(r["level"], 2)

    def test_list_that_shrinks_sharply_is_not_trusted(self):
        self.run_check({"cisa-kev": kev_real})
        small = lambda: (kev_real()[0][:20], {"count": 20})
        r = self.run_check({"cisa-kev": small}, now=NOW + timedelta(hours=1))
        self.assertFalse(r["sources"]["cisa-kev"]["ok"])
        self.assertIn("shrank", r["sources"]["cisa-kev"]["note"])

    def test_tampered_saved_file_is_refused_and_raises_care(self):
        self.run_check({"cisa-kev": kev_real})
        p = store.path(self.dir)
        w = json.load(open(p))
        w["body"] = w["body"].replace('"level": 1', '"level": 1 ')
        json.dump(w, open(p, "w"))
        self.assertEqual(ew.current(self.dir)["level"], 2)
        r = self.run_check({"cisa-kev": kev_real}, now=NOW + timedelta(hours=1))
        self.assertEqual(r["saved_file"], "tampered")
        self.assertEqual(r["level"], 2)

    def test_crisis_help_is_never_tightened(self):
        for s in ("checkin", "connect", "voice", "dg", "memsave", "memresume", "trackplay",
                  "poolc", "bio", "voicestatus"):
            self.assertNotIn(s, posture.TIGHTEN_SCOPES)
        for lvl in (1, 2, 3, 4):
            self.assertTrue(posture.describe_automatic(lvl))

    def test_speed_on_full_real_catalog(self):
        p = "/tmp/kev.json"
        if not os.path.exists(p):
            self.skipTest("full catalog not downloaded")
        full = sources.parse_kev(json.load(open(p)))
        t = time.time()
        self.run_check({"cisa-kev": lambda: full})
        self.assertLess(time.time() - t, 3.0)


class TestPlug(Base):
    """The site plug-in, driven through a small stand-in for the web framework
    (the real framework is not installed here)."""

    def setUp(self):
        super().setUp()
        fl = types.ModuleType("flask")
        self.session = {}
        self.req = types.SimpleNamespace(path="/", remote_addr="1.2.3.4")
        fl.session = self.session
        fl.request = self.req
        fl.jsonify = lambda d: ("json", d)
        fl.redirect = lambda u: ("redirect", u)
        sys.modules["flask"] = fl
        import importlib
        from ahp_early_warning import plug
        importlib.reload(plug)
        self.plug = plug
        self.routes, self.before = {}, []
        app = types.SimpleNamespace()
        app.route = lambda path, methods=None: (lambda f: self.routes.setdefault(path, f))
        app.before_request = lambda f: self.before.append(f) or f
        self.calls = []

        def rate_ok(scope, limit, window):
            self.calls.append((scope, limit))
            return True
        self.G = {"_DATA_DIR": self.dir, "_rate_ok": rate_ok, "_client_ip": lambda: self.req.remote_addr,
                  "_has_admin_access": lambda: bool(self.session.get("founder_ok")),
                  "__file__": os.path.join(self.dir, "core", "app.py")}
        orig = plug.threading.Thread
        plug.threading.Thread = lambda **kw: types.SimpleNamespace(start=lambda: None)
        plug.register_early_warning(app, self.G)
        plug.threading.Thread = orig

    def tearDown(self):
        sys.modules.pop("flask", None)
        super().tearDown()

    def set_level(self, level, ips=()):
        store.save(self.dir, {"last": {"level": level, "ioc_ips": list(ips), "checked_at": "x"}})
        # force the 30-second cache to refresh
        for cell in self.G["_early_warning_current"].__closure__ or []:
            v = cell.cell_contents
            if isinstance(v, dict) and "at" in v:
                v["at"] = 0

    def test_pages_are_founder_only(self):
        self.assertEqual(self.routes["/api/admin/early-warning"]()[1], 403)
        self.assertEqual(self.routes["/admin/early-warning"]()[0], "redirect")
        self.session["founder_ok"] = True
        self.set_level(3)
        html = self.routes["/admin/early-warning"]()
        self.assertIn("Level 3: Raised", html)

    def test_limits_tighten_only_on_non_crisis_forms(self):
        self.set_level(4)
        self.G["_rate_ok"]("join", 5, 3600)
        self.G["_rate_ok"]("checkin", 40, 3600)
        self.assertEqual(self.calls, [("join", 2), ("checkin", 40)])

    def test_attacker_address_turned_away_only_from_guarded_paths(self):
        self.set_level(3, ["203.0.113.7"])
        self.req.remote_addr = "203.0.113.7"
        self.req.path = "/api/join"
        self.assertEqual(self.before[0]()[1], 403)
        for p in ("/api/checkin", "/api/connect/request", "/", "/api/voice/speak"):
            self.req.path = p
            self.assertIsNone(self.before[0](), p)
        self.set_level(2, ["203.0.113.7"])
        self.req.path = "/api/join"
        self.assertIsNone(self.before[0]())

    def test_severe_pauses_temporary_admins_and_shortens_founder_sign_in(self):
        self.set_level(4)
        self.req.path = "/admin"
        self.session["team_scope"] = "admin"
        self.assertEqual(self.before[0]()[1], 403)
        self.session.clear()
        self.session["founder_ok"] = True
        self.assertIsNone(self.before[0]())
        self.session["ew_signed_at"] = time.time() - 3 * 3600
        self.assertEqual(self.before[0](), ("redirect", "/admin"))
        self.assertNotIn("founder_ok", self.session)

    def test_a_broken_saved_reading_never_blocks_anyone(self):
        with open(store.path(self.dir), "w") as f:
            f.write("not json")
        for cell in self.G["_early_warning_current"].__closure__ or []:
            v = cell.cell_contents
            if isinstance(v, dict) and "at" in v:
                v["at"] = 0
        self.req.path = "/api/checkin"
        self.assertIsNone(self.before[0]())
        self.assertTrue(self.G["_rate_ok"]("checkin", 40, 3600))


if __name__ == "__main__":
    unittest.main(verbosity=2)
