"""patch_spec48_lg03.py — complete la spec LANGLANDS-03 du lot 48 (meme logique que
patch_specs48.py, une seule cible : elle remplace GROTH-13, retiree pour collision).

Usage : patch_spec48_lg03.py [--apply]
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RACINE = Path("D:/vllm/.tmp/cyc0730/lot47v")
SORTIE = RACINE / "specout48"
FICHE = "LANGLANDS-03-chaine-de-modularite-vers-fermat-Python.ipynb"
CIBLE = ("MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/"
         "LANGLANDS-03-chaine-de-modularite-vers-fermat-Rust.ipynb")

DISQUE = ("cellule citee : le jumeau Rust ne lit pas le depot, il cite les declarations de "
          "FltRoute.lean dans la note markdown qui precede la cellule et n'imprime rien")
LIGNES_DISQUE = ("lecture du lac hecke_lean sur le disque (inventaire des declarations de "
                 "Hecke/FltRoute.lean, nombre de lignes, nombre de sorry)")

BULLET = ("- Les cellules d'exercice de la source s'impriment (par exemple « Exercice 1 à compléter ») : "
          "le stub Rust imprime le meme texte, accents et ponctuation compris, et la meme valeur affichee "
          "(None ou un nombre) ; il ne propose ni solution ni indice ajoute.")

APPLY = "--apply" in sys.argv
p = SORTIE / (FICHE + ".md")
txt = p.read_text(encoding="utf-8")

# 1. la ligne « Cible : » que le pilote lit
if "- Cible : `" not in txt:
    ancre = re.search(r"^- Cible Rust : `[^`]+` \(à créer\)$", txt, re.M)
    assert ancre, "ligne « Cible Rust : » introuvable"
    txt = txt[:ancre.end()] + "\n- Cible : `%s`" % CIBLE + txt[ancre.end():]

# 2. la colonne « Equivalent Rust attendu » de la cellule qui lit le lac
out = []
for ln in txt.split("\n"):
    m = re.match(r"^\| (\d+) \| (.*) \| (\w+) \| (.*) \|$", ln)
    if m and int(m.group(1)) == 18:
        ln = "| %s | %s | %s | %s |" % (m.group(1), m.group(2), m.group(3), DISQUE)
    out.append(ln)
txt = "\n".join(out)

# 3. le tableau des tolerances
assert "## Tolerances" not in txt, "le tableau est deja la"
table = [
    "## Tolerances",
    "",
    "Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.",
    "",
    "| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |",
    "|---|---|---|---|",
    "| 18 | %s | cellule non comparable cote Rust : le jumeau Rust ne lit pas le depot | "
    "non comparee : le jumeau Rust cite ces declarations dans la note markdown qui precede la cellule "
    "et n imprime rien |" % LIGNES_DISQUE,
    "",
]
ancre = "\nDépendances mesurées :"
assert ancre in txt, "ligne « Dependances mesurees » introuvable"
txt = txt.replace(ancre, "\n" + "\n".join(table) + "Dépendances mesurées :", 1)

# 4. le bullet sur les stubs d'exercice
ancre2 = "- std seulement ; aucune crate"
assert ancre2 in txt, "bullet std introuvable"
txt = txt.replace(ancre2, BULLET + "\n" + ancre2, 1)

if APPLY:
    p.write_text(txt, encoding="utf-8", newline="\n")
print("patche :", FICHE, "|", len(txt), "car.")
if not APPLY:
    print("DRY : rien ecrit")
