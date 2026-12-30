"""check38.py : the checks pubx.py runs on a leaf draft, run locally before publishing (read-only)."""
import json, re, subprocess, sys, pathlib
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot38_3012")
cfg = json.loads((ROOT / "lot38.json").read_text(encoding="utf-8"))
CLONE = "D:/Production/nbcoder/coursia-tapis"
def tree(p):
    return subprocess.run(["git", "-C", CLONE, "cat-file", "-e", "origin/main:" + p], capture_output=True).returncode == 0
bad = 0
for f in sorted((ROOT / "draft").glob("*.md")):
    L = f.read_text(encoding="utf-8").replace("\r\n", "\n")
    src = re.search(r"- Source Python : `([^`]+)`", L).group(1)
    tgt = re.search(r"- Cible Rust : `([^`]+)`", L).group(1)
    first = re.search(r"MyIA\.AI\.Notebooks/\S*?-Rust\.ipynb", L).group(0)
    errs = []
    if first != tgt:
        errs.append(("first rust path", first, tgt))
    if not any(x["target"] == tgt for x in cfg["leaves"]):
        errs.append(("target not in the lot", tgt))
    if "## Tolerances" not in L:
        errs.append("no Tolerances")
    if "## Interdits" not in L:
        errs.append("no Interdits")
    if len(L.encode()) >= 60000:
        errs.append(("too big", len(L.encode())))
    m = re.search(r"(?i)d:[/\\]|\.tmp", L)
    if m:
        errs.append(("local path", m.group(0)))
    blob = re.search(r"carnet source `([0-9a-f]{12})`", L)
    if not blob:
        errs.append("no source blob")
    else:
        now = subprocess.run(["git", "-C", CLONE, "rev-parse", "origin/main:" + src], capture_output=True, text=True).stdout.strip()
        if not now.startswith(blob.group(1)):
            errs.append(("source drifted", blob.group(1), now))
    if tree(tgt):
        errs.append(("target exists", tgt))
    if "Spec portage Rust" not in L.split("\n")[0]:
        errs.append(("first line", L.split("\n")[0][:60]))
    if "#99999" in L:
        errs.append("placeholder parent left")
    if not re.search(r"^Parent : #35822$", L, re.M):
        errs.append("parent line")
    print(f"{f.name:<24} bytes {len(L.encode()):6d} | " + ("OK" if not errs else "PROBLEM " + str(errs)))
    bad += bool(errs)
print("problems:", bad)
raise SystemExit(1 if bad else 0)
