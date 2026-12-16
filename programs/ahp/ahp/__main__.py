"""Run AHP by itself from a command line.

    python -m ahp lock   --scope memory --text "hello"         (prints a sealed record)
    python -m ahp lock   --scope memory --file notes.txt --out notes.ahp.json
    python -m ahp unlock --scope memory --file notes.ahp.json
    python -m ahp check                                        (self-check, no secrets needed)

The secret is read from AHP_DATA_SECRET (or ADMIN_KEY, as on the live site),
or typed in when asked. It is never printed or saved.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys

from . import PROGRAM, VERSION, Refused, keys, lock, open_or_refuse


def _secret() -> str:
    if os.environ.get("AHP_DATA_SECRET") or os.environ.get("ADMIN_KEY"):
        return keys.data_secret()
    return getpass.getpass("AHP secret (hidden as you type): ")


def self_check() -> int:
    import secrets as _s
    s = _s.token_hex(16)
    rec = lock("self-check", {"note": "hello"}, s)
    ok = open_or_refuse("self-check", rec, s) == {"note": "hello"}
    wrong_secret = wrong_scope = False
    try:
        open_or_refuse("self-check", rec, s + "x")
    except Refused:
        wrong_secret = True
    try:
        open_or_refuse("other-purpose", rec, s)
    except Refused:
        wrong_scope = True
    loaded = sorted(m for m in sys.modules if m.split(".")[0] in ("flask", "werkzeug", "axiom_harmony_unified_app"))
    print(f"{PROGRAM} - {VERSION}")
    print("  locks and opens a record ........", "yes" if ok else "NO")
    print("  refuses a wrong secret ..........", "yes" if wrong_secret else "NO")
    print("  refuses the wrong purpose .......", "yes" if wrong_scope else "NO")
    print("  runs with no other InnerLight part", "yes" if not loaded else "NO: " + ", ".join(loaded))
    return 0 if (ok and wrong_secret and wrong_scope and not loaded) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ahp", description=PROGRAM + " on its own")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("lock", "unlock"):
        p = sub.add_parser(name)
        p.add_argument("--scope", required=True, help="purpose word, e.g. memory, case, profile")
        p.add_argument("--text")
        p.add_argument("--file")
        p.add_argument("--out")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return self_check()
    if a.cmd == "lock":
        data = a.text if a.text is not None else open(a.file, encoding="utf-8").read()
        out = json.dumps(lock(a.scope, data, _secret()))
    else:
        rec = json.loads(a.text if a.text is not None else open(a.file, encoding="utf-8").read())
        try:
            res = open_or_refuse(a.scope, rec, _secret())
        except Refused:
            print("This record did not open: the secret or the purpose word does not match.", file=sys.stderr)
            return 2
        out = res if isinstance(res, str) else json.dumps(res, ensure_ascii=False)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(out)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
