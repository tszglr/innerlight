"""Proof that test-person marking decides exactly like the live site."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import il_testmark
m = il_testmark.TestMarker(live._IL_TEST_TOKEN)
cases = [{"X-IL-Test": live._IL_TEST_TOKEN}, {}, {"X-IL-Test": ""}, {"X-IL-Test": "abc"},
         {"X-IL-Test": live._IL_TEST_TOKEN[:-1]}, {"X-IL-Test": live._IL_TEST_TOKEN + " "}]
same = []
for h in cases:
    with live.app.test_request_context("/", headers=h):
        same.append(live._is_test_req() == m.is_test(h.get("X-IL-Test")))
out["same_decision_every_case"] = all(same)
out["outside_request_never_test"] = (live._is_test_req() is False)
out["same_header_name"] = il_testmark.HEADER == "X-IL-Test"
out["fresh_secret_same_shape"] = len(il_testmark.new_token()) == len(live._IL_TEST_TOKEN)
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_marking_matches_live(self):
        for k, v in run_live(DRIVER).items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
