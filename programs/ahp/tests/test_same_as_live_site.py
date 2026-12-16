"""Proof that AHP-on-its-own gives the same results as AHP inside the live site.

Run with the InnerLight repository's path in INNERLIGHT_REPO (and Flask
installed). It loads the real main file and compares, both ways. Skipped
when the repository is not there, so AHP's own checks never need it.
"""
import os
import subprocess
import sys
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("INNERLIGHT_REPO", "") or (str(ROOT.parent.parent) if (ROOT.parent.parent / "core" / "axiom_harmony_unified_app.py").exists() else "")

DRIVER = r'''
import json, os, sys
sys.path.insert(0, os.path.join(REPO, "core")); sys.path.insert(0, REPO); sys.path.insert(0, ROOT)
import axiom_harmony_unified_app as live
import ahp_save_codes as live_codes
import ahp
out = {}
scopes = ["memory", "case", "profile", "handoff", "creator-imprint", "audit-probe"]
out["same_key_text"] = all(live.encryption_key(s) == ahp.keys.encryption_key(s) for s in scopes)
data = {"story": "I felt calmer after the music", "n": [1, 2, 3]}
ok1 = all(ahp.unlock(s, live.encrypt_payload(s, data)) == data for s in scopes)
ok2 = all(live.decrypt_payload(s, ahp.lock(s, data)) == data for s in scopes)
out["live_opens_alone_and_back"] = ok1 and ok2
ck = live_codes.code_key(live_codes.new_code())
sec = "save-code-secret"
out["save_codes_both_ways"] = (ahp.save_codes.open_story(ck, live_codes.lock_story(ck, data, sec), sec) == data and
                               live_codes.open_story(ck, ahp.save_codes.lock_story(ck, data, sec), sec) == data and
                               ahp.save_codes.index_of(ck, sec) == live_codes.index_of(ck, sec))
print(json.dumps(out))
'''


@unittest.skipUnless(REPO and Path(REPO, "core", "axiom_harmony_unified_app.py").exists(), "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def run_case(self, extra_env):
        env = {k: v for k, v in os.environ.items() if k not in ("AHP_DATA_SECRET", "AHP_PEPPER", "ADMIN_KEY")}
        env.update({"ADMIN_KEY": "test-admin-key", "AHP_KEEP_DATA": "0"}, **extra_env)
        code = "REPO=%r; ROOT=%r\n" % (REPO, str(ROOT)) + DRIVER
        p = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd="/tmp")
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        res = json.loads(p.stdout.strip().splitlines()[-1])
        for k, v in res.items():
            self.assertTrue(v, k)

    def test_with_admin_key_only(self):
        self.run_case({})

    def test_with_data_secret_and_pepper_as_live_today(self):
        self.run_case({"AHP_DATA_SECRET": "a-data-secret", "AHP_PEPPER": "a-pepper"})


if __name__ == "__main__":
    unittest.main()
