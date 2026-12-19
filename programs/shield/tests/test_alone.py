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

    def test_evidence_never_fills_the_disk_and_is_never_lost(self):
        import gzip
        d = tempfile.mkdtemp()
        p = os.path.join(d, "sec.jsonl")
        s = il_shield.SecurityLog(p, max_bytes=600000)
        arcs, n = [], 0
        while not arcs and n < 20000:                    # write until the first archive is made
            s.append("r%d" % n, "/x", "GET", "1.1.1.1")
            n += 1
            if n % 50 == 0 or os.path.getsize(p) < 300000:
                arcs = [x for x in os.listdir(d) if x.startswith("innerlight_security-archive-")]
        self.assertTrue(arcs)
        with open(p) as f:
            kept = f.read().splitlines()
        old = sum(len(gzip.open(os.path.join(d, a), "rt", encoding="utf-8").read().splitlines()) for a in arcs)
        self.assertEqual(old + len(kept), n)             # nothing thrown away
        self.assertLess(os.path.getsize(p), 600000)
        self.assertEqual(s.verify(), (True, None))

    def test_good_sign_ins_are_kept_but_not_counted_as_attacks(self):
        s = il_shield.SecurityLog(os.path.join(tempfile.mkdtemp(), "sec.jsonl"))
        s.append("team-sign-in", "/team/x", "GET", "1.1.1.1", fields={"who": "helper"})
        s.append("honeypot:dotenv", "/.env", "GET", "1.1.1.1")
        self.assertEqual(s.counts["attacks"], 1)
        self.assertEqual(s.verify(), (True, None))

    def test_loads_with_nothing_else(self):
        code = ("import sys; sys.path.insert(0, %r); import il_shield; "
                "bad=[m for m in sys.modules if m.split('.')[0] in ('flask','werkzeug','axiom_harmony_unified_app')]; "
                "print('OK' if not bad else bad)") % str(ROOT)
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
        self.assertEqual(p.stdout.strip(), "OK", p.stderr)


if __name__ == "__main__":
    unittest.main()
