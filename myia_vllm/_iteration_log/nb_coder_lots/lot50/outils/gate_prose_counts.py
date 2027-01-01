"""gate_prose_counts — rejoue en lecture seule la porte `prose-counts` du harnais epingle sur un carnet construit.

Reproduit `prose_counts_gate` (nb_coder_driver.py l.8952-9005) : le carnet seul dans un arbre temporaire
neuf, l'organe du depot avec `--all --root <arbre> --strict`, puis chaque extrait retrouve dans les
cellules markdown. N'ecrit rien dans le depot ; l'arbre temporaire vit dans le scratch du cycle.

Usage : python -X utf8 -B gate_prose_counts.py <carnet construit.ipynb> <chemin relatif dans le depot> [d'autres paires...]
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOL = Path("D:/CoursIA/scripts/notebook_tools/check_prose_quantitative_claims.py")
REPO = "D:/CoursIA"
SCRATCH = "D:/vllm/.tmp/cyc0730"
ROW_RE = re.compile(r"^\s+(\S.*?)\s{2}\((\d+)\)\s{2}(.*)$")

args = sys.argv[1:]
for built_s, rel in zip(args[0::2], args[1::2]):
    built = Path(built_s)
    with tempfile.TemporaryDirectory(prefix="repo-guards-", dir=SCRATCH) as root:
        dest = Path(root) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(built.read_bytes())
        pr = subprocess.run([sys.executable, str(TOOL), "--all", "--root", root, "--strict"], cwd=REPO,
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
                            env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
    print("=" * 100)
    print(built.parent.name, "/", built.name, "| rc", pr.returncode)
    snippets = []
    for ln in (pr.stdout or "").splitlines():
        if ln.startswith("[ALLOWLIST"):
            break
        m = ROW_RE.match(ln)
        if m:
            snippets += [x.strip() for x in m.group(3).split(", ") if x.strip()]
    nb = json.loads(built.read_text(encoding="utf-8"))
    md = [(i, "".join(c.get("source") or []) if isinstance(c.get("source"), list) else str(c.get("source") or ""))
          for i, c in enumerate(nb.get("cells") or []) if c.get("cell_type") == "markdown"]
    for sn in snippets:
        where = [(i, ln.strip()[:230]) for i, t in md for ln in t.splitlines() if sn in ln]
        print("  compteur « %s »" % sn)
        for i, ln in where[:4]:
            print("     cellule %d : %s" % (i, ln))
        if not where:
            print("     (aucune cellule markdown du carnet ne le contient)")
    if not snippets:
        print("  (aucun compteur releve)")
        print("  stdout:", (pr.stdout or "")[-600:])
        print("  stderr:", (pr.stderr or "")[-400:])
