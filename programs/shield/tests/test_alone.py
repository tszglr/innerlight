import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import il_shield  # noqa: E402


class Alone(unittest.TestCase):
    def test_self_check(self):
        for name, ok in il_shield.self_check():
            self.assertTrue(ok, name)

    def test_slow_down_grows_then_caps(self):
        h = il_shield.HostileTracker()
        waits = []
        for _ in range(4):
            h.flag("8.8.8.8", "x", now=1000.0)
            waits.append(h.verdict("8.8.8.8", now=1000.0))
        self.assertEqual(waits, [("slow", 0.5), ("slow", 1.0), ("slow", 1.5), ("slow", 2.0)])
        h.flag("8.8.8.8", "x", now=1000.0)
        self.assertEqual(h.verdict("8.8.8.8", now=1059.0)[0], "block")
        self.assertEqual(h.verdict("8.8.8.8", now=1061.0), ("slow", 2.5))

    def test_lockout_capped_at_fifteen_minutes(self):
        h = il_shield.HostileTracker()
        for _ in range(40):
            rec = h.flag("9.9.9.9", "x", now=0.0)
        self.assertEqual(rec["block_until"], 900.0)

    def test_evidence_resumes_after_restart(self):
        p = os.path.join(tempfile.mkdtemp(), "sec.jsonl")
        a = il_shield.SecurityLog(p)
        a.append("one", "/a", "GET", "1.1.1.1")
        b = il_shield.SecurityLog(p)
        b.append("two", "/b", "GET", "1.1.1.1")
        self.assertEqual(b.verify(), (True, None))

    def test_evidence_never_fills_the_disk(self):
        p = os.path.join(tempfile.mkdtemp(), "sec.jsonl")
        s = il_shield.SecurityLog(p, max_lines=10)
        for i in range(11):
            s.append("r%d" % i, "/x", "GET", "1.1.1.1")
        with open(p) as f:
            self.assertEqual(len(f.read().splitlines()), 5)
        self.assertEqual(s.verify(), (True, None))

    def test_loads_with_nothing_else(self):
        code = ("import sys; sys.path.insert(0, %r); import il_shield; "
                "bad=[m for m in sys.modules if m.split('.')[0] in ('flask','werkzeug','axiom_harmony_unified_app')]; "
                "print('OK' if not bad else bad)") % str(ROOT)
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
        self.assertEqual(p.stdout.strip(), "OK", p.stderr)


if __name__ == "__main__":
    unittest.main()
