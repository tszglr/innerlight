"""The attorney package, Dec 25 2026: the founder chooses every record, chosen
cases, or single records. The package must hold exactly what was chosen,
refuse anything that is not well formed, and never be kept by a cache."""
import json
import os
import sys
import tempfile
import unittest

_TMP = tempfile.mkdtemp()
os.environ.setdefault("SECURITY_LOG_FILE", os.path.join(_TMP, "sec.jsonl"))
os.environ.setdefault("ADMIN_KEY", "test-admin-key-for-package")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))
import axiom_harmony_unified_app as A  # noqa: E402

A._rdap_owner = lambda ip: {}   # no network lookups in tests
A._rdns = lambda ip: ""


def _write(ip, path, reason="honeypot:wp-admin"):
    with A.app.test_request_context(path, headers={"CF-Connecting-IP": ip, "X-Forwarded-For": ip},
                                    environ_base={"REMOTE_ADDR": ip}):
        A._security_log(reason, path=path)


class PackageChoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        open(A._SECURITY_LOG_FILE, "w").close()
        for i in range(3):
            _write("45.33.32.156", "/wp-admin/a%d" % i)
        for i in range(2):
            _write("185.220.101.4", "/.git/config%d" % i)
        _write("185.220.101.4", "/admin", reason="admin-login-ok")
        cls.recs = [json.loads(x) for x in open(A._SECURITY_LOG_FILE) if x.strip()]
        cls.c = A.app.test_client()
        with cls.c.session_transaction() as s:
            s["founder_ok"] = True

    def ips(self):
        return {r["ip"] for r in self.recs}

    def test_records_were_written(self):
        self.assertEqual(len(self.recs), 6)
        self.assertTrue(all(len(r.get("hash", "")) == 64 for r in self.recs))

    def test_signed_out_is_sent_away(self):
        r = A.app.test_client().get("/watch/legal/package")
        self.assertEqual(r.status_code, 302)

    def test_everything_and_no_cache(self):
        r = self.c.get("/watch/legal/package")
        self.assertEqual(r.status_code, 200)
        self.assertIn("no-store", r.headers.get("Cache-Control", ""))
        body = r.get_data(as_text=True)
        self.assertIn("all cases", body)
        self.assertNotIn("/admin</td>", body)  # a sign-in stays out unless chosen

    def test_one_record(self):
        one = self.recs[1]
        r = self.c.post("/watch/legal/package", data={"rec": one["hash"][:16], "cases": "1"})
        body = r.get_data(as_text=True)
        self.assertIn(one["hash"], body)
        for other in self.recs:
            if other is not one:
                self.assertNotIn(other["hash"], body)
        self.assertIn("1 record you chose", body)
        self.assertIn("Case 1", body)

    def test_several_records_across_cases(self):
        pick = [self.recs[0], self.recs[4]]
        r = self.c.post("/watch/legal/package", data={"rec": ",".join(x["hash"][:16] for x in pick), "cases": "1,2"})
        body = r.get_data(as_text=True)
        for x in pick:
            self.assertIn(x["hash"], body)
        self.assertNotIn(self.recs[2]["hash"], body)
        self.assertIn("Cases 1, 2", body)

    def test_whole_case_by_span(self):
        a = [x for x in self.recs if x["ip"] == "45.33.32.156"]
        r = self.c.post("/watch/legal/package", data={"span": "45.33.32.156~%s~%s" % (a[0]["ts"], a[-1]["ts"])})
        body = r.get_data(as_text=True)
        for x in a:
            self.assertIn(x["hash"], body)
        for x in self.recs:
            if x["ip"] != "45.33.32.156":
                self.assertNotIn(x["hash"], body)

    def test_a_chosen_sign_in_goes_in(self):
        s = self.recs[5]
        body = self.c.post("/watch/legal/package", data={"rec": s["hash"][:16]}).get_data(as_text=True)
        self.assertIn(s["hash"], body)

    def test_bad_values_are_ignored(self):
        body = self.c.post("/watch/legal/package", data={
            "rec": "<script>,zzzz,12", "span": "not-an-ip~2026~2027,1.2.3.4~<b>~x", "cases": "-1,abc",
            "back": "\"><script>alert(1)</script>"}).get_data(as_text=True)
        self.assertNotIn("<script>alert(1)", body)
        self.assertIn("all cases", body)  # nothing valid was chosen, so it is the full package


if __name__ == "__main__":
    unittest.main()
