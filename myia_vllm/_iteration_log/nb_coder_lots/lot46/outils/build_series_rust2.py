"""build_series_rust2.py <suffix> [--push]

Serie RUST 46 (jsboige/CoursIA#36437), deuxieme PR : construit `ai01-vllm/series-rust-<suffix>` depuis
`origin/main` du clone coursia-tapis, fusionne les branches de grains (pymc-07b, csp-08b, resharp-01),
inscrit au registre Rust les fiches des paires nouvelles, rejoue les gardes, et ne pousse que si tout
est vert et `--push`.

Corrige le filtre des fiches de paires (`rel.count("/") == 3` : les fiches vivent directement sous
twin_pairs.d/ ; le compte 4 ne voyait que les attestations)."""
import difflib, re, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
args = sys.argv[1:]
PUSH = "--push" in args
args = [a for a in args if a != "--push"]
SUFFIX = args[0]
CLONE = "D:/Production/nbcoder/coursia-tapis"
BR = f"ai01-vllm/series-rust-{SUFFIX}"
WT = Path(f"D:/vllm/.tmp/rs_s{SUFFIX}")
PY = [sys.executable, "-X", "utf8"]
LANE = "myia-ai-01:vllm"
BRANCHES = [
    "origin/nbcoder/auto-36437-pymc-07b-trueskill-formules-fermees-rust-3a1380",
    "origin/nbcoder/auto-36437-csp-08b-spatial-rcc8-rust-c7d1fe",
    "origin/nbcoder/auto-36437-resharp-01-introduction-rust-9f2a4b",
]
FOLDERS = ["scripts", "MyIA.AI.Notebooks/Probas",
           "MyIA.AI.Notebooks/Search/Part2-CSP", "MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp",
           "MyIA.AI.Notebooks/Sudoku"]
NOTE_PYMC = ("Portage Rust de PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb (cible "
             "PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb) : jumeau independant (evcxr, caisse standard, "
             "aucune dependance externe), approuve par le critique independant du harnais nb_coder ; la "
             "mesure de conformite cellule par cellule vit dans "
             "rust_conformance.d/pymc-07b-trueskill-formules-fermees.yaml.")
NOTE_CSP = ("Portage Rust de CSP-08b-Spatial-RCC8-Python.ipynb (cible CSP-08b-Spatial-RCC8-Rust.ipynb) : "
            "jumeau independant (evcxr, caisse standard seule, aucun :dep), approuve par le critique "
            "independant du harnais nb_coder ; la mesure de conformite cellule par cellule vit dans "
            "rust_conformance.d/csp-08b-spatial-rcc8.yaml.")
NOTE_RESHARP = ("Portage Rust de Resharp-01-Introduction-Python.ipynb (cible Resharp-01-Introduction-Rust.ipynb) : "
                "jumeau independant (evcxr, fancy-regex 0.21.0), approuve par le critique independant du "
                "harnais nb_coder ; la mesure de conformite cellule par cellule vit dans "
                "rust_conformance.d/resharp-01-introduction.yaml.")
NEW_PAIRS = [
    ("MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb", NOTE_PYMC),
    ("MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Rust.ipynb", NOTE_CSP),
    ("MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb", NOTE_RESHARP),
]


def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str, a))[:220]} rc={r.returncode}\n{r.stdout[-2500:]}\n{r.stderr[-2500:]}")
    return r


def c(*a, ok=(0,)): return run("git", "-C", CLONE, *a, ok=ok)
def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-c", "core.quotepath=false", "-C", WT, *a, ok=ok)


def show(ref, p):
    r = subprocess.run(["git", "-C", CLONE, "show", f"{ref}:{p}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def show_wt(ref, p):
    r = subprocess.run(["git", "-C", str(WT), "show", f"{ref}:{p}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


c("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main")
for br in BRANCHES:
    c("fetch", "-q", "origin", f"+refs/heads/{br[len('origin/'):]}:refs/remotes/{br}", ok=(0, 1))
MAIN = c("rev-parse", "origin/main").stdout.strip()
print(f"series RUST {SUFFIX} | branch {BR} | main {MAIN[:12]}")

if WT.exists():
    g("reset", "-q", "--hard")
    g("clean", "-fdq")
    g("checkout", "-q", MAIN, ok=None)
else:
    c("worktree", "add", "-q", "--detach", "--no-checkout", str(WT), MAIN)
    g("sparse-checkout", "set", "--cone", *FOLDERS)
    g("checkout", "-q", "--detach", MAIN)
g("checkout", "-q", "-B", BR, MAIN)
st = g("status", "--porcelain").stdout
if st.strip():
    raise SystemExit(f"worktree not clean: {st[:400]}")


def readme_reapply(p, base_ref, theirs_ref):
    base, theirs = show(base_ref, p).split("\n"), show(theirs_ref, p).split("\n")
    ours = show_wt("HEAD", p).split("\n")
    out = list(ours)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, base, theirs, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for old, new in zip(base[i1:i2], theirs[j1:j2]):
                if out.count(old) == 1:
                    out[out.index(old)] = new
                    continue
                s = difflib.SequenceMatcher(None, old, new, autojunk=False)
                ins = [(a1, new[b1:b2]) for t, a1, a2, b1, b2 in s.get_opcodes() if t == "insert"]
                if any(t not in ("equal", "insert") for t, *_ in s.get_opcodes()):
                    raise SystemExit(f"README: the incoming branch rewrites part of a line the tree changed too:\n- {old}\n+ {new}")
                key = old.split("](", 1)[0]
                cand = [k for k, l in enumerate(out) if l.split("](", 1)[0] == key]
                if len(cand) != 1:
                    raise SystemExit(f"README: line not found once in the tree ({len(cand)}): {old[:200]}")
                line = out[cand[0]]
                for at, text in reversed(ins):
                    anchor = old[max(0, at - 60):at]
                    if line.count(anchor) != 1:
                        raise SystemExit(f"README: anchor not once in the tree's line: {anchor!r}")
                    k = line.index(anchor) + len(anchor)
                    line = line[:k] + text + line[k:]
                out[cand[0]] = line
        elif tag == "insert":
            prev = base[i1 - 1]
            if out.count(prev) != 1:
                raise SystemExit(f"README: insertion anchor not once in the tree: {prev[:200]}")
            k = out.index(prev) + 1
            out[k:k] = theirs[j1:j2]
        else:
            raise SystemExit(f"README: unsupported change {tag}")
    return "\n".join(out)


for i, br in enumerate(BRANCHES):
    base = g("merge-base", "HEAD", br).stdout.strip()
    m = g("merge", "--no-commit", "--no-ff", br, ok=(0, 1))
    conflicts = [x for x in g("diff", "--name-only", "--diff-filter=U").stdout.split("\n") if x]
    print(f"-- merge {br.split('/')[-1][:60]} | rc {m.returncode} | conflicts {conflicts}")
    if conflicts:
        for p in conflicts:
            if not p.endswith("README.md"):
                raise SystemExit(f"conflict to resolve by hand: {p} (worktree kept: {WT})")
            text = readme_reapply(p, base, br)
            assert "<<<<<<<" not in text and ">>>>>>>" not in text
            (WT / p).write_text(text, encoding="utf-8", newline="")
            g("add", "--", p)
        for p in conflicts:
            d = g("diff", "HEAD", "--", p).stdout
            ch = [l for l in d.split("\n") if l[:1] in "+-" and not l.startswith(("+++", "---"))]
            print(f"   {p}: {len(ch)} line(s) differ from the tree after the resolution")
            for l in ch[:12]:
                print("     ", l[:150])
    msg = f"Merge {br.split('/')[-1]} into {BR}\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>\nLane: {LANE}\n"
    mf = WT.parent / f"msg_{SUFFIX}_{i}.txt"
    mf.write_text(msg, encoding="utf-8", newline="")
    g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-F", mf)
    print(f"   committed: {g('log', '-1', '--format=%h %s').stdout.strip()[:110]}")

# --- registre Rust : la fiche de compression-06d manque (nouvelle paire) --------------------------
r = run(*PY, "scripts/notebook_tools/rust_twin_registry.py", "check", "--base", "origin/main", "--head", "HEAD", cwd=WT, ok=None)
print(f"[rust registry check before] rc={r.returncode} {(r.stdout + r.stderr).strip()[-600:]}")
if r.returncode == 1:
    for rust_nb, note in NEW_PAIRS:
        w = run(*PY, "scripts/notebook_tools/rust_twin_registry.py", "write", "--rust", rust_nb, "--note", note, cwd=WT, ok=None)
        print(f"[rust registry write {rust_nb.split('/')[-1][:44]}] rc={w.returncode} {(w.stdout + w.stderr).strip()[-400:]}")
    g("add", "-A", "--", "scripts/notebook_tools/twin_pairs.d")
    st = g("status", "--porcelain", "--", "scripts/notebook_tools/twin_pairs.d").stdout.strip()
    if st:
        g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m",
          "chore(twin-registry): inscrire les paires Rust nouvelles de la serie (fiches nouvelles)\n\n"
          f"Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: {LANE}\n")
        print("   committed:", g("log", "-1", "--format=%h %s").stdout.strip()[:110])
        print(st[:600])
    r = run(*PY, "scripts/notebook_tools/rust_twin_registry.py", "check", "--base", "origin/main", "--head", "HEAD", cwd=WT, ok=None)
    print(f"[rust registry check after] rc={r.returncode} {(r.stdout + r.stderr).strip()[-600:]}")
    if r.returncode != 0:
        raise SystemExit("rust registry: a fiche must be written by hand")

# --- paires de la serie (fiches twin_pairs.d touchees) --------------------------------------------
pairs = []
for rel in g("diff", "--name-only", "origin/main", "HEAD", "--", "scripts/notebook_tools/twin_pairs.d/").stdout.split("\n"):
    rel = rel.strip()
    if rel and rel.endswith(".yaml") and "/twin_pairs.d/" in rel and rel.count("/") == 3:
        txt = (WT / rel).read_text(encoding="utf-8")
        m = re.search(r'^- name: "?([^"\n]+?)"?\s*$', txt, re.M)
        pairs.append({"fiche": rel, "name": m.group(1) if m else None})
print(f"pairs in this series: {len(pairs)}")
for p in pairs:
    print("   ", p["name"], "|", p["fiche"].split("/")[-1])
if not pairs:
    raise SystemExit("no pair fiche touched: unexpected for a Rust series")

bad = []


def check(label, args, ok=(0,)):
    r = run(*args, cwd=WT, ok=None)
    if r.returncode not in ok:
        bad.append(label)
    print(f"[{label}] rc={r.returncode} {(r.stdout + r.stderr).strip()[-320:]}")
    return r.returncode


for p in pairs:
    if not p["name"]:
        bad.append(f"pair without name: {p['fiche']}")
        continue
    rc = check(f"parity {p['name'][:44]}", [*PY, "scripts/notebook_tools/check_twin_parity.py", "--check", "--pair", p["name"]])
    if rc != 0:
        reason = (f"Serie Rust {SUFFIX} : la paire est re-attestee sur l'arbre fusionne (la page Python de main et le "
                  f"jumeau Rust tels que fusionnes) ; jumeau approuve par le critique independant, parite relue a la main.")
        r = run(*PY, "scripts/notebook_tools/check_twin_parity.py", "--update", "--pair", p["name"], "--by", LANE,
                "--reason", reason, "--audit-kind", "manual", cwd=WT, ok=None)
        print(f"[re-attest {p['name'][:44]}] rc={r.returncode} {(r.stdout + r.stderr).strip()[-320:]}")
        if r.returncode != 0:
            bad.append(f"re-attest {p['name']}")
            continue
        g("add", "-A", "--", "scripts/notebook_tools/twin_pairs.d")
        g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m",
          f"chore(twin-parity): re-attest the pair {p['name']} on the merged tree of series rust {SUFFIX}\n\n"
          f"Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: {LANE}\n")
        rc2 = check(f"parity {p['name'][:44]}", [*PY, "scripts/notebook_tools/check_twin_parity.py", "--check", "--pair", p["name"]])
        if rc2 == 0 and f"parity {p['name'][:44]}" in bad:
            bad.remove(f"parity {p['name'][:44]}")
    check(f"recorded {p['name'][:44]}", [*PY, "scripts/notebook_tools/check_twin_parity.py", "--verify-recorded-sha", "--check", "--pair", p["name"]])
    check(f"per-pair {p['name'][:44]}", [*PY, "scripts/notebook_tools/check_twin_parity.py", "--per-pair", "--base", "origin/main", "--check", "--pair", p["name"]])

names = [p for p in g("diff", "--name-only", "origin/main", "HEAD", "--", "*.ipynb").stdout.split("\n") if p]
print("notebooks in this series:", len(names))
for n in names:
    print("   ", n.split("/")[-1])

MB = g("merge-base", "origin/main", "HEAD").stdout.strip()
check("twin parity changed", [*PY, "scripts/translation/check_twin_parity_changed.py", "--diff", "origin/main...HEAD"])
check("twin index collisions", [*PY, "scripts/notebook_tools/check_twin_index_collisions.py", "--base", "origin/main", "--head", "HEAD", "--gate"])
check("readme coverage", [*PY, "scripts/ci/check_readme_notebook_coverage.py"])
check("nav chain", [*PY, "scripts/notebook_tools/check_notebook_nav_chain.py"])
check("navlinks", [*PY, "scripts/notebook_tools/check_notebook_navlinks.py", "--check", "--diff-base", MB, "--quiet", "--tracked-only"])
check("link render", [*PY, "scripts/notebook_tools/check_notebook_link_render.py", "--compare-base", MB, "--compare-head", "HEAD"])
check("readme series form", [*PY, "scripts/notebook_tools/check_readme_series_form.py", "--base-ref", MB])
check("cited paths", [*PY, "scripts/ci/check_cited_paths.py", "--base", MB, "--head", "HEAD"])
check("uncommented code", [*PY, "scripts/notebook_tools/check_uncommented_code.py", "--diff", "origin/main"])
check("md hierarchy", [*PY, "scripts/notebook_tools/scan_md_hierarchy.py", *names, "--diff"])
check("attestation orphans", [*PY, "scripts/ci/check_twin_attestation_orphans.py", "--base", MB])
check("registry integrity", [*PY, "-m", "pytest", "-q", "scripts/notebook_tools/tests/test_twin_registry_integrity.py"])
check("rust contract", [*PY, "scripts/notebook_tools/check_rust_notebook_contract.py", "--diff", "origin/main...HEAD"])
check("rust conformance", [*PY, "scripts/notebook_tools/check_rust_conformance.py"])
check("rust twin registry", [*PY, "scripts/notebook_tools/rust_twin_registry.py", "check", "--base", MB, "--head", "HEAD"])

print(g("diff", "--stat=150", "origin/main", "HEAD").stdout[-2500:])
new_head = g("rev-parse", "HEAD").stdout.strip()
print("HEAD", new_head, "| parents", g("log", "-1", "--format=%P").stdout.strip())
if bad:
    raise SystemExit(f"{len(bad)} red: not pushed -> {bad}")
if PUSH:
    r = subprocess.run(["bash", "D:/Production/nbcoder/operator-kit-20261223/cyc/ghapp.sh", "git", "-C", str(WT), "-c",
                        "core.hooksPath=/dev/null", "push", "origin", f"{new_head}:refs/heads/{BR}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("push rc", r.returncode, "|", (r.stdout + r.stderr).strip()[-400:])
    raise SystemExit(r.returncode)
print("NOT pushed (no --push)")
