"""python -m help_finder            -> self-check with no internet needed
python -m help_finder "95050"    -> look up real places near a ZIP or town
python -m help_finder serve      -> run it as its own small website on port 5071"""
import json
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent.parent.parent
for _p in ("shield", "testmark"):
    if (_here / _p).is_dir() and str(_here / _p) not in sys.path:
        sys.path.append(str(_here / _p))

import help_finder  # noqa: E402


def self_check():
    import io, urllib.request

    class Fake:
        def __init__(self, body): self.body = body
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return self.body

    def fake(req, timeout=None):
        url = req.full_url
        if "nominatim" in url:
            return Fake(b'[{"lat":"37.35","lon":"-121.95"}]')
        if "findtreatment" in url:
            return Fake(json.dumps({"rows": [{"name1": "Sample Clinic", "street1": "1 Main St", "city": "Santa Clara",
                                              "state": "CA", "miles": 1.24, "phone": "408-555-0100"}]}).encode())
        raise OSError("no fallback needed")

    real = urllib.request.urlopen
    urllib.request.urlopen = fake
    try:
        ans = help_finder.find_help("95050", log=lambda *a: None)
        app = help_finder.create_app()
        c = app.test_client()
        codes = [c.post("/api/facilities", json={"place": ""}).status_code for _ in range(21)]
    finally:
        urllib.request.urlopen = real
    rows = [
        ("finds the nearest place from the federal directory", ans["results"][0]["address"] == "1 Main St, Santa Clara, CA — 1.2 miles"),
        ("an empty place gets a calm empty answer", help_finder.find_help("") == {"status": "empty"}),
        ("the 21st try in an hour gets the gentle busy note", codes[:20] == [200] * 20 and codes[20] == 429),
    ]
    print("InnerLight local help finder self-check")
    for label, ok in rows:
        print("  %s  %s" % ("yes" if ok else "NO ", label))
    return all(ok for _, ok in rows)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        return 0 if self_check() else 1
    if argv[0] == "serve":
        help_finder.create_app().run(port=5071)
        return 0
    print(json.dumps(help_finder.find_help(" ".join(argv)), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
