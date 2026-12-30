"""guards8.py : the repository guards of the grouped worktree, run with cwd=WT (read-only, then the same as ict29/guards.sh)."""
import subprocess, sys, glob, os, re
sys.stdout.reconfigure(encoding="utf-8")
WT = "D:/vllm/.tmp/grp_s8_3012"
PY = "D:/roo-extensions/mcps/internal/servers/sk-agent/venv/Scripts/python.exe"
BODY = "D:/vllm/.tmp/cyc30b/body8.md"
T = "scripts/notebook_tools"

def sh(*a):
    r = subprocess.run(["git", "-C", WT, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip()

MB = sh("merge-base", "origin/main", "HEAD")
names = [p for p in sh("diff", "--name-only", "origin/main", "HEAD", "--", "*.ipynb").split("\n") if p]
print("merge-base", MB[:12], "| notebooks", len(names))
out = open("D:/vllm/.tmp/cyc30b/guards8.out", "w", encoding="utf-8")

def r(label, *cmd, timeout=300):
    try:
        p = subprocess.run([str(x) for x in cmd], cwd=WT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        rc, tail = p.returncode, (p.stdout + p.stderr).strip().splitlines()
        last = tail[-1][:220] if tail else ""
    except subprocess.TimeoutExpired:
        rc, last = -1, "TIMEOUT"
    line = f"== {label} rc={rc} : {last}"
    print(line); out.write(line + "\n"); out.flush()
    return rc

bad = 0
bad += r("density", PY, T + "/pedagogy_density.py", "--paths", *names) != 0
bad += r("hier", PY, T + "/scan_md_hierarchy.py", *names, "--diff") != 0
bad += r("nav", PY, T + "/check_notebook_navlinks.py", "--check", "--diff-base", MB, "--quiet", "--tracked-only") != 0
bad += r("render", PY, T + "/check_notebook_link_render.py", "--compare-base", MB, "--compare-head", "HEAD") != 0
bad += r("form", PY, T + "/check_readme_series_form.py", "--base-ref", MB) != 0
bad += r("cited", PY, "scripts/ci/check_cited_paths.py", "--base", MB, "--head", "HEAD") != 0
bad += r("uncomm", PY, T + "/check_uncommented_code.py", "--diff", "origin/main") != 0
bad += r("collapse", PY, T + "/check_output_collapse.py", "origin/main", "--pr-body-file", BODY) != 0
for n in names:
    if n.endswith("Python.ipynb"):
        bad += r("md-" + os.path.basename(n)[:-12], PY, T + "/detect_md_content_loss.py", n, "--base", "origin/main", "--check", "--pr-body-file", BODY) != 0
bad += r("orphans", PY, "scripts/ci/check_twin_attestation_orphans.py", "--base", MB) != 0
bad += r("integ", PY, "-m", "pytest", "-q", T + "/tests/test_twin_registry_integrity.py") != 0
print("guards bad:", bad)
out.close()
raise SystemExit(1 if bad else 0)
