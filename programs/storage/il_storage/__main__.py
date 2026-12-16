import sys
from . import self_check, data_home, is_persistent, PROGRAM


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["where"]:
        h = data_home()
        print(h, "(kept across deploys)" if is_persistent(h) else "(temporary: lost on deploy)")
        return 0
    ok = True
    print(PROGRAM, "self-check")
    for name, good in self_check():
        ok &= good
        print(("  yes  " if good else "  NO   ") + name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
