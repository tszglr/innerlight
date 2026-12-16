"""Double-click or run this file to use Axiom Harmony Protocol on its own.

A small menu: lock a piece of text or a file, open a locked one, or run the
self-check. Nothing else from InnerLight needs to be running.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ahp.__main__ import main  # noqa: E402

MENU = """
Axiom Harmony Protocol
  1  Lock some text
  2  Lock a file
  3  Open a locked file
  4  Self-check
  0  Quit
"""

if __name__ == "__main__":
    while True:
        print(MENU)
        c = input("Choose a number: ").strip()
        if c == "0":
            break
        scope = None
        if c in ("1", "2", "3"):
            scope = input("Purpose word (for example: memory): ").strip() or "memory"
        try:
            if c == "1":
                main(["lock", "--scope", scope, "--text", input("Text to lock: ")])
            elif c == "2":
                f = input("File to lock: ").strip().strip('"')
                main(["lock", "--scope", scope, "--file", f, "--out", f + ".ahp.json"])
                print("Saved:", f + ".ahp.json")
            elif c == "3":
                f = input("Locked file: ").strip().strip('"')
                main(["unlock", "--scope", scope, "--file", f])
            elif c == "4":
                main(["check"])
        except Exception as e:
            print("That did not work:", type(e).__name__, str(e)[:200])
