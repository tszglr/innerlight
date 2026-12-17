"""Proof that demonstration mode on its own matches the live site, and that a
real visitor can never see sample providers."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import inspect, demo_mode
src = open(os.path.join(REPO, "core", "axiom_harmony_unified_app.py"), encoding="utf-8").read()
mine = open(demo_mode.__file__, encoding="utf-8").read()
out["copied_word_for_word"] = all(inspect.getsource(f) in mine for f in (live._demo_token, live._demo_sides, live._inject_demo))
out["banner_word_for_word"] = demo_mode.BANNER_HTML == live._DEMO_BANNER_HTML
out["same_link_token"] = demo_mode.demo_token() == live._demo_token() and len(demo_mode.demo_token()) == 40
from flask import Flask
probe = Flask("probe"); probe.secret_key = "x"
for raw in (None, True, [], ["clinical"], ["legal", "bogus"], "clinical", 5, ["clinical", "legal"]):
    with probe.test_request_context():
        from flask import session
        if raw is not None: session["demo_mode"] = raw
        a, b = live._demo_sides(), demo_mode.sides()
    out["same_sides_%r" % (raw,)] = a == b
pages = ["<html><body class='x'>hi</body></html>", "no body tag", "<body>a</body><body>b</body>"]
out["same_page_changes"] = all(live._inject_demo(p) == demo_mode.inject(p) for p in pages)
app = demo_mode.create_app(sample_roles=lambda: dict(live._vetting_sample_roles()))
def walk(c):
    seq = []
    for how, path, body in [("get","/api/admin/demo",None),("post","/api/admin/demo",{"on":True,"side":"legal"}),
                            ("get","/api/admin/demo",None),("post","/api/admin/demo",{"on":True,"side":"zzz"}),
                            ("get","/api/admin/demo",None),("post","/api/admin/demo",{}),("get","/api/admin/demo",None),
                            ("get","/demo/wrong",None),("get","/demo/" + live._demo_token(),None),("get","/api/admin/demo",None),
                            ("get","/demo/exit",None),("get","/api/admin/demo",None)]:
        r = c.post(path, json=body) if how == "post" else c.get(path)
        seq.append([r.status_code, r.get_json(silent=True), r.headers.get("Location"), r.get_data(as_text=True) if r.status_code == 404 else ""])
    return seq
lc, sc = live.app.test_client(), app.test_client()
out["same_signed_out"] = walk(lc) == walk(sc)
lc2, sc2 = live.app.test_client(), app.test_client()
lc2.post("/admin/login", data={"username": "founder", "password": "test-admin-key"})
with sc2.session_transaction() as s:
    s["founder_ok"] = True
out["same_founder"] = walk(lc2) == walk(sc2)
real_l, real_s = live.app.test_client(), app.test_client()
la = real_l.get("/api/providers/available").get_json()
out["real_visitor_never_sees_samples"] = not la.get("sample") and not real_s.get("/api/providers/available").get_json().get("sample")
dl, ds = live.app.test_client(), app.test_client()
dl.get("/demo/" + live._demo_token()); ds.get("/demo/" + live._demo_token())
out["same_sample_answer"] = dl.get("/api/providers/available").get_json() == ds.get("/api/providers/available").get_json()
out["reads_the_same_file"] = demo_mode.sample_roles_from_file(live._ONCALL_DB_FILE) == live._vetting_sample_roles()
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_matches_live(self):
        res = run_live(DRIVER, {"ONCALL_DB_FILE": "/tmp/il_demo_test_oncall.db"})
        self.assertGreaterEqual(len(res), 15)
        for k, v in res.items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
