"""A kept legal draft is sealed by AHP before it is saved."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = r'''
import os, sqlite3, json, legal_guidance as lg
d = lg.make_draft("The pharmacy denied my prescription and I live in California", "California")
row = sqlite3.connect(os.environ["AHP_UNIFIED_DB"]); row.row_factory = sqlite3.Row
r = row.execute("SELECT * FROM legal_drafts").fetchone()
raw = r["draft_json"]
opened = lg.open_kept_draft(r)
print(json.dumps({"no_words_readable": "pharmacy" not in raw.lower() and "prescription" not in raw.lower(),
                  "sealed_by_ahp": lg.doorway.sealed_by(json.loads(raw)) == "ahp",
                  "opens_to_the_same_draft": opened["letter"] == d["letter"] and opened["title"] == d["title"],
                  "wrong_draft_refused": _refused(lambda: lg.doorway.open("legal-draft:other", json.loads(raw)))}))
'''
CODE = "def _refused(f):\n    try:\n        f(); return False\n    except Exception:\n        return True\n" + CODE


class SealedByAhp(unittest.TestCase):
    def test_kept_draft_is_sealed(self):
        db = os.path.join(tempfile.mkdtemp(), "drafts.db")
        env = dict(os.environ, AHP_KEEP_DATA="1", AHP_UNIFIED_DB=db, ADMIN_KEY="test-admin-key",
                   PYTHONPATH=str(ROOT))
        p = subprocess.run([sys.executable, "-c", CODE], capture_output=True, text=True, env=env, cwd=tempfile.gettempdir())
        self.assertEqual(p.returncode, 0, p.stderr[-800:])
        import json
        for k, v in json.loads(p.stdout.strip().splitlines()[-1]).items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
