"""python -m demo_mode   -> self-check: demo stays off for real visitors."""
import os
import sys
import demo_mode


def self_check():
    os.environ.setdefault("ADMIN_KEY", "self-check-key")
    app = demo_mode.create_app(sample_roles=lambda: {"clinical": ["counselor"], "legal": ["attorney"]})
    real, demo, founder = app.test_client(), app.test_client(), app.test_client()
    bad = demo.get("/demo/not-the-link").status_code
    demo.get("/demo/" + demo_mode.demo_token())
    with founder.session_transaction() as s:
        s["founder_ok"] = True
    rows = [
        ("a real visitor sees no sample providers", real.get("/api/providers/available").get_json() == {"clinical": [], "legal": []}),
        ("a wrong link does nothing", bad == 404 and real.get("/api/admin/demo").status_code == 403),
        ("the founder's link shows samples marked SAMPLE", demo.get("/api/providers/available").get_json().get("sample") is True),
        ("the banner says SAMPLE on the page", "Sample &mdash; Demonstration mode" in demo_mode.inject("<html><body>hi</body></html>")),
        ("leaving demo returns to the real site", demo.get("/demo/exit").status_code == 302 and demo.get("/api/providers/available").get_json() == {"clinical": [], "legal": []}),
        ("only the founder can turn it on", founder.post("/api/admin/demo", json={"on": True, "side": "legal"}).get_json()["sides"] == ["legal"]),
    ]
    print("InnerLight demonstration mode self-check")
    for label, ok in rows:
        print("  %s  %s" % ("yes" if ok else "NO ", label))
    return all(ok for _, ok in rows)


def main(argv=None):
    return 0 if self_check() else 1


if __name__ == "__main__":
    sys.exit(main())
