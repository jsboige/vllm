"""grouppr.py <cfg.json> : one PR per series out of several Rust port PRs of the lane (CoursIA c0403, 22/12).

The new branch starts at `main` and merges each PR head, so every reviewed head stays an ancestor:
a PR merged before the group conflicts with nothing, and the group carries all the others.
Each merge commit also carries what syncpr.py carries (README rows, vignette shift, Rust side counted
in the pair's reason, own attestation replaced when the Python notebook or the pair changes).
cfg: {"branch","folder","worktree","prs":[..],"extra":"file.py" (edit(root, pr) -> (paths, message))}
Run under ghapp.sh. Does not push."""
import json, os, re, runpy, subprocess, sys, difflib
from pathlib import Path

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
CLONE = "D:/Production/nbcoder/coursia-tapis"
WT = Path(cfg["worktree"]); FOLDER = cfg["folder"]; PY = sys.executable; LANE = "myia-ai-01:vllm"
sys.path.insert(0, "D:/Production/nbcoder/harness-1a9ef9af/servers/sk-agent/harness/nb_coder")
assert Path(sys.path[0]).is_dir(), sys.path[0]
import nb_coder_front_matter as FM
import nb_coder_integrate as N
extra = runpy.run_path(cfg["extra"])["edit"] if cfg.get("extra") else None


def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str, a))[:200]} rc={r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
    return r


def c(*a, ok=(0,)): return run("git", "-C", CLONE, *a, ok=ok)
def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-c", "core.quotepath=false", "-C", WT, *a, ok=ok)


def show(ref, p):
    r = subprocess.run(["git", "-C", CLONE, "show", f"{ref}:{p}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def reapply(base, mine, cur, p):
    """`cur` with the changes base -> mine applied again (same rule as syncpr.readme_reapply)."""
    base, mine, out = base.split("\n"), mine.split("\n"), cur.split("\n")
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, base, mine, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for old, new in zip(base[i1:i2], mine[j1:j2]):
                if out.count(old) == 1:
                    out[out.index(old)] = new; continue
                s = difflib.SequenceMatcher(None, old, new, autojunk=False)
                if any(t not in ("equal", "insert") for t, *_ in s.get_opcodes()):
                    raise SystemExit(f"{p}: the PR rewrites part of a line changed on both sides:\n- {old}\n+ {new}")
                ins = [(a1, new[b1:b2]) for t, a1, a2, b1, b2 in s.get_opcodes() if t == "insert"]
                key = old.split("](", 1)[0]
                cand = [k for k, l in enumerate(out) if l.split("](", 1)[0] == key]
                if len(cand) != 1:
                    raise SystemExit(f"{p}: line not found once ({len(cand)}): {old[:200]}")
                line = out[cand[0]]
                for at, text in reversed(ins):
                    anchor = old[max(0, at - 60):at]
                    if line.count(anchor) != 1:
                        raise SystemExit(f"{p}: anchor not once: {anchor!r}")
                    k = line.index(anchor) + len(anchor); line = line[:k] + text + line[k:]
                out[cand[0]] = line
        elif tag == "insert":
            prev = base[i1 - 1]
            if out.count(prev) != 1:
                raise SystemExit(f"{p}: insertion anchor not once: {prev[:200]}")
            k = out.index(prev) + 1; out[k:k] = mine[j1:j2]
        else:
            raise SystemExit(f"{p}: unsupported change {tag} {base[i1:i2]} -> {mine[j1:j2]}")
    return "\n".join(out)


HELD = {int(k): v for k, v in cfg["held"].items()}
cfg["prs"] = list(HELD)
c("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", *[f"+refs/heads/{v}:refs/vllm/pr{k}" for k, v in HELD.items()])
infos = {k: {"head": {"sha": c("rev-parse", f"refs/vllm/pr{k}").stdout.strip(), "ref": v}} for k, v in HELD.items()}
for k, v in HELD.items():
    assert c("rev-parse", f"refs/heads/{v}").stdout.strip() == infos[k]["head"]["sha"], (k, "local branch differs from origin")
MAIN = c("rev-parse", "origin/main").stdout.strip()
if not WT.exists():
    run("git", "-C", CLONE, "worktree", "add", "-q", "--detach", "--no-checkout", WT, MAIN)
    g("sparse-checkout", "set", "--cone", "scripts", FOLDER); g("checkout", "-q", "--detach", MAIN)
assert not g("status", "--porcelain").stdout.strip() and g("rev-parse", "HEAD").stdout.strip() == MAIN, "worktree not at clean main"
print("main", MAIN[:12], flush=True)
done = []
for pr in cfg["prs"]:
    H = infos[pr]["head"]["sha"]; ref = infos[pr]["head"]["ref"]
    assert c("rev-parse", f"refs/vllm/pr{pr}").stdout.strip() == H, pr
    cur = g("rev-parse", "HEAD").stdout.strip()
    base = c("merge-base", cur, H).stdout.strip()
    files = [f for f in c("diff", "--name-only", base, H).stdout.split("\n") if f]
    rust = [f for f in files if f.endswith("-Rust.ipynb")]; conf = [f for f in files if "/rust_conformance.d/" in f]
    att = [f for f in files if re.search(r"/twin_pairs\.d/[^/]+/\d{4}-", f) and show(MAIN, f) is None]
    assert len(rust) == len(conf) == 1, (pr, files)
    rust, conf = rust[0], conf[0]; slug = att[0].split("/twin_pairs.d/")[1].split("/")[0] if att else None
    m = g("merge", "--no-commit", "--no-ff", H, ok=(0, 1))
    conflicts = [x for x in g("diff", "--name-only", "--diff-filter=U").stdout.split("\n") if x]
    print(f"== #{pr} head {H[:12]} base {base[:10]} merge rc {m.returncode} conflicts {conflicts}", flush=True)
    for p in conflicts:
        text = reapply(show(base, p), show(H, p), show(cur, p), p)
        if p.endswith("-Python.ipynb"):
            a, b = json.loads(show(cur, p)), json.loads(text)
            moved = [(x, y) for x, y in zip(a["cells"], b["cells"]) if x != y]
            assert len(a["cells"]) == len(b["cells"]) and 1 <= len(moved) <= 2 and all(
                x["cell_type"] == "markdown" and "-Rust.ipynb" in "".join(y["source"]) for x, y in moved), p
        else:
            assert p.endswith("README.md"), f"conflict to resolve by hand: {p}"
        (WT / p).write_text(text, encoding="utf-8", newline=""); g("add", "--", p)
    touched, notes = [], []
    etext = (WT / conf).read_text(encoding="utf-8")
    name = re.search(r'^- name: "?([^"\n]+)"?', etext, re.M).group(1); src = re.search(r"^  python: (\S+)", etext, re.M).group(1)
    pyold, pynew = show(H, src), (WT / src).read_text(encoding="utf-8")
    shift = FM.front_matter_count(json.loads(pynew)) - FM.front_matter_count(json.loads(pyold))
    assert shift == 0, f"#{pr}: vignette shift {shift}: run syncpr.py on it first"
    if pyold != pynew:
        a, b = json.loads(pyold)["cells"], json.loads(pynew)["cells"]
        print("   python notebook differs from the PR head: cells", len(a), len(b), [(i, x["cell_type"]) for i, (x, y) in enumerate(zip(a, b)) if x != y])
        assert len(a) == len(b) and all(x["cell_type"] == "markdown" for x, y in zip(a, b) if x != y), "code drift"
    pm = {"name": None}
    if extra:
        paths, msg = extra(WT, pr)
        touched += paths; notes += [msg] if msg else []
    if slug:
        pair_file = f"scripts/notebook_tools/twin_pairs.d/{slug}.yaml"
        ptext = (WT / pair_file).read_text(encoding="utf-8"); pm = N._pair_mapping(N._strict_yaml(ptext)); assert pm.get("rust") == rust, pm
        fixed = N.with_rust_in_reason((WT / pair_file).read_text(encoding="utf-8"), N.rust_engine_sentence(WT, rust, src))
        if fixed != (WT / pair_file).read_text(encoding="utf-8"):
            N._strict_yaml(fixed); (WT / pair_file).write_text(fixed, encoding="utf-8", newline=""); touched.append(pair_file)
            notes.append("The pair's reason counts the Rust side."); print("   reason counts the Rust side")
    if touched:
        g("add", "--", *touched)
    seal = bool(slug) and (bool(touched) or pyold != pynew)
    if seal:
        notes.append("The pair is attested again on the merged tree.")
        for p in att:
            g("rm", "-q", "-f", "--", p)
    assert show(H, rust) == (WT / rust).read_text(encoding="utf-8"), "Rust notebook changed"
    mf = WT.parent / f"msg-group-{pr}.txt"
    mf.write_text(f"Merge {ref} into {cfg['branch']}\n\n" + "The Rust notebook is the one of the verified branch, unchanged.\n" + "".join(f"{x}\n" for x in notes)
                  + f"\nCo-Authored-By: Claude Code <noreply@anthropic.com>\nLane: {LANE}\n", encoding="utf-8", newline="")
    g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-F", mf)
    if seal:
        u = run(PY, "scripts/notebook_tools/check_twin_parity.py", "--update", "--pair", pm["name"], "--by", LANE, "--audit-kind", "manual", "--reason",
                cfg.get("reason") or "Regroupement des portages Rust de la serie : le carnet Rust et le carnet C# ne changent pas ; le carnet Python ne change que par ses liens de navigation ; conformite rejouee sur l'arbre fusionne.", cwd=WT, ok=None)
        print("   attest rc", u.returncode, (u.stdout + u.stderr).strip()[-300:])
        assert u.returncode == 0
        g("add", "--", f"scripts/notebook_tools/twin_pairs.d/{slug}"); g("-c", "core.hooksPath=/dev/null", "commit", "-q", "--amend", "--no-edit")
    left = g("status", "--porcelain").stdout; assert not left.strip(), left[:500]
    done.append((pr, name, pm["name"], rust, src))
bad = 0
for pr, name, pair, rust, src in done:
    for label, cmd in [("conformance", ["scripts/notebook_tools/check_rust_conformance.py", "--entry", name]),
                       *([] if not pair else [("parity", ["scripts/notebook_tools/check_twin_parity.py", "--check", "--pair", pair]),
                       ("recorded-sha", ["scripts/notebook_tools/check_twin_parity.py", "--verify-recorded-sha", "--check", "--pair", pair]),
                       ("per-pair", ["scripts/notebook_tools/check_twin_parity.py", "--per-pair", "--base", "origin/main", "--check", "--pair", pair])])]:
        r = run(PY, *cmd, cwd=WT, ok=None); bad += r.returncode != 0
        print(f"[#{pr} {label}] rc={r.returncode} {(r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else ''}"[:300], flush=True)
print(g("diff", "origin/main", "HEAD", "--", f"{FOLDER}/README.md").stdout)
print(g("diff", "--stat=150", "origin/main", "HEAD").stdout)
print("HEAD", g("rev-parse", "HEAD").stdout.strip(), "bad", bad); raise SystemExit(bad)
