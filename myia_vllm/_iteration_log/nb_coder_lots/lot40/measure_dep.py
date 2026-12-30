"""measure_dep.py : the `:dep` path of the local crate myia_nb as the twins on origin/main declare it, by folder depth.
Answers one question before lot 40 is written: how many `..` for a carnet one, two, three levels under MyIA.AI.Notebooks/."""
import json, re, subprocess, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
REPO = "D:/Production/nbcoder/coursia-tapis"
def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
tree = git("ls-tree", "-r", "--name-only", "origin/main").splitlines()
rust = [t for t in tree if t.endswith("-Rust.ipynb")]
tally = collections.Counter()
examples = {}
for p in rust:
    nb = json.loads(git("show", f"origin/main:{p}"))
    src = "\n".join("".join(c.get("source", [])) for c in nb.get("cells", []) if c.get("cell_type") == "code")
    m = re.search(r":dep\s+myia_nb\s*=\s*\{\s*path\s*=\s*\"([^\"]+)\"", src)
    if not m:
        continue
    depth = p[len("MyIA.AI.Notebooks/"):].count("/")          # directories between the notebook and MyIA.AI.Notebooks/
    ups = m.group(1).count("../")
    tally[(depth, ups)] += 1
    examples.setdefault((depth, ups), p.replace("MyIA.AI.Notebooks/", ""))
for (d, u), n in sorted(tally.items()):
    print(f"depth {d} | '../' x{u} | {n} jumeaux | ex. {examples[(d, u)]}")
print("jumeaux Rust sur origin/main :", len(rust), "| avec myia_nb :", sum(tally.values()))
print("crate :", [t for t in tree if t.endswith("rust/myia_nb/Cargo.toml")])
