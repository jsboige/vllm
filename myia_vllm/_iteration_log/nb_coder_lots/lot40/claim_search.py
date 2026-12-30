"""claim_search.py <candidates.txt> : for every candidate page, the same search pubx.py runs at the leaf
(`repo:jsboige/CoursIA is:open "<target>" in:body,comments`), so that a page whose Rust twin is already claimed by
another lot, another lane, or an open PR of this lane is dropped BEFORE it is read. Measured 30/12 06:52Z : Lean-19
passed a title-only search and was refused at the leaf (its twin is in the PR #35599 of this lane, and its target is
one of the 40 paths of the lot #35257 of another lane)."""
import subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8")
bases = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip() and l.strip().endswith(".ipynb")]
def search(q):
    r = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f", "q=" + q,
                        "--jq", '.items[]|"\\(.number) \\(.state) \\(.title[0:100])"'],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        return None, r.stderr[:200]
    return r.stdout, None
free, taken = [], []
for b in bases:
    tgt = b.replace("-Python.ipynb", "-Rust.ipynb")
    q = f'repo:jsboige/CoursIA is:open "{tgt}" in:body,comments'
    out, err = search(q)
    if out is None:
        print("SEARCH FAILED", tgt, err); time.sleep(5); continue
    hits = [h for h in out.splitlines() if h.strip()]
    if hits:
        taken.append((tgt, hits))
        print("PRIS :", tgt)
        for h in hits[:4]:
            print("       ", h)
    else:
        free.append(tgt)
        print("LIBRE:", tgt)
    time.sleep(2.2)
print(f"\nlibres {len(free)} / {len(bases)}")
with open(sys.argv[1] + ".libres.txt", "w", encoding="utf-8") as h:
    h.write("\n".join(free))
with open(sys.argv[1] + ".pris.txt", "w", encoding="utf-8") as h:
    for t, hits in taken:
        h.write(t + "\n" + "\n".join("  " + x for x in hits) + "\n")
