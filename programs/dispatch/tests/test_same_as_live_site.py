"""Proof that the dispatch engine on its own answers exactly like the live site, and stays switched off."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import dispatch
app = dispatch.create_app()
lc, sc = live.app.test_client(), app.test_client()
def ask(c, how, path):
    r = getattr(c, how)(path, json={}) if how == "post" else c.get(path)
    return r.status_code, r.get_json(silent=True)
paths = [("get","/api/admin/dispatch")]
out["same_answers_signed_out"] = all(ask(lc, h, p) == ask(sc, h, p) for h, p in paths)
lc.post("/admin/login", data={"username": "founder", "password": "test-admin-key"})
with sc.session_transaction() as s:
    s["founder_ok"] = True
out["same_answers_founder"] = all(ask(lc, h, p) == ask(sc, h, p) for h, p in paths)
out["still_switched_off"] = not dispatch.get_status().get("active")
out["engine_copied_exactly"] = open(dispatch.engine.__file__, "rb").read() == open(os.path.join(REPO, "core", "dispatch_engine.py"), "rb").read()
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_matches_live(self):
        for k, v in run_live(DRIVER).items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
