import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Alone(unittest.TestCase):
    def test_starts_without_the_main_program(self):
        code = ("import sys; sys.path.insert(0, %r); import phone_alert; app = phone_alert.create_app(); "
                "bad=[m for m in sys.modules if m.split('.')[0] in ('axiom_harmony_unified_app','founder_alert','exigent_engine','dispatch_engine','test_lab','numpy')]; "
                "print('OK' if not bad else bad)") % str(ROOT)
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd="/tmp")
        self.assertEqual(p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr, "OK", p.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()
