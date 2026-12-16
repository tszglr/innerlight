import sys
from . import self_check, verify_chain, PROGRAM


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["verify"] and len(argv) == 2:
        with open(argv[1], encoding="utf-8") as f:
            ok, at = verify_chain(f.read().splitlines())
        print("Evidence file is unaltered." if ok else "Evidence file was changed at line %d." % (at + 1))
        return 0 if ok else 2
    ok = True
    print(PROGRAM, "self-check")
    for name, good in self_check():
        ok &= good
        print(("  yes  " if good else "  NO   ") + name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
