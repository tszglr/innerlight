import sys
from . import self_check, PROGRAM


def main():
    ok = True
    print(PROGRAM, "self-check")
    for name, good in self_check():
        ok &= good
        print(("  yes  " if good else "  NO   ") + name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
