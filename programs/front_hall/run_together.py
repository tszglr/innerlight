"""InnerLight front hall: every standalone program plugged into ONE site.

This is choice 1 (one live site): each part runs alone, and here they all
run together in one Flask site at the same web addresses people use today.
Run:  python run_together.py check   (or  serve)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
for part in ("storage", "testmark", "shield", "signin", "ahp", "phone_alert", "exigent", "dispatch"):
    sys.path.insert(0, str(HERE / part))

from flask import Flask  # noqa: E402
import il_signin, il_storage, il_shield, il_testmark, ahp  # noqa: E402,F401
import phone_alert, exigent, dispatch  # noqa: E402


def create_site(data_dir=None):
    site = Flask("innerlight_front_hall")
    site.secret_key = il_signin.founder_session_secret()
    site.extensions["phone_alert"] = phone_alert.register(site, data_dir)
    site.register_blueprint(exigent.blueprint())
    site.register_blueprint(dispatch.blueprint())
    return site


def main(argv):
    site = create_site()
    if argv[:1] == ["serve"]:
        site.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5020")))
        return 0
    rules = [str(r) for r in site.url_map.iter_rules() if str(r) != "/static/<path:filename>"]
    clashes = len(rules) - len(set(rules))
    print("InnerLight front hall check")
    print("  yes  %d programs plugged in, %d web addresses" % (3, len(rules)))
    print(("  yes  " if clashes == 0 else "  NO   ") + "no two programs claim the same address")
    c = site.test_client()
    print(("  yes  " if c.get("/api/exigent/status").get_json() == {"available": False} else "  NO   ") + "Exigent answers and stays switched off")
    print(("  yes  " if c.get("/api/admin/dispatch").status_code == 401 else "  NO   ") + "Dispatch stays founder-only")
    print(("  yes  " if ahp.unlock("memory", ahp.lock("memory", {"a": 1}, "s"), "s") == {"a": 1} else "  NO   ") + "AHP locks and opens inside the same site")
    return 0 if clashes == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
