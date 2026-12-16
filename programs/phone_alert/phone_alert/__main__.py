"""Run the phone alert by itself:  python -m phone_alert [check|serve]"""
import os
import sys


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    from . import create_app, PROGRAM
    app = create_app()
    if argv[:1] == ["serve"]:
        app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5021")))
        return 0
    door = app.extensions["phone_alert"]
    r = door.readiness()
    rules = sorted(str(x) for x in app.url_map.iter_rules() if str(x).startswith("/api/alert"))
    print(PROGRAM, "self-check")
    print("  yes  starts by itself with", len(rules), "web addresses")
    print("  yes  readiness answers:", "ready" if r.get("ready") else "not ready (no confirmed test yet)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
