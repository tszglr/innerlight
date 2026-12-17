"""python -m legal_guidance   -> self-check (no internet, nothing saved)."""
import sys
import legal_guidance as lg


def self_check():
    issues = lg.detect_legal_issues("My landlord is trying to evict me and the school denied my son's IEP")
    guide = lg.generate_legal_guidance(issues) or {}
    app = lg.create_app()
    c = app.test_client()
    empty = c.post("/api/legal/draft", json={"issue": "  "})
    d = c.post("/api/legal/draft", json={"issue": "Pharmacy denied my prescription", "jurisdiction": "Santa Clara County"}).get_json()
    rows = [
        ("spots the legal issues in what a person says", len(issues) >= 1),
        ("gives plain-language guidance with its notice", bool(guide)),
        ("an empty issue gets a calm request for more", empty.status_code == 400),
        ("VEIL opens the right tracks for a pharmacy denial", "pharmacy_access" in d["activation"]["special_tracks"]),
        ("every draft says it is not legal advice", "not legal advice" in d["letter"]),
    ]
    print("InnerLight legal guidance and CRASH / VEIL self-check")
    for label, ok in rows:
        print("  %s  %s" % ("yes" if ok else "NO ", label))
    return all(ok for _, ok in rows)


def main(argv=None):
    return 0 if self_check() else 1


if __name__ == "__main__":
    sys.exit(main())
