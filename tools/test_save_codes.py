"""
End-to-end check of the save-code fix (Claude's suggestion, for review).

Usage:
    python tools/test_save_codes.py <folder of the OLD InnerLight code> <folder of the NEW code>

It saves real stories with the OLD code, then proves, with the NEW code:
  1. With no new settings, everything works exactly as before.
  2. With AHP_DATA_SECRET and AHP_PEPPER set, every old story still opens,
     the one-time move finishes, and no return code is left in the file.
  3. Wrong codes, tampered stories, a wrong pepper and a missing context fail.
  4. After the move, stories no longer depend on ADMIN_KEY.
Each phase runs in its own Python process, like a real restart.
"""

import json
import os
import subprocess
import sys
import tempfile

PHASE = r'''
import json, os, sys, time
sys.path.insert(0, os.path.join(sys.argv[1], "core"))
import axiom_harmony_unified_app as m
m._rate_ok = lambda *a, **k: True          # the test makes many calls from one address
m._budget_ok = lambda *a, **k: True
c = m.app.test_client()
cmd = json.loads(sys.argv[2])
out = {}
if cmd["do"] == "save":
    codes = []
    for i, text in enumerate(cmd["texts"]):
        r = c.post("/api/memory/save", json={"summary": text,
            "conversation": [{"role": "user", "text": text}, {"role": "innerlight", "text": "I hear you."}]})
        j = r.get_json(); assert j["status"] == "ok", j
        codes.append(j["code"])
    out["codes"] = codes
elif cmd["do"] == "resume":
    res = []
    for code in cmd["codes"]:
        j = c.post("/api/memory/resume", json={"code": code}).get_json()
        res.append([j.get("status"), j.get("summary")])
    out["results"] = res
    if cmd.get("wait_move"):
        m._memory_start_move()
        for _ in range(600):
            if m._MEMORY_MOVE["done"] or not m._MEMORY_MOVE["started"]:
                break
            time.sleep(0.5)
        out["move"] = dict(m._MEMORY_MOVE)
        res2 = []
        for code in cmd["codes"]:
            j = c.post("/api/memory/resume", json={"code": code}).get_json()
            res2.append([j.get("status"), j.get("summary")])
        out["after_move"] = res2
print("RESULT:" + json.dumps(out))
'''


def run(code_dir, env_extra, cmd):
    env = {k: v for k, v in os.environ.items()
           if k not in ("AHP_DATA_SECRET", "AHP_PEPPER", "AHP_LEGACY_DATA_SECRET")}
    env.update(env_extra)
    p = subprocess.run([sys.executable, "-c", PHASE, code_dir, json.dumps(cmd)],
                       env=env, capture_output=True, text=True, timeout=1800)
    line = [l[l.index("RESULT:") + 7:] for l in p.stdout.splitlines() if "RESULT:" in l]
    if not line:
        print(p.stdout[-3000:], p.stderr[-3000:])
        raise SystemExit("phase crashed")
    return json.loads(line[0])


def main():
    old_dir, new_dir = sys.argv[1], sys.argv[2]
    tmp = tempfile.mkdtemp()
    mem = os.path.join(tmp, "innerlight_memory.json")
    base = {"MEMORY_FILE": mem, "ADMIN_KEY": "test-admin-key-not-real"}
    new_settings = {"AHP_DATA_SECRET": "test-ahp-secret-" + "a" * 40,
                    "AHP_PEPPER": "test-pepper-" + "b" * 40}
    texts = [f"Story {i}: a hard week, and a small good thing. Ünïcödé ✓ 日本 {i}" for i in range(25)]
    ok = True

    def check(name, cond):
        nonlocal ok
        ok = ok and cond
        print(("PASS " if cond else "FAIL ") + name)

    # A. stories saved by the OLD code, as they exist on the live site today
    old_codes = run(old_dir, base, {"do": "save", "texts": texts})["codes"]
    with open(mem) as f:
        before = f.read()
    check("old code stores return codes in plain text (the problem)",
          all(c.replace("-", "") in before for c in old_codes))

    # B. NEW code, settings NOT set: behaves exactly as before
    r = run(new_dir, base, {"do": "resume", "codes": old_codes})["results"]
    check("new code without settings: all old stories open",
          [x[1] for x in r] == texts)
    extra = run(new_dir, base, {"do": "save", "texts": ["Saved after the update, before the settings."]})["codes"]
    texts_all = texts + ["Saved after the update, before the settings."]
    codes_all = old_codes + extra

    # C. NEW code with settings on: two people return before the move ...
    early = run(new_dir, {**base, **new_settings}, {"do": "resume", "codes": codes_all[:2]})["results"]
    check("returning before the move: story opens and is moved on the spot",
          [x[1] for x in early] == texts_all[:2])
    # ... then the one-time move runs for everyone else
    r = run(new_dir, {**base, **new_settings}, {"do": "resume", "codes": codes_all, "wait_move": True})
    check("move finished", r["move"]["done"] and r["move"]["left_as_is"] == 0)
    print("     move counts:", {k: r["move"][k] for k in ("moved", "left_as_is", "total_old")})
    check("every story opens after the move", [x[1] for x in r["after_move"]] == texts_all)
    with open(mem) as f:
        after = f.read()
    store = json.loads(after)
    check("no return code left anywhere in the file",
          not any(c.replace("-", "") in after or c in after for c in codes_all))
    check("every entry is a scrambled stand-in", all(k.startswith("v2:") for k in store))
    check("every story locked with the pepper on",
          all(v["enc"].get("pepper") is True for v in store.values()))

    # D. a restart, then new saves the new way
    new_codes = run(new_dir, {**base, **new_settings}, {"do": "save", "texts": ["New story after the move."]})["codes"]
    with open(mem) as f:
        after2 = f.read()
    check("new save never writes its code", new_codes[0].replace("-", "") not in after2)
    r = run(new_dir, {**base, **new_settings}, {"do": "resume", "codes": codes_all + new_codes})["results"]
    check("after a restart, every story still opens", [x[1] for x in r] == texts_all + ["New story after the move."])

    # E. things that must fail
    r = run(new_dir, {**base, **new_settings}, {"do": "resume", "codes": ["MOON-0000-TIDE", "NOT-A-CODE"]})["results"]
    check("wrong codes find nothing", all(x[0] == "notfound" for x in r))
    r = run(new_dir, {**base, **new_settings, "AHP_PEPPER": "a-different-pepper"},
            {"do": "resume", "codes": codes_all[:3]})["results"]
    check("a different pepper cannot open stories", all(x[0] == "error" for x in r))
    r = run(new_dir, {**base, "AHP_PEPPER": new_settings["AHP_PEPPER"],
                      "AHP_DATA_SECRET": "a-different-secret"}, {"do": "resume", "codes": codes_all[:3]})["results"]
    check("a different AHP secret cannot even find stories", all(x[0] == "notfound" for x in r))
    k0 = next(iter(store))
    tampered = dict(store)
    t = dict(tampered[k0]); e = dict(t["enc"])
    raw = e["encrypted"]; e["encrypted"] = ("A" if raw[0] != "A" else "B") + raw[1:]
    t["enc"] = e; tampered[k0] = t
    with open(mem, "w") as f:
        json.dump(tampered, f)
    r = run(new_dir, {**base, **new_settings}, {"do": "resume", "codes": codes_all})["results"]
    check("a tampered story is refused, the rest still open",
          sum(1 for x in r if x[0] == "error") == 1 and sum(1 for x in r if x[0] == "ok") == len(codes_all) - 1)
    with open(mem, "w") as f:
        json.dump(store, f)

    # F. ADMIN_KEY no longer matters for moved stories
    r = run(new_dir, {**base, **new_settings, "ADMIN_KEY": "a-brand-new-admin-key"},
            {"do": "resume", "codes": codes_all})["results"]
    check("changing ADMIN_KEY after the move breaks nothing", [x[1] for x in r] == texts_all)

    # G. AHP itself: context binding and the pepper mark
    sys.path.insert(0, os.path.join(new_dir, "core"))
    os.environ.pop("AHP_PEPPER", None)
    from ahp_encryption import AxiomHarmonyProtocol as A
    rec = A("k").encrypt({"x": 1}, context="memory")
    check("story opens only in its own context",
          A("k").decrypt(rec, context="memory")["status"] == "Success"
          and A("k").decrypt(rec)["status"] == "Error")
    os.environ["AHP_PEPPER"] = "p1"
    check("record made before the pepper still opens after it is turned on",
          A("k").decrypt(rec, context="memory")["original_data"] == {"x": 1})
    rec2 = A("k").encrypt({"y": 2})
    os.environ.pop("AHP_PEPPER")
    check("record made with the pepper cannot open without it", A("k").decrypt(rec2)["status"] == "Error")
    v1 = A("k").encrypt_v1({"z": 3})
    os.environ["AHP_PEPPER"] = "p1"
    check("oldest-style record (no pepper mark) still opens", A("k").decrypt(v1)["original_data"] == {"z": 3})

    print("\nALL PASS" if ok else "\nSOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
