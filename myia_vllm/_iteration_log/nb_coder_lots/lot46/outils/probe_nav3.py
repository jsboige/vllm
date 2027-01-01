"""Troisièmes mesures : cellules 0 des jumeaux Rust compression/echelles, sources, cellule 19 de 06d, README Echelles."""
import json
import subprocess

REPO = "D:/Production/nbcoder/coursia-tapis"
E = "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/"
C = "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/"


def show(path):
    out = subprocess.run(
        ["git", "-C", REPO, "show", "origin/main:" + path],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if out.returncode != 0:
        print("ERREUR", path, out.stderr.strip()[:160])
        return None
    return out.stdout


def cells(path, idx, limit=1200):
    txt = show(path)
    if txt is None:
        return
    nb = json.loads(txt)
    print("#" * 70)
    for i in idx:
        if i < len(nb["cells"]):
            c = nb["cells"][i]
            print(f"===== {path} cellule {i} ({c['cell_type']})")
            print("".join(c["source"])[:limit])


def readme(path, lines):
    txt = show(path)
    if txt is None:
        return
    arr = txt.split("\n")
    print("#" * 70)
    for n in lines:
        if 1 <= n <= len(arr):
            print(f"{n:>4}: {arr[n-1]}")


if __name__ == "__main__":
    cells(C + "Compression-06c-Prior-Universel-Melange-Bayesien-Rust.ipynb", [0])
    cells(C + "Compression-06c-Prior-Universel-Melange-Bayesien-Python.ipynb", [0])
    cells(E + "Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb", [0])
    cells(E + "Echelles-08-Temperature-Echarts-Thermiques-Python.ipynb", [0])
    cells(E + "Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb", [0])
    cells(C + "Compression-06d-Predire-TroisSens-Python.ipynb", [0, 19])
    cells(E + "Echelles-10-Flot-Renormalisation-Python.ipynb", [0])
    readme(E + "README.md", list(range(1, 60)))
