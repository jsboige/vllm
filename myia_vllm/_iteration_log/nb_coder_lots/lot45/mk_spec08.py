"""Lot C# n°43, Echelles-08 : spec generee depuis spec08_template.md — le bloc de sortie de la source est lu a HEAD du
tapis, celui de l'amorce vient de son execution ; les empreintes par git (lecture seule).

Usage : python -I -B mk_spec08.py   -> ecrit spec_echelles08.md
"""
import json
import pathlib
import subprocess

TAPIS = "D:/Production/nbcoder/coursia-tapis"
HERE = pathlib.Path(__file__).resolve().parent
D = "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/"
SRC = D + "Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb"
RUST = D + "Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb"


def git(*a):
    r = subprocess.run(["git", "-C", TAPIS, *a], capture_output=True, text=True, encoding="utf-8")
    r.check_returncode()
    return r.stdout.strip()


def main():
    r = subprocess.run(["git", "-C", TAPIS, "show", "HEAD:" + SRC], capture_output=True)
    r.check_returncode()
    nb = json.loads(r.stdout.decode("utf-8"))
    sorties = ""
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "stream":
                t = o.get("text", "")
                sorties += "".join(t) if isinstance(t, list) else t
    sorties = sorties.replace("\r\n", "\n").rstrip("\n")
    amorce = (HERE / "echelles08_amorce.out").read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
    ls = [l for l in sorties.split("\n") if l.strip()]
    la = [l for l in amorce.split("\n") if l.strip()]
    assert len(ls) == 30 and len(la) == 30, (len(ls), len(la))
    assert ls == la, [ (a, b) for a, b in zip(ls, la) if a != b ][:3]
    commit = git("log", "--diff-filter=A", "--format=%H", "-1", "--", SRC)
    valeurs = {
        "@@SRC@@": sorties, "@@AMORCE@@": amorce,
        "@@BLOB@@": git("rev-parse", "HEAD:" + SRC),
        "@@COMMIT@@": commit,
        "@@TREE@@": git("rev-parse", commit + "^{tree}"),
        "@@HEAD@@": git("rev-parse", "HEAD"),
        "@@RBLOB@@": git("rev-parse", "HEAD:" + RUST),
    }
    texte = (HERE / "spec08_template.md").read_text(encoding="utf-8")
    for cle, val in valeurs.items():
        assert texte.count(cle) == 1, (cle, texte.count(cle))
        texte = texte.replace(cle, val)
    assert "@@" not in texte
    assert len(texte) < 60000, len(texte)
    (HERE / "spec_echelles08.md").write_text(texte, encoding="utf-8", newline="\n")
    print("spec_echelles08.md : %d car. | %d lignes" % (len(texte), texte.count("\n") + 1))
    for cle, val in valeurs.items():
        print("   %s = %s" % (cle, val if len(val) < 60 else "%d car." % len(val)))


if __name__ == "__main__":
    main()
