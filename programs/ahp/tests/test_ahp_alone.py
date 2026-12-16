"""AHP on its own: checks that need nothing from InnerLight."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import ahp  # noqa: E402
from ahp.omega.omega_lock import AxiomHarmonyProtocol as Omega  # noqa: E402
from ahp.omega.sharing import AxiomHarmonySharing  # noqa: E402

BI = "07/12/1975+2025-03-31 14:33:45.273849"   # the sample birth input used to make the fixtures
FIX = HERE / "fixtures"


class Alone(unittest.TestCase):
    def test_loads_with_nothing_else_from_innerlight(self):
        code = ("import sys; sys.path.insert(0, %r); import ahp, ahp.omega; "
                "bad=[m for m in sys.modules if m.split('.')[0] in "
                "('flask','werkzeug','numpy','axiom_harmony_unified_app','ahp_encryption','zenisys_core')]; "
                "print(','.join(bad))") % str(ROOT)
        out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "")

    def test_self_check_command(self):
        out = subprocess.run([sys.executable, "-m", "ahp", "check"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_lock_and_unlock_round_trip(self):
        rec = ahp.lock("memory", {"story": "hello"}, "s3cret")
        self.assertEqual(ahp.unlock("memory", rec, "s3cret"), {"story": "hello"})
        self.assertEqual(rec["version"], "AHP-AES256-GCM-scrypt-v2")

    def test_wrong_secret_and_wrong_purpose_refused(self):
        rec = ahp.lock("memory", "x", "s3cret")
        # Same as the live site: a record that does not open gives back nothing.
        self.assertIsNone(ahp.unlock("memory", rec, "other"))
        self.assertIsNone(ahp.unlock("case", rec, "s3cret"))
        # The standalone front door says so plainly.
        with self.assertRaises(ahp.Refused):
            ahp.open_or_refuse("memory", rec, "other")
        with self.assertRaises(ahp.Refused):
            ahp.open_or_refuse("case", rec, "s3cret")

    def test_command_lock_then_unlock(self):
        env = dict(os.environ, AHP_DATA_SECRET="cmd-secret")
        locked = subprocess.run([sys.executable, "-m", "ahp", "lock", "--scope", "memory", "--text", "plain words"],
                                cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout.strip()
        opened = subprocess.run([sys.executable, "-m", "ahp", "unlock", "--scope", "memory", "--text", locked],
                                cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(opened, "plain words")
        self.assertNotIn("plain words", locked)

    def test_save_codes_round_trip(self):
        sc = ahp.save_codes
        ck = sc.code_key(sc.new_code())
        enc = sc.lock_story(ck, {"s": 1}, "secret-a")
        self.assertEqual(sc.open_story(ck, enc, "secret-a"), {"s": 1})
        self.assertNotEqual(sc.index_of(ck, "secret-a"), ck)


class OmegaLock(unittest.TestCase):
    """The founder's Omega lock, inside the AHP program, opens records made before."""
    def test_records_made_on_a_utc_server_open(self):
        d = json.loads((FIX / "before_fix_utc_server.json").read_text())
        self.assertEqual(Omega(BI)._decrypt_segment(d["records"]["notes"]), "private note one")

    def test_records_made_on_a_pacific_computer_open(self):
        d = json.loads((FIX / "before_fix_pacific_computer.json").read_text())
        self.assertEqual(Omega(BI)._decrypt_segment(d["records"]["notes"]), "private note one")

    def test_older_cbc_records_open(self):
        older = json.loads((FIX / "before_fix_older_cbc_pacific.json").read_text())
        self.assertEqual(Omega(BI)._decrypt_segment(older[0]), "older note 0")

    def test_share_package_opens(self):
        d = json.loads((FIX / "before_fix_utc_server.json").read_text())
        got = AxiomHarmonySharing(BI).receive_shared_package(d["share"]["package"], d["share"]["share_key"])
        self.assertEqual(got["decrypted_records"], {"notes": "shared note"})

    def test_new_omega_record_round_trip(self):
        o = Omega(BI)
        self.assertEqual(o._decrypt_segment(o._encrypt_segment("hi")), "hi")

    def test_the_two_locks_do_not_open_each_other(self):
        rec = ahp.lock("memory", "main lock text", "07/12/1975")
        with self.assertRaises(Exception):
            Omega(BI)._decrypt_segment(json.dumps(rec))


if __name__ == "__main__":
    unittest.main()
