"""patch_specs48_nota.py — ajoute aux cinq specs du lot 48 la regle de mise en forme
des valeurs en notation scientifique (cause dominante des refus du lot 47, mesuree le
01/01 : le jumeau Rust imprimait « 2.997925+08 » au lieu de « 2.997925e+08 »).

Usage : patch_specs48_nota.py [--apply]
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RACINE = Path("D:/vllm/.tmp/cyc0730/lot47v")
SORTIE = RACINE / "specout48"
specs = json.loads((RACINE / "specs48.json").read_text(encoding="utf-8"))

BULLET = ("- Notation scientifique : si la source formate une valeur en `{:.6e}` (ou `%.6e`), "
          "le jumeau Rust doit imprimer exactement la mise en forme Python : la mantisse, la lettre `e`, "
          "le signe de l'exposant (`+` ou `-`), l'exposant sur deux chiffres (`2.997925e+08`, `1.054572e-34`). "
          "Le `{:e}` de Rust donne `2.997925e8` : il manque la lettre `e` dans le sens Python, le signe et "
          "le zéro de_padding de l'exposant — écris UN helper de mise en forme et appelle-le partout ; "
          "compare ta sortie à la sortie stockée de la source, ligne par ligne.")

APPLY = "--apply" in sys.argv
for e in specs:
    p = SORTIE / (e["file"] + ".md")
    txt = p.read_text(encoding="utf-8")
    if BULLET in txt:
        print("déjà là :", e["file"])
        continue
    ancre = "- std seulement ; aucune crate"
    assert ancre in txt, f"{e['file']} : bullet std introuvable"
    txt = txt.replace(ancre, BULLET + "\n" + ancre, 1)
    if APPLY:
        p.write_text(txt, encoding="utf-8", newline="\n")
    print("patche :", e["file"], "|", len(txt), "car.")
if not APPLY:
    print("DRY : rien ecrit")
