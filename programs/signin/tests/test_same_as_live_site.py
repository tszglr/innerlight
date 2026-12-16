"""Proof that founder sign-in decides exactly like the live site."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import il_signin
from flask import session
out["same_session_secret"] = il_signin.founder_session_secret() == live.app.secret_key
c = live.app.test_client()
good = c.post("/admin/login", data={"username": "founder", "password": "test-admin-key"})
out["right_key_signs_in_both"] = good.status_code == 302 and il_signin.check_founder_login("founder", "test-admin-key")
c2 = live.app.test_client()
bad = c2.post("/admin/login", data={"username": "founder", "password": "nope"}, environ_base={"REMOTE_ADDR": "4.4.4.4"})
out["wrong_key_refused_by_both"] = bad.status_code == 401 and not il_signin.check_founder_login("founder", "nope")
bad_user = c2.post("/admin/login", data={"username": "Founder", "password": "test-admin-key"}, environ_base={"REMOTE_ADDR": "4.4.4.5"})
out["wrong_name_refused_by_both"] = bad_user.status_code == 401 and not il_signin.check_founder_login("Founder", "test-admin-key")
same = []
for s in [{}, {"founder_ok": True}, {"team_scope": "watch"}, {"team_scope": "watch+study"}, {"team_scope": "admin"}, {"team_scope": "other"}]:
    with live.app.test_request_context("/"):
        session.update(s)
        same.append((live._has_admin_access(), live._has_watch_access(), live._has_study_access()) ==
                    (il_signin.has_admin_access(s), il_signin.has_watch_access(s), il_signin.has_study_access(s)))
out["same_room_rules_every_case"] = all(same)
d = tempfile.mkdtemp()
live._ONCALL_DB_FILE = os.path.join(d, "innerlight_oncall.db")
links = il_signin.AccessLinks(live._ONCALL_DB_FILE)
g = links.create("Ms. Rivera", "watch+study", days=3)
out["live_accepts_standalone_link"] = live._grant_check(g["code"]) == "watch+study" and live._grant_label(g["code"]) == "Ms. Rivera"
with c.session_transaction() as sx:
    pass
r = c.post("/api/admin/grants", json={"label": "Dev", "scope": "admin", "days": 400})
j = r.get_json()
out["standalone_accepts_live_link"] = r.status_code == 200 and links.check(j["code"]) == "admin" and links.label(j["code"]) == "Dev"
out["same_90_day_cap"] = j["days"] == il_signin.AccessLinks(os.path.join(d, "x.db")).create("x", "admin", days=400)["days"] == 90
out["same_link_fingerprint"] = live._grant_hash("abc") == il_signin.grant_hash("abc")
gid = [x for x in c.get("/api/admin/grants").get_json().get("grants", []) if x.get("label") == "Dev"]
links.revoke(gid[0]["id"] if gid else 2)
out["standalone_revoke_seen_by_live"] = live._grant_check(j["code"]) is None
out["unknown_link_refused_by_both"] = live._grant_check("nope") is None and links.check("nope") is None
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_signin_matches_live(self):
        for k, v in run_live(DRIVER).items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
