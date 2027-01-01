"""patch_specs48.py — complete les cinq specs du lot 48.

Trois corrections par spec, mesurees :
1. la ligne « Cible : `…-Rust.ipynb` » que le pilote lit pour choisir la spec d'un carnet
   (le gabarit du depot ecrit « Cible Rust : », que la regex ne reconnait pas) ;
2. le tableau « ## Tolerances » : les cellules dont la sortie vient du lac Lean sur le
   disque (ou de scikit-learn) ne sont pas comparables cote Rust ;
3. la colonne « Equivalent Rust attendu » des memes cellules, coherente avec le tableau.

Usage : patch_specs48.py [--apply]
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RACINE = Path("D:/vllm/.tmp/cyc0730/lot47v")
SORTIE = RACINE / "specout48"
specs = json.loads((RACINE / "specs48.json").read_text(encoding="utf-8"))

DISQUE = "cellule citee : le jumeau Rust ne lit pas le depot, il cite la declaration dans la note markdown qui precede la cellule et n'imprime rien"
LIGNES_DISQUE = "lecture du lac Lean sur le disque (presence du lac, empreinte de l'archive, tetes de declarations citees)"
LIGNES_SK = "comparaison avec scikit-learn (CountVectorizer) et table des accords entre les deux predicteurs"

PLAN = {
    "NLP-10-Classement-Texte-NaiveBayes-FromScratch-Python.ipynb": {
        "lignes": {12: LIGNES_SK},
        "tolerance": "cellule non comparable cote Rust : la bibliotheque n existe pas en bibliotheque standard seule",
        "compare": "non comparee : le jumeau Rust n a pas scikit-learn ; la cellule n est pas jugee",
        "attendu": "cellule non comparee : le jumeau Rust n a pas scikit-learn, il n imprime que le score from-scratch",
    },
    "GROTH-09-Sites-Topologies-Python.ipynb": {
        "lignes": {2: LIGNES_DISQUE, 4: LIGNES_DISQUE},
        "tolerance": "cellules non comparables cote Rust : le jumeau Rust ne lit pas le depot",
        "compare": "non comparee : le jumeau Rust cite ces declarations dans la note markdown qui precede la cellule et n imprime rien",
        "attendu": DISQUE,
    },
    "GROTH-10-SheavesOnSpaces-Python.ipynb": {
        "lignes": {2: LIGNES_DISQUE, 4: LIGNES_DISQUE, 24: LIGNES_DISQUE},
        "tolerance": "cellules non comparables cote Rust : le jumeau Rust ne lit pas le depot",
        "compare": "non comparee : le jumeau Rust cite ces declarations dans la note markdown qui precede la cellule et n imprime rien",
        "attendu": DISQUE,
    },
    "GROTH-12-CohomologieDesFaisceaux-Python.ipynb": {
        "lignes": {2: LIGNES_DISQUE, 16: LIGNES_DISQUE},
        "tolerance": "cellules non comparables cote Rust : le jumeau Rust ne lit pas le depot",
        "compare": "non comparee : le jumeau Rust cite ces declarations dans la note markdown qui precede la cellule et n imprime rien",
        "attendu": DISQUE,
    },
    "GROTH-13-Injectifs-Python.ipynb": {
        "lignes": {10: LIGNES_DISQUE},
        "tolerance": "cellule non comparable cote Rust : le jumeau Rust ne lit pas le depot",
        "compare": "non comparee : le jumeau Rust cite ces declarations dans la note markdown qui precede la cellule et n imprime rien",
        "attendu": DISQUE,
    },
}

BULLET = ("- Les cellules d'exercice de la source s'impriment (par exemple « Exercice 1 à compléter ») : "
          "le stub Rust imprime le meme texte, accents et ponctuation compris, et la meme valeur affichee "
          "(None ou un nombre) ; il ne propose ni solution ni indice ajoute.")

APPLY = "--apply" in sys.argv
for e in specs:
    f = e["file"]
    p = SORTIE / (f + ".md")
    txt = p.read_text(encoding="utf-8")
    plan = PLAN[f]
    cible = e["target"]

    # 1. la ligne « Cible : » que le pilote lit
    if "- Cible : `" not in txt:
        ancre = re.search(r"^- Cible Rust : `[^`]+` \(à créer\)$", txt, re.M)
        assert ancre, f"{f} : ligne « Cible Rust : » introuvable"
        txt = txt[:ancre.end()] + "\n- Cible : `%s`" % cible + txt[ancre.end():]

    # 2. la colonne « Equivalent Rust attendu » des cellules declarees
    lignes = txt.split("\n")
    out = []
    for ln in lignes:
        m = re.match(r"^\| (\d+) \| (.*) \| (\w+) \| (.*) \|$", ln)
        if m and int(m.group(1)) in plan["lignes"]:
            ln = "| %s | %s | %s | %s |" % (m.group(1), m.group(2), m.group(3), plan["attendu"])
        out.append(ln)
    txt = "\n".join(out)

    # 3. le tableau des tolerances
    assert "## Tolerances" not in txt, f"{f} : le tableau est deja la"
    idxs = ", ".join(str(i) for i in sorted(plan["lignes"]))
    table = [
        "## Tolerances",
        "",
        "Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.",
        "",
        "| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |",
        "|---|---|---|---|",
        "| %s | %s | %s | %s |" % (idxs, plan["lignes"][sorted(plan["lignes"])[0]],
                                   plan["tolerance"], plan["compare"]),
        "",
    ]
    ancre = "\nDépendances mesurées :"
    assert ancre in txt, f"{f} : ligne « Dependances mesurees » introuvable"
    txt = txt.replace(ancre, "\n" + "\n".join(table) + "Dépendances mesurées :", 1)

    # 4. le bullet sur les stubs d'exercice
    ancre2 = "- std seulement ; aucune crate"
    assert ancre2 in txt, f"{f} : bullet std introuvable"
    txt = txt.replace(ancre2, BULLET + "\n" + ancre2, 1)

    if APPLY:
        p.write_text(txt, encoding="utf-8", newline="\n")
    print("patche :", f, "|", len(txt), "car. | cellules declarees :", idxs)
if not APPLY:
    print("DRY : rien ecrit")
