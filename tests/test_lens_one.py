"""Lens one (camera heart reading) on made-up signals with known answers.

The signals are synthetic: a pulse wave with set beat-to-beat times, camera
noise, uneven frame timing and dropped frames. They check the math, not real
faces; real-face accuracy still has to be measured with people.
Skipped when node is not present.
"""
import ast
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DRIVER = r'''
function rng(seed){ let s=seed; return ()=>{ s=(s*1664525+1013904223)%4294967296; return s/4294967296; }; }
function gauss(r){ return Math.sqrt(-2*Math.log(r()+1e-12))*Math.cos(2*Math.PI*r()); }
function make(seed, hr, rmssdTarget, noise, jitter, drop, dur){
  const r=rng(seed); const beats=[]; let t=0; const ibi0=60000/hr;
  while(t<dur*1000+2000){ const v=ibi0 + gauss(r)*rmssdTarget/Math.SQRT2; t+=v; beats.push(t); }
  const ibis=[]; for(let i=1;i<beats.length;i++) ibis.push(beats[i]-beats[i-1]);
  let ss=0; for(let i=1;i<ibis.length;i++){ const d=ibis[i]-ibis[i-1]; ss+=d*d; } const trueR=Math.sqrt(ss/(ibis.length-1));
  const sig=[]; let ft=0, bi=0;
  while(ft<dur*1000){ ft += 33.33 + (r()-0.5)*2*jitter; if (r()<drop) continue;
    while(bi<beats.length-1 && beats[bi+1]<ft) bi++;
    const ph=(ft-beats[bi])/((beats[bi+1]||beats[bi]+ibi0)-beats[bi]);
    const p = Math.exp(-Math.pow((ph-0.15)/0.08,2)) + 0.4*Math.exp(-Math.pow((ph-0.45)/0.12,2));
    const drift = 3*Math.sin(ft/9000);
    sig.push({r:150+drift+0.25*p+gauss(r)*noise, g:110+drift+0.6*p+gauss(r)*noise, b:90+drift+0.15*p+gauss(r)*noise, v:0, t:ft});
    sig[sig.length-1].v=sig[sig.length-1].g; }
  return {sig, trueR, hr};
}
const out=[];
for (const [seed,hr,rm,noise,jit,drop] of CASES){
  const d=make(seed,hr,rm,noise,jit,drop,125);
  hrvSig.length=0; d.sig.forEach(x=>hrvSig.push(x)); window._hrv=null; window._hrvQuality=null;
  heartHRV();
  const last=d.sig.filter(x=>x.t>d.sig[d.sig.length-1].t-12000);
  const rs=heartResample(last,30); const pul=posPulse(rs.R,rs.G,rs.B,30); const f=heartBandpass(pul,30,0.7,3.0);
  const sp=heartSpectrum(f,30); const hz=heartPeakHz(sp,0.7,3.0);
  out.push({hr:hr, estHR:hz*60, trueRMSSD:d.trueR, q:window._hrvQuality, rmssd: window._hrv?window._hrv.rmssd:null});
}
console.log(JSON.stringify(out,null,0));
'''


def _page_js():
    src = (ROOT / "core" / "axiom_harmony_unified_app.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "") == "PUBLIC_PAGE" for t in node.targets):
            page = node.value.value
            a, b = page.index("function posPulse("), page.index("function heartEstimate(")
            c, d = page.index("// ================= LENS ONE: CLEAN TIMING"), page.index("let _hrvReported = 0;")
            return page[a:b] + page[c:d]
    raise AssertionError("PUBLIC_PAGE not found")


def _run(cases):
    js = "var window={};\nconst CASES=" + json.dumps(cases) + ";\n" + _page_js() + DRIVER
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class LensOne(unittest.TestCase):
    def test_heart_rate_with_uneven_and_dropped_frames(self):
        # seed, bpm, true RMSSD (ms), noise, frame jitter (ms), share of frames dropped
        res = _run([[1, 72, 40, 0.05, 6, 0.05], [2, 95, 20, 0.05, 8, 0.10],
                    [3, 60, 60, 0.08, 10, 0.08], [7, 110, 10, 0.05, 6, 0.05]])
        for r in res:
            self.assertLess(abs(r["estHR"] - r["hr"]), 3.0, r)

    def test_noisy_signal_gives_no_hrv(self):
        res = _run([[4, 80, 35, 0.6, 8, 0.05]])
        self.assertEqual(res[0]["q"], "poor")
        self.assertIsNone(res[0]["rmssd"])

    def test_clean_signal_gives_hrv_near_the_truth(self):
        res = _run([[1, 72, 40, 0.05, 6, 0.05], [3, 60, 60, 0.08, 10, 0.08]])
        for r in res:
            self.assertEqual(r["q"], "clean", r)
            self.assertLess(abs(r["rmssd"] - r["trueRMSSD"]), 0.25 * r["trueRMSSD"], r)

    def test_noise_free_signal_is_exact(self):
        res = _run([[2, 95, 20, 0.0, 0, 0], [5, 70, 15, 0.0, 0, 0]])
        for r in res:
            self.assertLess(abs(r["rmssd"] - r["trueRMSSD"]), 3.5, r)


if __name__ == "__main__":
    unittest.main()
