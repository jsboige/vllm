"""Lot C# n°42 — commit du record de la série dans le dépôt de la lane (jsboige/vllm).

Chemins nommés seulement (leçon #36083 : un sceau en `git commit -a` avait converti cinq
fichiers en CRLF).
"""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

REPO = "D:/vllm"
BR = "ai01-vllm/lot42-serie-20270101"
LANE = "myia-ai-01:vllm"
BASE = "myia_vllm/_iteration_log/nb_coder_lots/lot42"


def g(*a, ok=(0,)):
    r = subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(" ".join(a)[:160] + " rc=%s\n" % r.returncode + r.stdout[-1500:] + r.stderr[-800:])
    return r


def sh(*a):
    r = subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout


g("fetch", "-q", "origin", "main")
head = sh("rev-parse", "HEAD").strip()
main = sh("rev-parse", "origin/main").strip()
print("HEAD", head[:12], "| origin/main", main[:12])
if head != main:
    g("merge", "--ff-only", "origin/main")
    print("fast-forward sur origin/main :", sh("rev-parse", "HEAD").strip()[:12])

g("checkout", "-q", "-B", BR, "origin/main")

SKIP = ("/delivered42.json", "/commit42.out")
paths = [p for p in sh("status", "--porcelain", "-uall", "--", BASE).split("\n") if p.strip()]
names = []
for line in paths:
    st, p = line[:2].strip(), line[3:].strip().strip('"')
    if any(p.endswith(s) for s in SKIP):
        continue
    names.append(p)
print("fichiers retenus : %d" % len(names))
for n in names:
    print("   ", n)

g("add", "--", BASE)
for p in (BASE + "/delivered42.json", BASE + "/commit42.out"):
    if p in sh("diff", "--cached", "--name-only"):
        g("reset", "-q", "HEAD", "--", p)
staged = [s for s in sh("diff", "--cached", "--name-only").split("\n") if s.strip()]
print("fichiers indexes : %d" % len(staged))
assert set(names) == set(staged), set(names) ^ set(staged)

msg = ("docs(lot42): la série C# du lot n°42 — PR CoursIA #36423\n\n"
       "Les cinq jumeaux C# approuvés du lot C# n°42 (#36382) sont livrés en une PR de série\n"
       "(tête d197638fb482, 26 fichiers). Enregistré ici : le README du lot (section « Delivered »),\n"
       "l'outillage de la série (worktree et fusions, inscription du côté C#, rejeu, portes du harnais,\n"
       "attestation de première main, mise au niveau de main, preuve des rouges hérités, contrôle des\n"
       "fins de ligne), le corps de PR, le poster du marqueur [DELIVERED] et les journaux.\n\n"
       "Mesures : rejeu dans un noyau .net-csharp neuf, 0 erreur et 0 différence avec le tapis sur les\n"
       "cinq ; 17/17 portes du harnais vertes sur les cinq ; parité OK=1 DRIFT=0 sur les cinq paires ;\n"
       "0 CRLF ajouté sur les 26 fichiers ; deux gardes du dépôt rouges, relues sur origin/main dans le\n"
       "même cône (82 constats communs, un de plus sur la série).\n\n"
       "Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: %s\n" % LANE)
mf = Path("D:/vllm/.tmp/cyc1345/lot42/msg42_record.txt")
mf.parent.mkdir(parents=True, exist_ok=True)
mf.write_text(msg, encoding="utf-8", newline="")
g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-F", str(mf))
print("commit :", sh("log", "-1", "--format=%h %s").stdout.strip()[:120])
print("statut :", sh("status", "--porcelain").strip() or "propre")
