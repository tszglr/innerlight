"""Proof that the storage home reads and writes exactly like the live site, both ways."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import sqlite3, il_storage
out["same_home"] = il_storage.data_home() == live._DATA_DIR
out["same_file_name"] = os.path.basename(live._LIVE_DB_PATH) == il_storage.LIVE_DB_NAME
d = tempfile.mkdtemp()
live._LIVE_DB_PATH = os.path.join(d, "innerlight_live.db")
s = il_storage.LiveStore(live._LIVE_DB_PATH)
live._live_set("t:x", {"n": 1, "word": "calm"})
out["standalone_reads_live"] = s.get("t:x") == {"n": 1, "word": "calm"}
s.set("t:y", [1, "é", None])
out["live_reads_standalone"] = live._live_get("t:y") == [1, "é", None]
out["same_listing"] = live._live_all("t:") == s.all("t:") == {"x": {"n": 1, "word": "calm"}, "y": [1, "é", None]}
out["same_missing_answer"] = live._live_get("t:none", "d") == s.get("t:none", "d") == "d"
s.cleanup("t:", -1)
out["standalone_clear_seen_by_live"] = live._live_all("t:") == {}
def schema(p):
    c = sqlite3.connect(p); r = sorted(x[0] for x in c.execute("select sql from sqlite_master where type='table'") if x[0]); c.close(); return r
a = os.path.join(d, "a.db"); b = os.path.join(d, "b.db")
live._LIVE_DB_PATH = a; live._live_set("k", 1)
il_storage.LiveStore(b).set("k", 1)
out["same_tables"] = schema(a) == schema(b)
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_storage_matches_live(self):
        for k, v in run_live(DRIVER).items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
