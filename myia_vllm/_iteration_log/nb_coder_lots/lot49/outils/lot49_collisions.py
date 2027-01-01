"""lot49_collisions.py — qui parle deja de mes cibles candidates ?

Pour chaque nom de fichier cible : les issues ouvertes (titre et corps ; puis les
commentaires des issues de lot) et les PR ouvertes (titre et corps ; puis les fichiers
touches des PR Rust). Une collision = la cible est deja portee par une autre lane ->
refusee a l'admission (mesure 01/01, HMM-Viterbi).

Usage : lot49_collisions.py <liste.json>   (entrees avec une cle "target")
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GHAS = "d:/roo-extensions/scripts/github/gh-as.sh"
REPO = "jsboige/CoursIA"
cands = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
NOMS = [Path(c["target"]).name for c in cands]
LOTS = re.compile(r"lot\b|\[origami|parit[ée]\s*rust|\[spec-draft\]|jumeau", re.I)
calls = 0


def gh_json(path):
    """GET pagine (au plus 5 pages de 100)."""
    global calls
    items = []
    for page in range(1, 6):
        sep = "&" if "?" in path else "?"
        r = subprocess.run([GIT_BASH, GHAS, "jsboige", "api", f"{path}{sep}per_page=100&page={page}"],
                           capture_output=True, encoding="utf-8", errors="replace")
        calls += 1
        out = r.stdout
        i = out.find("\n{")
        if i < 0:
            i = out.find("\n[")
        try:
            batch = json.loads(out[i + 1:] if i >= 0 else out)
        except Exception as e:  # noqa: BLE001
            print("  (reponse illisible:", str(e)[:80], ")", out[:200].replace("\n", " "))
            batch = []
        if not isinstance(batch, list):
            break
        items += batch
        if len(batch) < 100:
            break
    return items


hits = {n: [] for n in NOMS}


def note(n, tag):
    if tag not in hits[n]:
        hits[n].append(tag)


prs = gh_json(f"repos/{REPO}/pulls?state=open")
print("PR ouvertes :", len(prs))
rust_prs = []
for p in prs:
    blob = (p.get("title") or "") + "\n" + (p.get("body") or "")
    touched = False
    for n in NOMS:
        if n in blob:
            note(n, f"PR #{p['number']} texte")
            touched = True
    if re.search(r"rust", blob, re.I) or touched:
        rust_prs.append(p)
print("PR ouvertes parlant de Rust :", len(rust_prs), "-> lecture de leurs fichiers")
for p in rust_prs:
    for f in gh_json(f"repos/{REPO}/pulls/{p['number']}/files"):
        fn = f.get("filename", "")
        for n in NOMS:
            if fn.endswith(n):
                note(n, f"PR #{p['number']} fichiers ({fn.count('/')})")

issues = [i for i in gh_json(f"repos/{REPO}/issues?state=open") if "pull_request" not in i]
print("issues ouvertes (hors PR) :", len(issues))
lots = []
for i in issues:
    blob = (i.get("title") or "") + "\n" + (i.get("body") or "")
    if LOTS.search(blob):
        lots.append(i)
    for n in NOMS:
        if n in blob:
            note(n, f"issue #{i['number']} texte")
print("issues de lot ou apparentees :", len(lots), "-> lecture de leurs commentaires")
for i in lots:
    for c in gh_json(f"repos/{REPO}/issues/{i['number']}/comments"):
        b = c.get("body") or ""
        for n in NOMS:
            if n in b:
                note(n, f"issue #{i['number']} commentaire {c['id']} ({c.get('user',{}).get('login')})")

print()
for c in cands:
    n = Path(c["target"]).name
    print("%-56s %s" % (n[:56], "LIBRE" if not hits[n] else " -> " + " | ".join(hits[n])))
print("\nappels REST :", calls)
Path("D:/vllm/.tmp/cyc0730/lot47v/lot49_hits.json").write_text(
    json.dumps(hits, ensure_ascii=False, indent=1), encoding="utf-8")
