"""InnerLight front hall: every standalone program plugged into ONE site.

This is choice 1 (one live site): each part runs alone, and here they all
run together in one Flask site at the same web addresses people use today.
Run:  python run_together.py check   (or  serve)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
for part in ("storage", "testmark", "shield", "signin", "ahp", "phone_alert", "exigent", "dispatch",
             "help_finder", "demo_mode", "simulation_room", "legal_guidance"):
    sys.path.insert(0, str(HERE / part))

from flask import Flask  # noqa: E402
import il_signin, il_storage, il_shield, il_testmark, ahp  # noqa: E402,F401
import phone_alert, exigent, dispatch  # noqa: E402
import help_finder, demo_mode, simulation_room, legal_guidance  # noqa: E402


PARTS = 7


def create_site(data_dir=None, store=None):
    site = Flask("innerlight_front_hall")
    site.secret_key = il_signin.founder_session_secret()
    site.extensions["phone_alert"] = phone_alert.register(site, data_dir)
    site.register_blueprint(exigent.blueprint())
    site.register_blueprint(dispatch.blueprint())
    site.register_blueprint(help_finder.blueprint())
    site.register_blueprint(demo_mode.blueprint())   # /api/providers/available stays with the on-call board
    sim_bp, _ = simulation_room.build(store)
    site.register_blueprint(sim_bp)
    site.register_blueprint(legal_guidance.blueprint())
    return site


def main(argv):
    site = create_site()
    if argv[:1] == ["serve"]:
        site.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5020")))
        return 0
    rules = [str(r) for r in site.url_map.iter_rules() if str(r) != "/static/<path:filename>"]
    pairs = [(str(r), m) for r in site.url_map.iter_rules() if str(r) != "/static/<path:filename>"
             for m in (r.methods or set()) - {"HEAD", "OPTIONS"}]
    clashes = len(pairs) - len(set(pairs))
    print("InnerLight front hall check")
    print("  yes  %d programs with web pages plugged in (plus AHP, storage, sign-in, Shield and test marks), %d web addresses" % (PARTS, len(set(rules))))
    print(("  yes  " if clashes == 0 else "  NO   ") + "no two programs claim the same address")
    c = site.test_client()
    print(("  yes  " if c.get("/api/exigent/status").get_json() == {"available": False} else "  NO   ") + "Exigent answers and stays switched off")
    print(("  yes  " if c.get("/api/admin/dispatch").status_code == 401 else "  NO   ") + "Dispatch stays founder-only")
    print(("  yes  " if ahp.unlock("memory", ahp.lock("memory", {"a": 1}, "s"), "s") == {"a": 1} else "  NO   ") + "AHP locks and opens inside the same site")
    print(("  yes  " if c.post("/api/facilities", json={"place": ""}).get_json() == {"status": "empty"} else "  NO   ") + "the local help finder answers")
    print(("  yes  " if c.get("/api/admin/demo").status_code == 403 and c.get("/demo/wrong").status_code == 404 else "  NO   ") + "demonstration mode stays closed to visitors")
    print(("  yes  " if c.get("/api/sim/state").status_code == 401 else "  NO   ") + "the simulation room stays founder-only")
    d = c.post("/api/legal/draft", json={"issue": "Pharmacy denied my prescription"}).get_json() or {}
    print(("  yes  " if "not legal advice" in d.get("letter", "") else "  NO   ") + "legal guidance drafts a letter marked not legal advice")
    return 0 if clashes == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
