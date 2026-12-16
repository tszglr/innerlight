import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import il_storage  # noqa: E402


class Alone(unittest.TestCase):
    def test_self_check(self):
        for name, ok in il_storage.self_check():
            self.assertTrue(ok, name)

    def test_loads_with_nothing_else(self):
        code = ("import sys; sys.path.insert(0, %r); import il_storage; "
                "bad=[m for m in sys.modules if m.split('.')[0] in ('flask','werkzeug','axiom_harmony_unified_app','numpy')]; "
                "print('OK' if not bad else bad)") % str(ROOT)
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
        self.assertEqual(p.stdout.strip(), "OK", p.stderr)

    def test_home_rule(self):
        d = tempfile.mkdtemp()
        self.assertEqual(il_storage.data_home(d, "/tmp"), d)
        self.assertEqual(il_storage.data_home(os.path.join(d, "missing"), "/tmp"), "/tmp")

    def test_two_workers_share_one_truth(self):
        p = os.path.join(tempfile.mkdtemp(), "live.db")
        a, b = il_storage.LiveStore(p), il_storage.LiveStore(p)
        a.set("w:1", "from a")
        self.assertEqual(b.get("w:1"), "from a")


if __name__ == "__main__":
    unittest.main()
