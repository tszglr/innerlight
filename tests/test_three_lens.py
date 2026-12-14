"""The personal read and the three-lens reading, run in node with made-up inputs.

Checks: the heart joins the read only when its reading is clean; a noisy heart
is left out, never guessed; a heart above the person's own calm reads as
rising; heart-rate variability above the person's own first reading pulls the
body lens toward settling; disagreement between lenses is reported as mixed;
the calm slider counts only after the person moves it, and only for 5 minutes.
Skipped when node is not present.
"""
import ast
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCENARIO = r'''
for (let i=0;i<40;i++){ window._heartBPM=72; window._heartUpdatedAt=Date.now(); window._heartTier='measured'; window._heartSNR=5; ATT.update(); }
const calm = threeLensRead();
for (let i=0;i<10;i++){ window._heartBPM=100; window._heartUpdatedAt=Date.now(); ATT.update(); }
faceEmotionScores={angry:0,fearful:0,sad:0,happy:0.1,surprised:0,disgusted:0,neutral:0.9}; ATT.update();
const rising = threeLensRead();
window._heartSNR=-2; ATT.update(); const noisy = threeLensRead();
window._heartSNR=5; window._heartTier='estimated'; ATT.update(); const weak = threeLensRead();
window._heartTier='measured'; window._hrv={rmssd:60,base:30,at:Date.now(),sdnn:50}; ATT.update(); const hrv = threeLensRead();
calmSlide(10); const slid = threeLensRead();
window._selfCalm.at = Date.now() - 6*60*1000; const stale = threeLensRead();
calmSlide('abc'); const junk = window._selfCalm;
console.log(JSON.stringify({calm:calm, rising:rising, noisy:noisy, weak:weak, hrv:hrv, slid:slid, stale:stale, junk:junk}));
'''


def _js():
    src = (ROOT / "core" / "axiom_harmony_unified_app.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "") == "PUBLIC_PAGE" for t in node.targets):
            page = node.value.value
            a, b = page.index("var ATT = (function(){"), page.index("let _triReported = 0;")
            return page[a:b]
    raise AssertionError("PUBLIC_PAGE not found")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ThreeLens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = ("var window=globalThis; var localStorage={getItem:()=>null,setItem:()=>{}};"
              " var faceEmotionScores=null, voiceFeatures=null; function textWeightNow(){return 0;}\n"
              + _js() + SCENARIO)
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True)
        cls.r = json.loads(out.stdout)

    def test_calm_heart_reads_steady(self):
        self.assertTrue(0.4 <= self.r["calm"]["body"] <= 0.6)

    def test_raised_heart_reads_rising_and_disagreement_is_kept(self):
        self.assertGreater(self.r["rising"]["body"], 0.6)
        self.assertEqual(self.r["rising"]["agree"], "mixed")

    def test_noisy_or_weak_heart_is_left_out(self):
        self.assertIsNone(self.r["noisy"]["body"])
        self.assertIsNone(self.r["weak"]["body"])

    def test_higher_variability_pulls_toward_settling(self):
        self.assertLess(self.r["hrv"]["body"], self.r["rising"]["body"])

    def test_lens_three_empty_until_the_person_moves_the_slider(self):
        for k in ("calm", "rising", "noisy", "weak", "hrv"):
            self.assertIsNone(self.r[k]["self"])

    def test_slider_moved_counts_as_lens_three(self):
        self.assertAlmostEqual(self.r["slid"]["self"], 0.1)
        self.assertGreaterEqual(self.r["slid"]["n"], 2)

    def test_old_slider_rating_stops_counting_after_5_minutes(self):
        self.assertIsNone(self.r["stale"]["self"])

    def test_bad_value_is_ignored(self):
        self.assertAlmostEqual(self.r["junk"]["v"], 0.1)  # unchanged by a bad value


if __name__ == "__main__":
    unittest.main()
