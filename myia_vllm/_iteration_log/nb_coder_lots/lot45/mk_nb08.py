"""Echelles-08 : jumeau C# complet en brouillon (markdown de la source + adaptations prevues, code de l'amorce,
figures affichees par PlotSvg), puis, avec --compare, lecture du carnet rejoue par le vrai noyau.

usage : python -I -B mk_nb08.py            -> echelles08_draft_CSharp.ipynb
        python -I -B mk_nb08.py --compare  -> lit echelles08_draft_CSharp.exec.ipynb, compare a l'amorce
"""
import json
import pathlib
import sys

WORK = pathlib.Path(".")
TAPIS = pathlib.Path("D:/Production/nbcoder/coursia-tapis")
D = "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/"
BASE = "Echelles-08-Temperature-Echelles-Thermiques"
SRC = TAPIS / (D + BASE + "-Python.ipynb")
MODELE = pathlib.Path("D:/CoursIA") / (D + "Echelles-06-Analyse-Dimensionnelle-CSharp.ipynb")
DRAFT = WORK / "echelles08_draft_CSharp.ipynb"
EXEC = WORK / "echelles08_draft_CSharp.exec.ipynb"

MARKDOWN = [
    ("[↑ Parcours Échelles](README.md) · [jumeau Rust](%s-Rust.ipynb)" % BASE,
     "[↑ Parcours Échelles](README.md) | [jumeau Python](%s-Python.ipynb) | [jumeau Rust](%s-Rust.ipynb)" % (BASE, BASE)),
    ("**Environnement** : Python 3, NumPy et Matplotlib.",
     "**Environnement** : C# (`.net-csharp`) ; bibliothèque standard seule, les deux figures y sont tracées à la main."),
]
PLOTSVG = [
    "using Microsoft.DotNet.Interactive.Formatting;",
    "// Une figure s'affiche par display(new PlotSvg(...)) : le type et son formateur sont déclarés dans la première cellule qui en affiche une.",
    "record PlotSvg(string Content);",
    "Formatter.Register<PlotSvg>((figure, flux) => flux.Write(figure.Content), \"image/svg+xml\");",
    "Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), \"image/svg+xml\");",
    "",
]


def txt(v):
    return "".join(v) if isinstance(v, list) else str(v or "")


def build():
    tpl = (WORK / "echelles08_template.csx").read_text(encoding="utf-8")
    blocks = {}
    for b in tpl.split("// --- cellule ")[1:]:
        num, _, reste = b.partition(" ---")
        blocks[int(num)] = reste.lstrip("\n")
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    modele = json.loads(MODELE.read_text(encoding="utf-8"))
    # Chaque adaptation vise UN seul cellule de markdown, ou elle se trouve une seule fois.
    edits = {}
    for old, new in MARKDOWN:
        where = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown" and old in txt(c["source"])]
        if len(where) != 1 or txt(nb["cells"][where[0]]["source"]).count(old) != 1:
            raise SystemExit("%r trouve dans les cellules %s (attendu : une seule cellule, une fois)" % (old, where))
        edits[where[0]] = (old, new)
    cells = []
    log = []
    for i, c in enumerate(nb["cells"]):
        c2 = dict(c)
        if c["cell_type"] == "markdown":
            s = txt(c["source"])
            if i in edits:
                s = s.replace(*edits[i])
            c2["source"] = s
        elif c["cell_type"] == "code":
            code = blocks[i]
            if i in (10, 18):
                ligne = "// Dans le carnet, la figure s'affiche ici : display(new PlotSvg(%s));" % ("svg_boltzmann" if i == 10 else "svg_ionisation")
                if code.count(ligne) != 1:
                    raise SystemExit("ligne d'affichage de la cellule %d trouvee %d fois" % (i, code.count(ligne)))
                code = code.replace(ligne, "display(new PlotSvg(%s));" % ("svg_boltzmann" if i == 10 else "svg_ionisation"))
            if "Dans le carnet" in code:
                raise SystemExit("ligne d'affichage residuelle en cellule %d" % i)
            if i == 10:
                code = "\n".join(PLOTSVG) + code
            c2["source"] = code
            c2["outputs"] = []
            c2["execution_count"] = None
            log.append((i, len(code.split("\n"))))
        cells.append(c2)
    out = dict(nb)
    out["cells"] = cells
    out["metadata"] = dict(modele["metadata"])
    DRAFT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("brouillon : %s | %d cellules (%d de code : %s) | %d car." % (DRAFT.name, len(cells), len(log), [i for i, _ in log], DRAFT.stat().st_size))
    print("   metadata : kernelspec=%s language_info=%s" % (out["metadata"].get("kernelspec"), out["metadata"].get("language_info")))


def lines(text):
    return [l for l in text.replace("\r\n", "\n").split("\n") if l.strip()]


def compare():
    nb = json.loads(EXEC.read_text(encoding="utf-8"))
    am = lines((WORK / "echelles08_amorce.out").read_text(encoding="utf-8"))
    got, erreurs, figures = [], [], []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        for o in c.get("outputs") or []:
            t = o.get("output_type")
            if t == "stream":
                got += lines(txt(o.get("text")))
            elif t == "error":
                erreurs.append((i, o.get("ename"), (o.get("evalue") or "")[:200]))
            elif t in ("display_data", "execute_result"):
                data = o.get("data") or {}
                figures.append((i, t, {k: len(txt(v)) for k, v in data.items()}))
    print("rejoue : %d lignes de texte | identiques a l'amorce (%d lignes) : %s" % (len(got), len(am), got == am))
    for n, (a, b) in enumerate(zip(got, am), 1):
        if a != b:
            print("   L%d DIFFERE\n      amorce : %s\n      noyau : %s" % (n, b[:160], a[:160]))
    print("   erreurs : %d %s" % (len(erreurs), erreurs[:5]))
    print("   affichages non textuels : %s" % figures)
    print("   sorties execute_result : %d" % sum(1 for c in nb["cells"] if c["cell_type"] == "code" for o in c.get("outputs") or [] if o.get("output_type") == "execute_result"))


if __name__ == "__main__":
    if "--compare" in sys.argv:
        compare()
    else:
        build()
