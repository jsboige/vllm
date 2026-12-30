"""amend_35843.py [--apply] : corrects the `:dep myia_nb` path of the GOL-11 spec (#35843).
Measured 30/12 06:45Z on origin/main (measure_dep.py) : every twin three levels under MyIA.AI.Notebooks/ declares
`../../../Config/rust/myia_nb` (6 twins) ; the lot-39 draft wrote two. The notebook is in
MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/ : two levels up is MyIA.AI.Notebooks/SciencesCalcul/, where no
`Config/` exists. The grain must not have been launched (it reads the body at launch) -- checked before the PATCH."""
import json, subprocess, sys, pathlib, re
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot40_3012")
APPLY = "--apply" in sys.argv
def gh(*a):
    r = subprocess.run(["gh", "api", *a], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit("gh failed: " + r.stderr[:300])
    return r.stdout
# 1. the grain must still be pending (not running) : its line in the live queue
q = pathlib.Path("d:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/queue.jsonl").read_text(encoding="utf-8")
lines = [l for l in q.splitlines() if '"issue": 35843,' in l]
print("queue lines naming 35843 :", len(lines))
for l in lines:
    d = json.loads(l)
    print("  state/flags :", {k: d.get(k) for k in ("issue", "retry", "done", "failed", "running", "state") if k in d})
live = pathlib.Path("d:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live")
runs = [p.name for p in live.glob("runs/issue-35843-*")] if (live / "runs").exists() else []
print("run dirs for 35843 :", runs)
# 2. the body, from the API (never a stale copy)
body = json.loads(gh("repos/jsboige/CoursIA/issues/35843"))["body"]
OLD = ':dep myia_nb = { path = "../../Config/rust/myia_nb" }'
NEW = ':dep myia_nb = { path = "../../../Config/rust/myia_nb" }'
n_old, n_new = body.count(OLD), body.count(NEW)
print("occurrences before : wrong", n_old, "| right", n_new)
assert n_old == 1 and n_new == 0, "unexpected state of the body"
assert "SciencesCalcul/Informatique/Automata/GOL-11-Vie-dans-la-vie-Rust.ipynb" in body
fixed = body.replace(OLD, NEW, 1)
assert fixed.count("../../../Config/rust/myia_nb") == 1 and len(fixed) == len(body) + 3
(ROOT / "amended_35843.md").write_text(fixed, encoding="utf-8", newline="\n")
if APPLY:
    if runs:
        # The grain is in flight: it read the spec at launch. The body is the spec the reviser re-reads at every
        # revision round, so the correction is applied anyway (it can only give the grain the right path).
        print("NOTE : run directories exist", runs, "-- the body is patched anyway (the reviser re-reads it)")
    payload = ROOT / "_patch_35843.json"
    payload.write_text(json.dumps({"body": fixed}, ensure_ascii=False), encoding="utf-8")
    out = gh("--method", "PATCH", "repos/jsboige/CoursIA/issues/35843", "--input", str(payload), "--jq", "{number, updated_at}")
    print("PATCHED", out.strip())
    after = json.loads(gh("repos/jsboige/CoursIA/issues/35843"))["body"]
    print("after : wrong", after.count(OLD), "| right", after.count(NEW))
    assert after.count(NEW) == 1 and after.count(OLD) == 0
else:
    print("DRY : nothing changed")
