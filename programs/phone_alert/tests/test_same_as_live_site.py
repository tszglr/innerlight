"""Proof that the phone alert on its own gives the same answers as inside the live site."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import phone_alert
app = phone_alert.create_app(data_dir=tempfile.mkdtemp())
door = app.extensions["phone_alert"]
def rules(a):
    return sorted((str(r), tuple(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in a.url_map.iter_rules() if str(r).startswith("/api/alert"))
out["same_web_addresses"] = rules(live.app) == rules(app) and len(rules(app)) >= 9
out["same_readiness"] = live._founder_alert_readiness() == door.readiness()
lc, sc = live.app.test_client(), app.test_client()
for path in ("/api/alert/ready", "/api/alert/status/nope", "/api/alert/test/nope"):
    a, b = lc.get(path), sc.get(path)
    out["same_answer_signed_out " + path] = (a.status_code, a.get_json(silent=True)) == (b.status_code, b.get_json(silent=True))
lc.post("/admin/login", data={"username": "founder", "password": "test-admin-key"})
with sc.session_transaction() as s:
    s["founder_ok"] = True
for path in ("/api/alert/ready", "/api/alert/status/nope", "/api/alert/test/nope"):
    a, b = lc.get(path), sc.get(path)
    out["same_answer_signed_in " + path] = (a.status_code, a.get_json(silent=True)) == (b.status_code, b.get_json(silent=True))
a = lc.post("/api/alert/code/nope", json={"code": "123"}); b = sc.post("/api/alert/code/nope", json={"code": "123"})
out["same_answer_unknown_alert_code"] = (a.status_code, a.get_json(silent=True)) == (b.status_code, b.get_json(silent=True))
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_phone_alert_matches_live(self):
        import tempfile, os
        f = os.path.join(tempfile.mkdtemp(), "alerts.json")
        for k, v in run_live(DRIVER, {"FOUNDER_ALERT_FILE": f}).items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
