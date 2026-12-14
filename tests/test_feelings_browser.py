"""The browser's feelings reader must agree with the server's.

Takes the JavaScript reader out of the page exactly as the browser receives
it, runs it in node on every sample sentence, and checks that it names the
same feeling as core/zenisys_feelings.py. Skipped when node is not present.
"""
import ast
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core"))
sys.path.insert(0, str(ROOT / "tests"))

import zenisys_feelings as feelings  # noqa: E402
from zenisys_feeling_samples import SAMPLES, HELD_OUT, CRISIS_SENTENCES  # noqa: E402


def _page_js():
    src = (ROOT / "core" / "axiom_harmony_unified_app.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "") == "PUBLIC_PAGE" for t in node.targets):
            page = node.value.value
            a = page.index("function _feelTokens(")
            b = page.index("function _wholeWordCount(")
            return page[a:b]
    raise AssertionError("PUBLIC_PAGE not found")


def _sentences():
    out = []
    for group in (SAMPLES, HELD_OUT, CRISIS_SENTENCES):
        for item in group:
            out.append(item[0] if isinstance(item, (tuple, list)) else item)
    out += ["I made dinner", "not calm", "I am not okay but I'm calmer now",
            "constructor toString", "", "what's the point", "what's the point of this form"]
    return out


@unittest.skipUnless(shutil.which("node"), "node not installed")
class BrowserReaderMatchesServer(unittest.TestCase):
    def test_same_feeling_for_every_sentence(self):
        sentences = _sentences()
        script = ("const FEEL_LEX = " + json.dumps(feelings.lexicon_for_browser()) + ";\n"
                  + _page_js()
                  + "\nconst S = " + json.dumps(sentences) + ";\n"
                  + "console.log(JSON.stringify(S.map(function(t){ var r = feelRead(t);"
                  + " return [r.emotion, r.crisis]; })));\n")
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        got = json.loads(out.stdout)
        for text, (emo, crisis) in zip(sentences, got):
            want = feelings.read(text)
            self.assertEqual(emo, want["emotion"], text)
            self.assertEqual(crisis, want["crisis_words"], text)

    def test_old_misreads_are_gone(self):
        script = ("const FEEL_LEX = " + json.dumps(feelings.lexicon_for_browser()) + ";\n"
                  + _page_js()
                  + "\nconsole.log(JSON.stringify(['I made dinner','I am not calm','I downloaded it']"
                  + ".map(function(t){ return feelRead(t).emotion; })));\n")
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), ["neutral", "anxiety", "neutral"])


if __name__ == "__main__":
    unittest.main()
