"""Sixième mesure : README Echelles lignes 76-92 en entier."""
import subprocess

REPO = "D:/Production/nbcoder/coursia-tapis"
out = subprocess.run(
    ["git", "-C", REPO, "show", "origin/main:MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/README.md"],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
)
arr = out.stdout.split("\n")
for n in range(76, min(94, len(arr)) + 1):
    print(f"{n:>4}: {arr[n-1]}")
    print()
