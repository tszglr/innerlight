"""The help finder works by itself, with no live site and no internet."""
import json
import time
import unittest
import urllib.request

import help_finder


class Fake:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.body


class Alone(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.real = urllib.request.urlopen

        def fake(req, timeout=None):
            self.calls.append(req.full_url)
            if "nominatim" in req.full_url:
                return Fake(b'[{"lat":"37.35","lon":"-121.95"}]')
            return Fake(json.dumps({"rows": [{"name1": "A", "miles": 2}]}).encode())
        urllib.request.urlopen = fake

    def tearDown(self):
        urllib.request.urlopen = self.real

    def test_zip_is_kept_to_the_us(self):
        help_finder.find_help("95050", log=lambda *a: None)
        self.assertIn("countrycodes=us", self.calls[0])
        help_finder.find_help("Santa Clara", log=lambda *a: None)
        self.assertNotIn("countrycodes", self.calls[2])

    def test_careful_mode_asks_the_map_once_per_place(self):
        careful = help_finder.CarefulMode(min_gap=0.2)
        t = time.time()
        for _ in range(3):
            self.assertEqual(help_finder.find_help("Santa Clara", careful=careful, log=lambda *a: None)["results"][0]["address"], "2.0 miles")
        geo = [u for u in self.calls if "nominatim" in u]
        self.assertEqual(len(geo), 1)
        help_finder.find_help("Hamlet", careful=careful, log=lambda *a: None)
        self.assertGreaterEqual(time.time() - t, 0.2)

    def test_test_lab_visits_skip_the_limit(self):
        app = help_finder.create_app()
        bp = app.blueprints["help_finder"]
        c = app.test_client()
        codes = [c.post("/api/facilities", json={}, headers=bp.marker.headers()).status_code for _ in range(25)]
        self.assertEqual(set(codes), {200})


if __name__ == "__main__":
    unittest.main()
