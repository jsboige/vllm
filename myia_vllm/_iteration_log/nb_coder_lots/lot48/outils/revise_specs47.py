"""revise_specs47.py — revise les quatre specs du lot 47 (constats du critique, second passage).

Deux corrections mesurees :
1. le tableau `## Tolerances` : les lignes de la premiere version n'etaient pas
   reconnues par le harnais (« absentes cote Rust » avec un accent ne passe pas le
   motif `absent(?:e|s|es)?\\s+cote\\s+rust`) ; la porte les lisait donc comme strictes
   (`spec_tolerances: 0`) et le critique comparait les cellules a l'egalite stricte.
   Les lignes sont reecrites avec le vocabulaire reconnu (« non comparable ») ;
2. une section « Rectifications exigées » de second passage, ancree aux cellules
   que le critique a refusees.

Usage : revise_specs47.py [--dry]
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RACINE = Path("D:/vllm/.tmp/cyc0730/lot47v")
SRC = RACINE / "comments36458.json"
SORTIE = RACINE / "specs47b"

NC = "cellule non comparable cote Rust"
NC_COMP = "non comparee : le jumeau Rust cite ces donnees dans la note markdown qui precede la cellule et n imprime rien"

RECTIF = {
    "Echelles-01-Echelle-Longueurs-Planck-Univers-Observable": """
## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellules 3, 5, 8, 18 et 37 — la notation scientifique.** La source imprime ses valeurs avec la mise en forme Python `{:.6e}` : la lettre `e`, le signe de l'exposant, l'exposant sur deux chiffres (`2.997925e+08`, `1.054572e-34`, `6.740000e+01`). Au second passage, le jumeau Rust imprimait `2.997925+08` : la lettre `e` manquait, et la porte `rust-conformance` compare le texte caractère par caractère. Écris UN helper de mise en forme qui reproduit celle de Python (mantisse, `e`, `+` ou `-`, exposant sur deux chiffres) et appelle-le partout où la source formate une valeur ; compare ensuite ta sortie à la sortie stockée, ligne par ligne. Une valeur reformattée ne passe pas.
2. **Cellule 1 — la version de l'interpréteur.** Elle est déclarée non comparable dans le tableau `## Tolerances` : le jumeau Rust n'annonce pas une version de Python.
""",
    "SERRE-01-corps-finis-borne-hasse": """
## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 46 — le relevé du clone de Mathlib.** Cette cellule mesure le clone de Mathlib sur le disque (`clone de Mathlib : mesure`, `tableau mesure = tableau releve`). Le jumeau Rust ne lit pas le dépôt : il ne mesure rien. La cellule 46 est déclarée non comparable dans le tableau `## Tolerances` ; le jumeau cite le relevé (commit `0df444a360e`, 9 fichiers « Hasse », 4 dérivées, 5 diagrammes) dans la note markdown qui précède la cellule et n'imprime rien dans la cellule. Ne réécris pas le texte de la source dans un autre vocabulaire : cite-le.
""",
    "RAG-04-Tokenisation-From-Scratch": """
## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 40 — la section « (2) Mesure ».** Cette section compte les chunks d'un document de 1000 mots tokenisé par le vrai tokenizer Qwen : le jumeau Rust, en bibliothèque standard seule, n'a pas ce tokenizer. La cellule 40 est déclarée non comparable dans le tableau `## Tolerances` ; le jumeau y calcule et imprime la section « (1) Estimation au papier » (son propre BPE jouet) et cite les valeurs mesurées dans la note markdown qui précède la cellule.
""",
    "RAG-04b-Tokenisateurs-Compares": """
## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellules 20, 22 et 25 — la bibliothèque `tokenizers` et les tokenizers de modèles réels.** Ces cellules entraînent la bibliothèque `tokenizers` et lisent les vocabulaires de DistilBERT et de Qwen : le jumeau Rust, en bibliothèque standard seule, ne peut ni les entraîner ni les lire. Ces trois cellules sont déclarées non comparables dans le tableau `## Tolerances` ; le jumeau y calcule et imprime les variantes « jouet » (BPE, WordPiece, Unigram) et cite les vocabulaires réels dans la note markdown qui précède la cellule.
""",
}

TOL = {
    "Echelles-01-Echelle-Longueurs-Planck-Univers-Observable": [
        ("1", "version de l'inter interpreteur annoncee par la source",
         NC + " : le jumeau Rust n annonce pas une version de Python", NC_COMP),
    ],
    "SERRE-01-corps-finis-borne-hasse": [
        ("46", "releve du clone de Mathlib mesure sur le disque (nombre de fichiers « Hasse », derivees, diagrammes, commit)",
         NC + " : le jumeau Rust ne lit pas le depot", NC_COMP),
    ],
    "RAG-04-Tokenisation-From-Scratch": [
        ("40", "section « (2) Mesure » : chunks d'un document tokenise par le vrai tokenizer Qwen",
         NC + " : le jumeau Rust n a pas le tokenizer Qwen", NC_COMP),
    ],
    "RAG-04b-Tokenisateurs-Compares": [
        ("20", "tableau des pieces de la bibliotheque `tokenizers` (vocabulaires WordPiece et Unigram entraines sur le corpus)",
         NC + " : le jumeau Rust n a pas la bibliotheque `tokenizers`", NC_COMP),
        ("22", "tokenizers reels de DistilBERT et de Qwen (vocabulaires et pieces)",
         NC + " : le jumeau Rust n a pas les tokenizers reels", NC_COMP),
        ("25", "colonne « Qwen reel » du tableau des taux de tokens par mot",
         NC + " : le jumeau Rust n a pas le tokenizer Qwen", NC_COMP),
    ],
}


def build(body: str, key: str) -> str:
    # 1. le tableau des tolerances, reecrit avec le vocabulaire reconnu
    i = body.find("## Tolerances")
    j = body.find("Dépendances mesurées :")
    assert i >= 0 and j > i, f"{key} : tableau des tolerances introuvable"
    rows = TOL[key]
    table = ["## Tolerances", "",
             "Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.",
             "",
             "| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |",
             "|---|---|---|---|"]
    for cells, q, tol, cmp_ in rows:
        table.append("| %s | %s | %s | %s |" % (cells, q, tol, cmp_))
    table.append("")
    body = body[:i] + "\n".join(table) + "\n" + body[j:]

    # 2. la section de rectifications du second passage, avant le tableau
    rect = RECTIF[key]
    k = body.find("## Tolerances")
    body = body[:k] + rect.strip() + "\n\n" + body[k:]
    return body


def main():
    raw = SRC.read_text(encoding="utf-8")
    comments = json.loads(raw[raw.find('[{"url"'):])
    SORTIE.mkdir(exist_ok=True)
    for key in RECTIF:
        c = next(x for x in comments if key in (x.get("body") or ""))
        body = build(c["body"], key)
        p = SORTIE / (key + ".md")
        p.write_text(body, encoding="utf-8", newline="\n")
        print("revisé :", key, "|", len(body), "car. |", p.name)


main()
