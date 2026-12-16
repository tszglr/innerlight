"""Shared helper: runs InnerLight's real main program beside this one."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("INNERLIGHT_REPO", "") or (str(ROOT.parent.parent) if (ROOT.parent.parent / "core" / "axiom_harmony_unified_app.py").exists() else "")
HAVE_REPO = bool(REPO) and Path(REPO, "core", "axiom_harmony_unified_app.py").exists()

PRELUDE = r'''
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(REPO, "core")); sys.path.insert(0, REPO); sys.path.insert(0, ROOT)
import axiom_harmony_unified_app as live
out = {}
'''


def run_live(driver, extra_env=None):
    env = {k: v for k, v in os.environ.items() if k not in ("AHP_DATA_SECRET", "AHP_PEPPER", "ADMIN_KEY", "ADMIN_USER")}
    env.update({"ADMIN_KEY": "test-admin-key", "AHP_KEEP_DATA": "0"})
    env.update(extra_env or {})
    code = "REPO=%r; ROOT=%r\n" % (REPO, str(ROOT)) + PRELUDE + driver + "\nprint(json.dumps(out))\n"
    p = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd="/tmp", timeout=600)
    if p.returncode != 0:
        raise AssertionError(p.stderr[-3000:])
    return json.loads(p.stdout.strip().splitlines()[-1])
