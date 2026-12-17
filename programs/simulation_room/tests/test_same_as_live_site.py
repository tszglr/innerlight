"""Proof that the simulation room on its own matches the live site.

Both run with the same frozen clock and the same seed, go through the same
steps (mode on, settings, start, time passing, state, pulse, report, data
file), and must give the same answers. Signed-out visitors are refused the
same way."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import time as _t, simulation_room, il_storage
src = open(os.path.join(REPO, "core", "axiom_harmony_unified_app.py"), encoding="utf-8").read()
def sl(a, b):
    i = src.index(a); return src[i:src.index(b, i)]
here = os.path.dirname(simulation_room.__file__)
mine = lambda f: open(os.path.join(here, f), encoding="utf-8", newline="").read()
out["room_copied_word_for_word"] = mine("room_copy.py") == sl("# ============================= THE PROVING GROUND", '@app.route("/api/admin/legal/investigation"')
out["numbers_copied_word_for_word"] = mine("metrics_copy.py") == sl("def _sim_metrics():", "def _update_log_html():")
out["cards_copied_word_for_word"] = mine("kb_copy.py") == sl("SECURITY_KB = {", "\ndef _kb_for(")
_ws = open(os.path.join(REPO, "core", "watch_security.py"), encoding="utf-8").read()
_wi = _ws.index("# New lessons for the \"defenses explained\" list (merged into SECURITY_KB).")
out["new_cards_copied_word_for_word"] = mine("kb_new_copy.py") == _ws[_wi:_ws.index("\nGLOSSARY = [", _wi)]
CLOCK = [1_800_000_000.0]
_t.time = lambda: CLOCK[0]
store = il_storage.LiveStore(tempfile.mkdtemp() + "/sim_live.db"); store.connect()
app = simulation_room.create_app(store=store)
ns = app.blueprints["simulation_room"].namespace
STEPS = [("post", "/api/sim/mode", {"on": True}), ("post", "/api/sim/config", {"arrival_rate": "9", "seed": "77", "bogus": 1, "noise": "x"}),
         ("post", "/api/sim/config", {"action": "start"}), ("tick", 45, None), ("get", "/api/sim/state", None),
         ("tick", 30, None), ("get", "/api/sim/pulse", None), ("get", "/api/sim/report.doc", None),
         ("get", "/api/sim/export.csv", None), ("post", "/api/sim/config", {"action": "stop"}), ("tick", 20, None),
         ("get", "/api/sim/state", None), ("post", "/api/sim/config", {"action": "reset"}), ("get", "/api/sim/state", None),
         ("post", "/api/sim/mode", {"on": False})]
def walk(make, reset, sign_in=None):
    CLOCK[0] = 1_800_000_000.0; reset()
    c = make()
    if sign_in:
        sign_in(c)
    seq = []
    for how, path, body in STEPS:
        if how == "tick":
            CLOCK[0] += path; continue
        r = c.post(path, json=body) if how == "post" else c.get(path)
        seq.append([path, r.status_code, r.headers.get("Content-Type"), r.get_data(as_text=True)])
    return seq
reset_live = lambda: live._live_set("sim:state", None)
reset_mine = lambda: store.set("sim:state", None)
out["same_signed_out"] = walk(live.app.test_client, reset_live) == walk(app.test_client, reset_mine)
def live_in(c):
    c.post("/admin/login", data={"username": "founder", "password": "test-admin-key"})
def mine_in(c):
    with c.session_transaction() as s:
        s["founder_ok"] = True
L, S = walk(live.app.test_client, reset_live, live_in), walk(app.test_client, reset_mine, mine_in)
for i, (a, b) in enumerate(zip(L, S)):
    out["same_founder step %d %s" % (i, a[0])] = a == b
out["founder_got_answers"] = all(x[1] == 200 for x in S) or [x[:2] for x in S if x[1] != 200]
out["simulation_moved"] = '"arrivals": 0' not in S[3][3] and S[3][3] != S[-2][3]
for name in ("_sim_mirror_bio", "_sim_mirror_live", "_sim_mirror_security", "_sim_metrics"):
    CLOCK[0] = 1_800_000_100.0; live._live_set("sim:state", None); store.set("sim:state", None)
    with live.app.test_request_context(): a = getattr(live, name)()
    with app.test_request_context(): b = ns[name]()
    out["same " + name] = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
out["never_touches_real_records"] = set(store.all("").keys()) <= {"sim:state"}
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_matches_live(self):
        res = run_live(DRIVER)
        self.assertGreaterEqual(len(res), 15)
        for k, v in res.items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
