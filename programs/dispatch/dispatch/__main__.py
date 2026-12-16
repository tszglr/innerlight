"""Run by itself:  python -m dispatch [check|serve]"""
import os
import sys


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    from . import create_app, get_status, PROGRAM
    app = create_app()
    if argv[:1] == ["serve"]:
        app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5022")))
        return 0
    st = get_status()
    print(PROGRAM, "self-check")
    print("  yes  starts by itself")
    print("  " + ("yes " if not st.get("active") else "NOTE") + " switched off:", not st.get("active"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
