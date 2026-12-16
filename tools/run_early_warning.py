"""Run the AHP early warning indicator by hand.

  python tools/run_early_warning.py check [data_dir] [requirements.txt]   one real check
  python tools/run_early_warning.py test                                  run the checks
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))

import ahp_early_warning as ew  # noqa: E402


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "test":
        suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests", "ahp_early_warning"), top_level_dir=os.path.join(ROOT, "tests", "ahp_early_warning"))
        ok = unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
        return 0 if ok else 1
    data_dir = argv[2] if len(argv) > 2 else os.path.join(os.getcwd(), "ew_data")
    req = argv[3] if len(argv) > 3 else None
    r = ew.check(data_dir, req, use_installed=req is None)
    print(f"Level {r['level']}: {r['name']}")
    for x in r["reasons"]:
        print("  why:", x)
    for a in r["actions"]:
        print(f"  {a['outcome']}: {a['step']}")
    for name, s in r["sources"].items():
        print(f"  source {name}: {'ok' if s['ok'] else 'not read'} {s['note']}")
    print(json.dumps({k: r["surges"][k] for k in r["surges"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
