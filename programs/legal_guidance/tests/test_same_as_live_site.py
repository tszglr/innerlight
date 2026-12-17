"""Proof that legal guidance and CRASH / VEIL on their own match the live site."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import inspect, legal_guidance as lg
import innerlight_system, legal_guidance_engine
here = os.path.dirname(lg.__file__)
out["engine_copied_byte_for_byte"] = open(os.path.join(here, "engine.py"), "rb").read() == open(os.path.join(REPO, "core", "legal_guidance_engine.py"), "rb").read()
mine = open(os.path.join(here, "veil.py"), encoding="utf-8").read()
for f in (live.draft_legal_response, live.fingerprint, live.utc_now, innerlight_system.InnerLightSystem._legal_activation, innerlight_system.InnerLightSystem._fingerprint):
    out["copied " + f.__name__] = inspect.getsource(f) in mine
sysrc = open(os.path.join(REPO, "core", "innerlight_system.py"), encoding="utf-8").read()
i = sysrc.index("    LEGAL_TERMS = ["); out["copied LEGAL_TERMS"] = sysrc[i:sysrc.index("    def __init__(self):", i)] in mine
texts = ["My landlord wants to evict me", "I was fired after asking for an accommodation", "police stopped me", "custody hearing next week",
         "the pharmacy denied my medication", "hello", "", "I can't pay my debt collector and immigration scares me", "x" * 5000]
out["same_issues_and_guidance"] = all(json.dumps(live.detect_legal_issues(t), sort_keys=True) == json.dumps(lg.detect_legal_issues(t), sort_keys=True)
    and json.dumps(live.generate_legal_guidance(live.detect_legal_issues(t)), sort_keys=True) == json.dumps(lg.generate_legal_guidance(lg.detect_legal_issues(t)), sort_keys=True) for t in texts)
v = lg.VEIL()
pays = [({"legal_issue": "school denied my daughter's 504 plan"}, ""), ({}, "insurance denied my claim"), ({}, "just sad"),
        ({"legal_issue": "  "}, "court date"), ({"legal_issue": "housing", "location": "NC"}, "")]
out["same_activation"] = all(live.innerlight_system.legal_activation(p, m) == v.legal_activation(p, m) for p, m in pays)
app = lg.create_app()
lc, sc = live.app.test_client(), app.test_client()
def norm(r):
    j = r.get_json(silent=True)
    if isinstance(j, dict) and "letter" in j:
        j = dict(j); j.pop("draft_id", None)
    return [r.status_code, j if j is not None else r.get_data(as_text=True)[:0]]
bodies = [{"issue": "Pharmacy denied my prescription", "jurisdiction": "Santa Clara County", "channel": "County Health"},
          {"issue": "   "}, {}, {"issue": "My son's school ignored his IEP " * 10}, {"issue": 42, "jurisdiction": None}]
out["same_drafts"] = all(norm(lc.post("/api/legal/draft", json=b)) == norm(sc.post("/api/legal/draft", json=b)) for b in bodies)
out["same_bad_body"] = lc.post("/api/legal/draft", data="not json").status_code == sc.post("/api/legal/draft", data="not json").status_code
out["nothing_saved_by_default"] = lg.keep_nothing() and live.KEEP_NOTHING
out["same_saving_place_rule"] = str(lg.db_path()) == str(live.DB_PATH)
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_matches_live(self):
        res = run_live(DRIVER)
        self.assertGreaterEqual(len(res), 12)
        for k, v in res.items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
