"""Cinquième mesure : lignes du README Echelles nommant Echelles-10."""
import subprocess

REPO = "D:/Production/nbcoder/coursia-tapis"


def show(path):
    out = subprocess.run(
        ["git", "-C", REPO, "show", "origin/main:" + path],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if out.returncode != 0:
        print("ERREUR", path, out.stderr.strip()[:160])
        return None
    return out.stdout


txt = show("MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/README.md")
for i, line in enumerate(txt.split("\n"), 1):
    if "Echelles-10" in line or "Flot de renormalisation" in line:
        print(f"{i:>4}: {line[:600]}")
        print("---")
