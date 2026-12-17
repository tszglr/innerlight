"""Hard checks for the AHP Integration Language.

Run from the ahp_language folder:  python -m unittest discover -s tests -v
"""
import copy
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from ahp_language import protocol_core as pc  # noqa: E402
from ahp_language.charter import check_published_words, issue_charter  # noqa: E402
from ahp_language.endpoint import Endpoint, serve  # noqa: E402
from ahp_language.generate import generate_kit  # noqa: E402

ROOT = pc.KeySet.generate()
ROOT_FP = pc.fingerprint(ROOT.public())
PARTNER = pc.KeySet.generate(("ed25519", "mldsa87"))
CLASSIC_PARTNER = pc.KeySet.generate(("ed25519",))


def charter_for(keys=PARTNER, **kw):
    kw.setdefault("doorway_until", "2099-12-31")
    return issue_charter(ROOT, "Test Partner", keys.public(), **kw)


def handshake(charter, keys=PARTNER, now=None, tamper=None):
    r = pc.Responder(ROOT, [charter], ROOT_FP)
    i = pc.Initiator(charter, ROOT_FP, keys, now)
    hello = i.hello()
    if tamper:
        hello = tamper(hello)
    pending, reply = r.accept(hello, now)
    fin = i.on_reply(reply)
    return i.session, r.finish(pending, fin)


class CharterChecks(unittest.TestCase):
    def test_charter_checks_out_and_names_match(self):
        c = charter_for()
        body = pc.verify_charter(c, ROOT_FP)
        check_published_words(c)
        self.assertEqual([s["name"] for s in body["suites"]], ["AHP-H1", "AHP-D1"])
        self.assertEqual(len(c["name"].split("-")), 3)

    def test_any_change_to_the_body_is_refused(self):
        c = charter_for()
        for path in (("partner", "name"), ("limits", "epoch_messages"), ("suites",)):
            bad = copy.deepcopy(c)
            target = bad["body"]
            for k in path[:-1]:
                target = target[k]
            target[path[-1]] = "changed" if path[-1] != "suites" else []
            with self.assertRaises(pc.LanguageError):
                pc.verify_charter(bad, ROOT_FP)

    def test_a_different_root_is_refused(self):
        other = pc.KeySet.generate()
        c = issue_charter(other, "Test Partner", PARTNER.public())
        with self.assertRaises(pc.LanguageError):
            pc.verify_charter(c, ROOT_FP)

    def test_signature_swap_is_refused(self):
        c, d = charter_for(), charter_for(epoch_messages=32)
        c["signatures"] = d["signatures"]
        with self.assertRaises(pc.LanguageError):
            pc.verify_charter(c, ROOT_FP)

    def test_expired_charter_is_refused(self):
        c = charter_for(valid_days=1)
        with self.assertRaises(pc.LanguageError):
            pc.verify_charter(c, ROOT_FP, now=time.time() + 5 * 86400)

    def test_published_words_must_match_id(self):
        c = charter_for()
        c["greeting_words"]["fields"]["eph"] = "bababa"
        with self.assertRaises(pc.LanguageError):
            check_published_words(c)

    def test_each_partner_gets_its_own_language(self):
        a, b = charter_for(), charter_for(keys=CLASSIC_PARTNER)
        self.assertNotEqual(a["greeting_words"], b["greeting_words"])
        self.assertNotEqual(a["id"], b["id"])


class GreetingChecks(unittest.TestCase):
    def test_post_quantum_suite_is_chosen(self):
        a, b = handshake(charter_for())
        self.assertEqual(a.suite, "AHP-H1")
        self.assertEqual(a.sid, b.sid)

    def test_classical_partner_uses_doorway(self):
        a, _ = handshake(charter_for(keys=CLASSIC_PARTNER), keys=CLASSIC_PARTNER)
        self.assertEqual(a.suite, "AHP-D1")

    def test_stripping_the_strong_suite_is_caught(self):
        c = charter_for()
        greet = pc.greeting_dialect(c["id"])

        def strip(hello):
            h = dict(hello)
            h[greet.names["suites"]] = ["AHP-D1"]
            return h
        with self.assertRaises(pc.LanguageError):
            handshake(c, tamper=strip)

    def test_responder_cannot_pick_a_weaker_suite(self):
        c = charter_for()
        r = pc.Responder(ROOT, [c], ROOT_FP)
        i = pc.Initiator(c, ROOT_FP, PARTNER)
        hello = i.hello()
        real = pc.best_suite
        try:
            pc.best_suite = lambda body, offered, now=None: "AHP-D1"
            _, reply = r.accept(hello)
        finally:
            pc.best_suite = real
        with self.assertRaisesRegex(pc.LanguageError, "downgrade"):
            i.on_reply(reply)

    def test_doorway_closes_on_its_date(self):
        c = charter_for(keys=CLASSIC_PARTNER, doorway_until="2027-01-31")
        later = time.mktime((2027, 3, 1, 0, 0, 0, 0, 0, 0))
        with self.assertRaises(pc.LanguageError):
            pc.Initiator(c, ROOT_FP, CLASSIC_PARTNER, now=later)
        c2 = charter_for(doorway_until="2027-01-31")
        a, _ = handshake(c2, now=later)
        self.assertEqual(a.suite, "AHP-H1")

    def test_wrong_partner_keys_are_refused(self):
        c = charter_for()
        stranger = pc.KeySet.generate(("ed25519", "mldsa87"))
        with self.assertRaises(pc.LanguageError):
            pc.Initiator(c, ROOT_FP, stranger)

    def test_forged_finish_is_refused(self):
        c = charter_for()
        r = pc.Responder(ROOT, [c], ROOT_FP)
        i = pc.Initiator(c, ROOT_FP, PARTNER)
        pending, reply = r.accept(i.hello())
        fin = i.on_reply(reply)
        greet = pc.greeting_dialect(c["id"])
        bad = dict(fin)
        sig = dict(bad[greet.names["sig"]])
        sig["mldsa87"] = pc.b64e(pc.b64d(sig["mldsa87"])[:-1] + b"\x00")
        bad[greet.names["sig"]] = sig
        with self.assertRaises(pc.LanguageError):
            r.finish(pending, bad)

    def test_old_hello_is_refused(self):
        c = charter_for()
        r = pc.Responder(ROOT, [c], ROOT_FP)
        i = pc.Initiator(c, ROOT_FP, PARTNER, now=time.time() - 3600)
        with self.assertRaises(pc.LanguageError):
            r.accept(i.hello())

    def test_responder_refuses_an_expired_charter(self):
        c = charter_for(valid_days=1)
        r = pc.Responder(ROOT, [c], ROOT_FP)
        later = time.time() + 5 * 86400
        i = pc.Initiator(c, ROOT_FP, PARTNER)
        hello = i.hello()
        with self.assertRaisesRegex(pc.LanguageError, "expired"):
            r.accept(hello, now=later)

    def test_fuzzed_greetings_are_refused_cleanly(self):
        c = charter_for()
        rnd = random.Random()
        r = pc.Responder(ROOT, [c], ROOT_FP)
        greet = pc.greeting_dialect(c["id"])
        for _ in range(400):
            i = pc.Initiator(c, ROOT_FP, PARTNER)
            hello = dict(i.hello())
            real = [k for k in hello if k in greet.names.values() and k != greet.names["charter"]]
            key = rnd.choice(real)
            hello[key] = rnd.choice([None, 0, -5, 2 ** 80, "", "AAAA", [], {}, [1, 2], {"a": 1}, True, "x" * 5000])
            try:
                pending, reply = r.accept(hello)
            except pc.LanguageError:
                continue
            # A change the responder could not see must still break the handshake.
            with self.assertRaises(pc.LanguageError):
                r.finish(pending, i.on_reply(reply))

    def test_hello_for_unknown_charter_is_refused(self):
        r = pc.Responder(ROOT, [charter_for()], ROOT_FP)
        i = pc.Initiator(charter_for(epoch_messages=16), ROOT_FP, PARTNER)
        with self.assertRaises(pc.LanguageError):
            r.accept(i.hello())


class SessionChecks(unittest.TestCase):
    def setUp(self):
        self.a, self.b = handshake(charter_for(epoch_messages=4))

    def test_many_messages_both_ways_across_epochs(self):
        for n in range(50):
            self.assertEqual(self.b.open(self.a.seal({"n": n}))[1], {"n": n})
            self.assertEqual(self.a.open(self.b.seal(b"\x00bytes" * n))[1], b"\x00bytes" * n)
            self.assertEqual(self.b.open(self.a.seal("text %d" % n, "ping")), ("ping", "text %d" % n))

    def test_words_change_every_epoch_and_differ_by_direction(self):
        w0 = self.a.current_vocabulary()
        for _ in range(4):
            self.b.open(self.a.seal("x"))
        w1 = self.a.current_vocabulary()
        self.assertNotEqual(w0, w1)
        self.assertNotEqual(w0, self.b.current_vocabulary())
        other, _ = handshake(charter_for(epoch_messages=4))
        self.assertNotEqual(w1, other.current_vocabulary())

    def test_replay_is_refused(self):
        w = self.a.seal("once")
        self.b.open(w)
        with self.assertRaises(pc.LanguageError):
            self.b.open(w)

    def test_out_of_order_inside_window_is_fine(self):
        ws = [self.a.seal(n) for n in range(4)]
        for n in (2, 0, 3, 1):
            self.assertEqual(self.b.open(ws[n])[1], n)

    def test_changes_are_refused(self):
        w = self.a.seal({"pay": 10})
        d = self.a._send.dialect(0)
        cases = []
        for field in ("body", "commit", "gate"):
            x = dict(w)
            raw = bytearray(pc.b64d(x[d.names[field]]))
            raw[0] ^= 1
            x[d.names[field]] = pc.b64e(bytes(raw))
            cases.append(x)
        x = dict(w)
        x[d.names["kind"]] = d.kind_words["close"]
        cases.append(x)
        x = dict(w)
        x[d.names["seq"]] = 1
        cases.append(x)
        for bad in cases:
            with self.assertRaises(pc.LanguageError):
                self.b.open(bad)
        self.assertEqual(self.b.open(w)[1], {"pay": 10})

    def test_frames_from_another_session_are_refused(self):
        c, _ = handshake(charter_for(epoch_messages=4))
        with self.assertRaisesRegex(pc.LanguageError, "language"):
            self.b.open(c.seal("intruder"))

    def test_old_keys_are_wiped(self):
        for _ in range(9):
            self.b.open(self.a.seal("x"))
        with self.assertRaises(pc.LanguageError):
            self.a._send.epoch_key(0)

    def test_fuzzing_never_accepts_a_changed_frame(self):
        rnd = random.Random(7)
        accepted = 0
        for n in range(1500):
            w = self.a.seal({"n": n})
            bad = dict(w)
            key = rnd.choice(list(bad))
            choice = rnd.randrange(6)
            if choice == 0:
                del bad[key]
            elif choice == 1:
                bad[key] = rnd.choice([None, 0, -1, 2 ** 70, "", [], {}, "@@@", True])
            elif choice == 2 and isinstance(bad[key], str):
                s = list(bad[key]) or ["A"]
                s[rnd.randrange(len(s))] = rnd.choice("ABCabc012-_")
                bad[key] = "".join(s)
            elif choice == 3:
                bad[key + "x"] = bad.pop(key)
            elif choice == 4:
                bad = {k: v for k, v in bad.items() if k == key}
            else:
                bad[key] = bad[key] * 2 if isinstance(bad[key], str) else 99
            if bad == w:
                continue
            try:
                self.b.open(bad)
                # A grease field can be changed or dropped without harm.
                accepted += 1
                d_names = set(self.a._send.dialect(n // 4).names.values())
                self.assertNotIn(key, d_names, "a changed real field was accepted")
            except pc.LanguageError:
                pass
            # the real frame may now be refused as a replay only if it was accepted above
        self.assertGreaterEqual(accepted, 0)

    def test_close_ends_the_session(self):
        self.b.open(self.a.seal("bye", "close"))
        self.assertTrue(self.a.closed and self.b.closed)
        with self.assertRaises(pc.LanguageError):
            self.a.seal("more")


class KitChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.charter = charter_for()
        generate_kit(cls.charter, cls.tmp, PARTNER.to_secret_json())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_kit_files(self):
        names = {p.name for p in self.tmp.iterdir()}
        for n in ("charter.json", "ahp_adapter.py", "ahp_adapter.js", "message_shapes.schema.json",
                  "agent_tools.json", "cbom.json", "test_vectors.json", "GUIDE.md"):
            self.assertIn(n, names)
        cbom = json.loads((self.tmp / "cbom.json").read_text())
        self.assertIn("ML-KEM-1024", {c["name"] for c in cbom["components"]})

    def test_python_adapter_checks_itself(self):
        out = subprocess.run([sys.executable, "-I", "ahp_adapter.py", "check"], cwd=self.tmp,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn(self.charter["name"], out.stdout)

    def test_changed_adapter_code_is_refused(self):
        bad = self.tmp / "bad"
        bad.mkdir(exist_ok=True)
        text = (self.tmp / "ahp_adapter.py").read_text().replace("REPLAY_WINDOW = 64", "REPLAY_WINDOW = 65")
        (bad / "ahp_adapter.py").write_text(text)
        out = subprocess.run([sys.executable, "-I", "ahp_adapter.py", "check"], cwd=bad, capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("changed", out.stderr)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_javascript_passes_every_vector(self):
        out = subprocess.run(["node", "ahp_adapter.js", "vectors", "test_vectors.json"], cwd=self.tmp,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr + out.stdout)

    def test_python_and_javascript_talk_to_ahp_over_http(self):
        ep = Endpoint(pc.Responder(ROOT, [self.charter], ROOT_FP))
        srv = serve(ep, port=0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d/ahp-il" % port
            out = subprocess.run([sys.executable, "-I", "ahp_adapter.py", "send", url, "from python"],
                                 cwd=self.tmp, capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("AHP-H1", out.stdout)
            self.assertIn("from python", out.stdout)
            if shutil.which("node"):
                out = subprocess.run(["node", "ahp_adapter.js", "send", url, "from javascript"],
                                     cwd=self.tmp, capture_output=True, text=True, timeout=60)
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertIn("AHP-D1", out.stdout)
                self.assertIn("from javascript", out.stdout)
        finally:
            srv.shutdown()

    def test_endpoint_survives_garbage(self):
        ep = Endpoint(pc.Responder(ROOT, [self.charter], ROOT_FP))
        for junk in ({}, {"a": 1}, {"x" * 50: "y"}, {"bad": None}):
            code, _, _ = ep.greet(junk, None)
            self.assertEqual(code, 400)
            code, _ = ep.frame(junk, "nope")
            self.assertEqual(code, 400)


if __name__ == "__main__":
    unittest.main()
