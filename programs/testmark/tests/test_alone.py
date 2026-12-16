import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import il_testmark  # noqa: E402


class Alone(unittest.TestCase):
    def test_self_check(self):
        for name, ok in il_testmark.self_check():
            self.assertTrue(ok, name)

    def test_each_start_gets_a_new_secret(self):
        self.assertNotEqual(il_testmark.TestMarker().token, il_testmark.TestMarker().token)

    def test_loads_with_nothing_else(self):
        code = ("import sys; sys.path.insert(0, %r); import il_testmark; "
                "bad=[m for m in sys.modules if m.split('.')[0] in ('flask','werkzeug','axiom_harmony_unified_app')]; "
                "print('OK' if not bad else bad)") % str(ROOT)
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
        self.assertEqual(p.stdout.strip(), "OK", p.stderr)


if __name__ == "__main__":
    unittest.main()
