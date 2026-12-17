"""Proof that the help finder on its own answers exactly like the live site.

Both are given the same made-up answers from the map service, the federal
directory and OpenStreetMap, and both must ask those services the very same
questions and give the person the very same answer."""
import unittest
from .live_runner import run_live, HAVE_REPO

DRIVER = r'''
import urllib.request, help_finder
calls = []
SCEN = {}
class Fake:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.body
def fake(req, timeout=None):
    calls.append([req.full_url, sorted(req.header_items()), req.data.decode() if req.data else None, timeout])
    url = req.full_url
    key = "geo" if "nominatim" in url else ("ft" if "findtreatment" in url else "op")
    v = SCEN.get(key)
    if v is None or isinstance(v, Exception):
        raise v or OSError("down")
    return Fake(json.dumps(v).encode())
urllib.request.urlopen = fake
svc = lambda k, v: {"f1": k, "f2": "X", "f3": v}
rows = [{"name1": "Clinic %d" % i, "street1": " %d Main St " % i, "city": "Santa Clara", "state": "CA",
         "miles": (i * 1.37 if i % 3 else "far"), "phone": "408-555-01%02d" % i, "website": " https://c%d.example " % i,
         "intake1": "408-555-0200", "hotline1": None, "latitude": 37.3 + i / 100, "longitude": -121.9,
         "services": [svc("Facility Type", "Community mental health center"), svc("Payment/Insurance/Funding Accepted", "Medicaid"),
                      svc("Language Services", "Spanish"), svc("Emergency Mental Health Services", "Crisis intervention team" * 20), svc("", "x")]}
        for i in range(15)]
rows.insert(2, {"name1": "  ", "street1": "skip me"})
ops = {"elements": [{"tags": {"name": "Peer Center", "addr:housenumber": "5", "addr:street": "Oak Ave", "addr:city": "San Jose", "contact:phone": "408-555-0300"}},
                    {"tags": {"name": "Peer Center"}}, {"tags": {}}, {"tags": {"name": "Hope House " + "y" * 100, "phone": "1" * 40}}]}
cases = {
  "zip_with_federal_results": ("95050", {"geo": [{"lat": "37.35", "lon": "-121.95"}], "ft": {"rows": rows}}),
  "town_federal_empty_uses_osm": ("Hamlet, NC", {"geo": [{"lat": "34.88", "lon": "-79.69"}], "ft": {"rows": []}, "op": ops}),
  "federal_down_uses_osm": ("12345-6789", {"geo": [{"lat": "1", "lon": "2"}], "op": ops}),
  "map_finds_nothing": ("nowhere at all", {"geo": []}),
  "everything_down": ("Santa Clara", {}),
  "empty_place": ("   ", {}),
  "long_place": ("x" * 300, {"geo": [{"lat": "1", "lon": "2"}], "ft": {"rows": None}, "op": {"elements": []}}),
}
lc = live.app.test_client()
sc = help_finder.create_app().test_client()
for name, (place, scen) in cases.items():
    SCEN.clear(); SCEN.update(scen)
    calls.clear(); rl = lc.post("/api/facilities", json={"place": place}); lcalls = list(calls)
    calls.clear(); rs = sc.post("/api/facilities", json={"place": place}); scalls = list(calls)
    out[name] = (rl.status_code, rl.get_json()) == (rs.status_code, rs.get_json()) and lcalls == scalls
SCEN.clear()
out["bad_body_same"] = lc.post("/api/facilities", data="nope").get_json() == sc.post("/api/facilities", data="nope").get_json()
def limit_codes(c):
    return [c.post("/api/facilities", json={"place": ""}, headers={"X-Forwarded-For": "9.9.9.9"}).status_code for _ in range(21)]
ll, sl = limit_codes(lc), limit_codes(sc)
out["same_hourly_limit"] = ll == sl and sl.count(429) == 1 and sl[-1] == 429
out["same_busy_words"] = lc.post("/api/facilities", json={}, headers={"X-Forwarded-For": "9.9.9.9"}).get_json() == sc.post("/api/facilities", json={}, headers={"X-Forwarded-For": "9.9.9.9"}).get_json()
'''


@unittest.skipUnless(HAVE_REPO, "InnerLight repo not given")
class SameAsLiveSite(unittest.TestCase):
    def test_matches_live(self):
        res = run_live(DRIVER)
        self.assertGreaterEqual(len(res), 10)
        for k, v in res.items():
            self.assertTrue(v, k)


if __name__ == "__main__":
    unittest.main()
