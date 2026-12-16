"""Proof that Shield decides and records exactly like the live site."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import il_shield
ctx = live.app.test_request_context
# 1. reading the visitor's address
cases = [({"X-Forwarded-For": "9.9.9.9, 10.0.0.1"}, "7.7.7.7"), ({}, "7.7.7.7"), ({"X-Forwarded-For": ""}, "7.7.7.7"),
         ({"X-Forwarded-For": "  2001:db8::1  "}, None), ({"X-Forwarded-For": "1" * 80}, "1.1.1.1")]
same_ip = []
for h, ra in cases:
    with ctx("/", headers=h, environ_base={"REMOTE_ADDR": ra} if ra else {}):
        same_ip.append(live._client_ip() == il_shield.client_ip(h.get("X-Forwarded-For"), live.request.remote_addr))
out["same_address_reading"] = all(same_ip)
# 2. per-address limits, including the lab's own visits
r = il_shield.RateLimiter()
with ctx("/", environ_base={"REMOTE_ADDR": "3.3.3.3"}):
    a = [live._rate_ok("charz", 5, 60) for _ in range(7)]
b = [r.allow("charz", "3.3.3.3", 5, 60) for _ in range(7)]
out["same_limit_pattern"] = a == b == [True] * 5 + [False] * 2
with ctx("/", headers={"X-IL-Test": live._IL_TEST_TOKEN}, environ_base={"REMOTE_ADDR": "3.3.3.3"}):
    out["lab_visits_never_limited"] = live._rate_ok("charz", 5, 60) and r.allow("charz", "3.3.3.3", 5, 60, is_test=live._is_test_req())
# 3. daily ceilings
out["same_ceilings"] = il_shield.caps_from_env() == live._BUDGET_CAPS
bud = il_shield.DailyBudget()
la = [live._budget_ok("memory") for _ in range(5)]
lb = [bud.allow("memory") for _ in range(5)]
out["same_ceiling_pattern"] = la == lb == [True] * 3 + [False] * 2
# 4. slow-down then lockout, with the evidence file
d = tempfile.mkdtemp()
live._SECURITY_LOG_FILE = os.path.join(d, "innerlight_security.jsonl")
live._SEC_CHAIN["last"] = "genesis"
ht = il_shield.HostileTracker()
with ctx("/wp-login.php", environ_base={"REMOTE_ADDR": "6.6.6.6"}, headers={"User-Agent": "scanner"}):
    for i in range(6):
        live._flag_hostile("honeypot:wordpress")
        mine = ht.flag("6.6.6.6", "honeypot:wordpress")
    L = live._HOSTILE["6.6.6.6"]
    out["same_offense_count"] = L["offenses"] == mine["offenses"] == 6
    out["same_lockout_length"] = round(L["block_until"] - L["last"]) == round(mine["block_until"] - mine["last"]) == 120
    resp = live._defend()
    out["both_lock_out"] = resp is not None and resp[1] == 429 and ht.verdict("6.6.6.6")[0] == "block"
    out["same_busy_message"] = resp[0].get_json() == il_shield.GENTLE_BUSY and resp[1] == il_shield.GENTLE_BUSY_CODE
# 5. the tamper-evident chain continues across both, and both spot the same change
sl = il_shield.SecurityLog(live._SECURITY_LOG_FILE)
sl.append("honeypot:dotenv", "/.env", "GET", "6.6.6.6", ua="scanner")
sl.append("lockout-hit", "/admin/login", "POST", "6.6.6.6")
live._sec_chain_boot()   # the live site resumes from the file, as it does after a restart
with ctx("/admin/login", method="POST", environ_base={"REMOTE_ADDR": "6.6.6.6"}):
    live._security_log("admin-login-fail")
lines = open(live._SECURITY_LOG_FILE, encoding="utf-8").read().splitlines()
out["live_and_standalone_lines_chain"] = len(lines) >= 9 and live._sec_chain_verify(lines) == il_shield.verify_chain(lines) == (True, None)
recs = [json.loads(x) for x in lines]
out["same_record_shape"] = set(recs[0]) == set(recs[-3]) == set(recs[-1])
bad = list(lines); bad[3] = bad[3].replace("wordpress", "wordpres")
out["both_spot_the_same_change"] = live._sec_chain_verify(bad) == il_shield.verify_chain(bad) == (False, 3)
bad2 = lines[:2] + lines[3:]
out["both_spot_a_removed_line"] = live._sec_chain_verify(bad2) == il_shield.verify_chain(bad2) and il_shield.verify_chain(bad2)[0] is False
# 6. decoys
out["same_decoy_file"] = live._fake_env_body() == il_shield.fake_env_body() and live._HONEYTOKEN == il_shield.HONEYTOKEN
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_shield_matches_live(self):
        for k, v in run_live(DRIVER, {"CAP_MEMORY_PER_DAY": "3"}).items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
