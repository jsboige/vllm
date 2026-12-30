"""check40.py : the checks pubx.py runs on a leaf draft, run locally before publishing (read-only).
Also replays the gate's own reader on each `## Tolerances` table (the harness source, read-only) so that
a row written for a cell is read FOR that cell, and checks that the `:dep myia_nb` path has one `../` per
directory between the notebook and MyIA.AI.Notebooks/ (convention measured on origin/main, 30/12 06:45Z)."""
import json, re, subprocess, sys, pathlib, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot40_3012")
cfg = json.loads((ROOT / "lot40.json").read_text(encoding="utf-8"))
CLONE = "D:/Production/nbcoder/coursia-tapis"
HARNESS = pathlib.Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder/nb_coder_integrate.py")
state = ROOT / "lot40.state.json"
parent = None
if state.exists():
    m = re.search(r"\d{4,6}", state.read_text(encoding="utf-8"))
    parent = m.group(0) if m else None
spec = importlib.util.spec_from_file_location("nbi", HARNESS)
nbi = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(nbi)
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
    elif parent and not re.search(r"^Parent : #" + parent + r"$", L, re.M):
        errs.append("parent line")
    # the `:dep myia_nb` path : one `../` per directory between the notebook and MyIA.AI.Notebooks/
    dep = re.search(r":dep myia_nb = \{ path = \"([^\"]+)\" \}", L)
    depth = tgt[len("MyIA.AI.Notebooks/"):].count("/")
    if dep:
        ups = dep.group(1).count("../")
        if ups != depth or dep.group(1) != "../" * depth + "Config/rust/myia_nb":
            errs.append((":dep depth", dep.group(1), "expected", "../" * depth + "Config/rust/myia_nb"))
    elif "crate locale `myia_nb`" in L:
        errs.append("myia_nb named without a :dep path")
    rows = nbi.parse_spec_tolerance_rows(L)
    kinds = {c: [nbi._spec_one_row_kind(r) for r in rs] for c, rs in rows.items()}
    numbers = {c: [nbi._declared_line_numbers(r) for r in rs if nbi._spec_one_row_kind(r) == "line_gap"]
               for c, rs in rows.items()}
    print(f"{f.name:<14} bytes {len(L.encode()):6d} | dep {'../' * depth if dep else '-'} | rows by cell: {kinds} | "
          f"line_gap lines: {numbers} | " + ("OK" if not errs else "PROBLEM " + str(errs)))
    bad += bool(errs)
print("problems:", bad)
raise SystemExit(1 if bad else 0)
