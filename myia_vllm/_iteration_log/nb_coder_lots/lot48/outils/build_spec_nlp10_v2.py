"""build_spec_nlp10_v2.py — amends the published NLP-10 spec with the critic's two findings.

The published spec (comment 8285130885, 01/01 16:07:39Z) is read from the issue and
the section « Rectifications exigées » is inserted before « ## Tolerances ». The driver
takes the LATEST spec for a target: the amendment is what the next attempt reads.
"""
import io
import re
import sys
from pathlib import Path

SRC = Path(r"D:/vllm/.tmp/cyc0730/spec_36499_8285130885.md")
OUT = Path(r"D:/vllm/.tmp/cyc0730/spec_nlp10_v2.md")

SECTION = """## Rectifications exigées (01/01 — constats du critique sur le premier passage)

Les indices sont ceux du carnet source, à partir de 0. Chaque point est un refus mesuré du premier passage : le livrable qui l'ignore est refusé de nouveau.

1. **Cellules 0, 11, 13, 21 et 24 — la validation croisée n'est PAS une validation `sklearn`.** Le jumeau Rust n'a pas scikit-learn : la cellule qui porte la source 12 est une RÉIMPLEMENTATION Rust manuscrite de `CountVectorizer` + `MultinomialNB`, qui réutilise le même tokenizer et le même vocabulaire que la machine from scratch. Elle n'est donc ni scikit-learn, ni une implémentation indépendante extérieure : présenter son résultat comme celui de la bibliothèque serait faux. La note markdown qui PRÉCÈDE chaque cellule concernée (0, 11, 13, 21, 24 — et 23, 25 si elles nomment la bibliothèque) doit dire, en une phrase explicite : que cette cellule est une réimplémentation Rust fidèle au comportement de scikit-learn, que l'accord avec la source Python est une DONNÉE CITÉE (les chiffres viennent de la source), et que ce n'est pas une validation indépendante par la bibliothèque. Sont INTERDITS : « Deux implémentations écrites indépendamment », « le même verdict sur chacun des huit documents », « coïncide avec `sklearn` », « `sklearn` rend le même compte » — et toute tournure qui présente le résultat Rust comme la sortie de la bibliothèque.
2. **Cellule 15 — l'indice de l'exercice 2, en syntaxe Rust.** L'indice de la source est une compréhension de liste Python (`[ (w, log_word_probs[categorie][w]) for w in ... ]`) ; les conventions du carnet Rust imposent que les indices d'exercice soient exprimés en Rust. Écris l'équivalent Rust (`for (mot, p) in log_word_probs[categorie].iter()`, puis tri par la seconde composante, décroissant) EN CONSERVANT l'indice de la source : il ne s'agit pas de le supprimer, mais de l'exprimer dans la langue du carnet.

"""

text = SRC.read_text(encoding="utf-8")
if "## Rectifications exigées" in text:
    raise SystemExit("the published spec already carries a Rectifications section")
if "## Tolerances" not in text:
    raise SystemExit("no Tolerances section found")
text = text.replace("## Tolerances", SECTION + "## Tolerances", 1)
OUT.write_text(text, encoding="utf-8", newline="\n")
print("ecrit :", OUT, len(text), "caracteres")
print("--- controle de la premiere ligne et de la ligne Cible ---")
for i, l in enumerate(text.splitlines()[:14]):
    print("%2d | %s" % (i + 1, l[:110]))
m = re.search(r"^[ \t>*-]*\**Cible\**[ \t]*:[ \t]*`([^`\n]+?\.ipynb)`", text, re.M)
print("ligne Cible reconnue par le pilote :", bool(m), m.group(1) if m else "")
