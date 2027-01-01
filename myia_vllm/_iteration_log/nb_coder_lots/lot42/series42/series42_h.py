"""Lot C# n°42 — phase H : contrôle des fins de ligne des 26 fichiers de la série, avant poussée.

Leçon de #36083 : un sceau en `git commit -a` avait converti cinq fichiers en CRLF.
Mesure, blob d'origin/main contre blob de HEAD, pour chaque fichier changé.
"""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

WT = "D:/vllm/.tmp/cs_s42"


def g(*a):
    r = subprocess.run(["git", "-C", WT, *a], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(" ".join(a)[:160] + " rc=%s %s" % (r.returncode, r.stderr.decode("utf-8", "replace")[:200]))
    return r.stdout


files = [x for x in g("diff", "--name-only", "origin/main", "HEAD").decode("utf-8").split("\n") if x]
print("fichiers : %d" % len(files))
bad = 0
for f in files:
    new = g("show", "HEAD:" + f)
    crlf_new = new.count(b"\r\n")
    lf_new = new.count(b"\n") - crlf_new
    old = subprocess.run(["git", "-C", WT, "show", "origin/main:" + f], capture_output=True)
    if old.returncode == 0:
        crlf_old = old.stdout.count(b"\r\n")
        lf_old = old.stdout.count(b"\n") - crlf_old
        etat = "modifie"
    else:
        crlf_old, lf_old = 0, 0
        etat = "neuf"
    flag = ""
    if crlf_new != crlf_old:
        flag = "  <<< CRLF %d -> %d" % (crlf_old, crlf_new)
        bad += 1
    print("  %-8s CRLF %4d -> %4d | LF %6d -> %6d | %s%s"
          % (etat, crlf_old, crlf_new, lf_old, lf_new, f.split("/")[-1][:78], flag))
print("fichiers dont le nombre de CRLF a change : %d" % bad)
raise SystemExit(1 if bad else 0)
