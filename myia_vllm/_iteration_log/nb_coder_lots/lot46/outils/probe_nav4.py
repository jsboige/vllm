"""Quatrièmes mesures : formes README Compression (lignes avec jumeau Rust) et PyMC (usage de « jumeau »)."""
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


def grep(path, needle, ctx=0):
    txt = show(path)
    if txt is None:
        return
    print("#" * 70)
    print(path, "—", needle)
    for i, line in enumerate(txt.split("\n"), 1):
        if needle in line:
            print(f"{i:>4}: {line[:400]}")


if __name__ == "__main__":
    grep("MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/README.md", "jumeau Rust")
    grep("MyIA.AI.Notebooks/Probas/PyMC/README.md", "jumeau")
    grep("MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/README.md", "jumeau Rust")
