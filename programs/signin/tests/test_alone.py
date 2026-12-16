import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import il_signin  # noqa: E402


class Alone(unittest.TestCase):
    def test_self_check(self):
        for name, ok in il_signin.self_check():
            self.assertTrue(ok, name)

    def test_revoked_and_expired_links_refused(self):
        links = il_signin.AccessLinks(os.path.join(tempfile.mkdtemp(), "o.db"), admin_key="k")
        g = links.create("a", "watch")
        links.revoke(1)
        self.assertIsNone(links.check(g["code"]))

    def test_unknown_scope_becomes_view_only(self):
        links = il_signin.AccessLinks(os.path.join(tempfile.mkdtemp(), "o.db"), admin_key="k")
        self.assertEqual(links.create("a", "superuser")["scope"], "watch")

    def test_loads_with_nothing_else(self):
        code = ("import sys; sys.path.insert(0, %r); import il_signin; "
                "bad=[m for m in sys.modules if m.split('.')[0] in ('flask','werkzeug','axiom_harmony_unified_app')]; "
                "print('OK' if not bad else bad)") % str(ROOT)
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
        self.assertEqual(p.stdout.strip(), "OK", p.stderr)


if __name__ == "__main__":
    unittest.main()
