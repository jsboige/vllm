"""Mesure la forme des cellules 0 et des lignes README (lecture seule, git show origin/main)."""
import json
import subprocess
import sys

REPO = "D:/Production/nbcoder/coursia-tapis"


def show(path):
    out = subprocess.run(
        ["git", "-C", REPO, "show", "origin/main:" + path],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if out.returncode != 0:
        print("ERREUR", path, out.stderr.strip()[:200])
        return None
    return out.stdout


def cell0(path):
    txt = show(path)
    if txt is None:
        return
    nb = json.loads(txt)
    src = "".join(nb["cells"][0]["source"])
    print("=" * 70)
    print("CELLULE 0 :", path)
    print(src)


def readme(path, lines):
    txt = show(path)
    if txt is None:
        return
    arr = txt.split("\n")
    print("=" * 70)
    print("README", path, "— lignes", lines)
    for n in lines:
        if 1 <= n <= len(arr):
            print(f"{n:>4}: {arr[n-1]}")


if __name__ == "__main__":
    cell0("MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Python.ipynb")
    cell0("MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08-Temporal-Rust.ipynb")
    cell0("MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08-Temporal-Python.ipynb")
    cell0("MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb")
    cell0("MyIA.AI.Notebooks/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb")
    readme("MyIA.AI.Notebooks/Search/Part2-CSP/README.md", [38, 39, 40, 127])
    readme("MyIA.AI.Notebooks/Probas/PyMC/README.md", [30, 31, 32, 33, 61, 62, 63])
    readme("MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/README.md", [136, 137, 138, 139])
