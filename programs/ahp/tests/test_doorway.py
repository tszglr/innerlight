"""The AHP doorway: AHP is the built-in lock, other locks only by name."""
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("ADMIN_KEY", "test-admin-key")
import ahp  # noqa: E402
from ahp import doorway  # noqa: E402


class Doorway(unittest.TestCase):
    def test_ahp_is_built_in_and_its_records_are_unchanged(self):
        rec = doorway.seal("case:abc", {"n": 1})
        self.assertEqual(doorway.sealed_by(rec), "ahp")
        self.assertNotIn("sealed_by", rec)                      # the same record shape the live site keeps
        self.assertEqual(ahp.unlock("case:abc", rec), {"n": 1})  # opens with AHP's own front door
        self.assertEqual(doorway.open("case:abc", ahp.lock("case:abc", "x")), "x")

    def test_wrong_purpose_or_change_is_refused(self):
        rec = doorway.seal("case:abc", "secret words")
        with self.assertRaises(ahp.Refused):
            doorway.open("case:xyz", rec)
        bad = dict(rec)
        bad["encrypted"] = bad["encrypted"][:-4] + ("AAAA" if bad["encrypted"][-4:] != "AAAA" else "BBBB")
        with self.assertRaises(doorway.Refused):
            doorway.open("case:abc", bad)

    def test_another_lock_by_name_only(self):
        doorway.register(doorway.OtherLock("plain-test", lambda s, d: json.dumps(d), lambda s, x: json.loads(x)))
        self.assertEqual(doorway.locks()[0], "ahp")
        rec = doorway.seal("music:list", [1, 2], using="plain-test")
        self.assertEqual(doorway.sealed_by(rec), "plain-test")
        self.assertEqual(doorway.open("music:list", rec), [1, 2])
        with self.assertRaises(doorway.Refused):
            doorway.open("music:other", rec)
        with self.assertRaises(doorway.Refused):
            doorway.seal("x", 1, using="no-such-lock")
        with self.assertRaises(doorway.Refused):
            doorway.open("x", {"sealed_by": "no-such-lock", "scope": "x", "sealed": "1"})

    def test_ahp_can_never_be_replaced(self):
        with self.assertRaises(ValueError):
            doorway.OtherLock("ahp", lambda s, d: d, lambda s, x: x)


if __name__ == "__main__":
    unittest.main()
