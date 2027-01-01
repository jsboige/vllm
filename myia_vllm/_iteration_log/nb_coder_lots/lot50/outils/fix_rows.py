"""fix_rows.py [--apply] -- rewrites, in the lot specs of this lane, the `## Tolerances` rows that
declared a SILENT (or contract-judged) Rust cell in the column-mask vocabulary (« cellule non
comparable cote Rust … | non comparee : … n imprime rien »), in the vocabulary the pinned harness
reads as a declared Rust side (« cellule a contrat d'invariants cote Rust … | invariants, pas le
committe : … »).

Measured 01/01 (replay_conf.py, harness nb_coder_integrate.py l.3823-3880 and l.5035-5036,
5116): a `non comparee` row is a COLUMN mask (same number of lines on both sides, a header, a
numeric column) -- an empty Rust cell stays strictly compared and the gate says « la cellule Rust
n'imprime rien »; an `invariants` row declares the Rust side absent by contract, whatever it
prints. Each replacement line is written EXPLICITLY; a line that is not found exactly once, or
that is not of the old form, stops the script (nothing is guessed). Without --apply : dry run.
"""
import re
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LOTS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots")
KEEP = Path("D:/vllm/.tmp/cyc0730/specs_before_rowfix_" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
apply = "--apply" in sys.argv

DEPOT = ("cellule à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt",
         "invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; "
         "{quoi} cité dans la note markdown qui précède la cellule")
VIDE = ("invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; "
        "{quoi} cité dans la note markdown qui précède la cellule")

NEW = {
    ("lot50", "Geometry-03", "3"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas de bibliothèque symbolique",
        "invariants, pas le commité : le jumeau Rust imprime sa propre ligne d'environnement "
        "(arithmétique exacte, bibliothèque standard seule) ; aucun numéro de version n'est recopié"),
    ("lot50", "Geometry-03", "9"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas de moteur de référence",
        "invariants, pas le commité : le jumeau Rust vérifie l'identité de définition du pseudo-reste "
        "sur les cinq mêmes cas et imprime sa propre ligne de verdict"),
    ("lot50", "Geometry-03", "20"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust ne calcule pas de base de Gröbner",
        VIDE.format(quoi="les deux verdicts sont")),
    ("lot50", "Geometry-03", "27"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust ne calcule pas de base de Gröbner",
        VIDE.format(quoi="le verdict est")),
    ("lot49", "Droit-03", "3"): (DEPOT[0], DEPOT[1].format(quoi="l'organe (`_atms_core.py`) est")),
    ("lot49", "Geometry-04", "15"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust ne fait pas d'algèbre symbolique",
        VIDE.format(quoi="la base de Gröbner est")),
    ("lot49", "Geometry-04", "17"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust ne fait pas de réduction polynomiale",
        VIDE.format(quoi="les deux énoncés prouvés sont")),
    ("lot49", "Geometry-04", "20"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust ne fait pas de réduction polynomiale",
        VIDE.format(quoi="le résidu et le verdict sont")),
    ("lot48", "GROTH-09", "2, 4"): (
        "cellules à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt",
        "invariants, pas le commité : les cellules Rust gardent une sortie vide (zéro caractère) ; "
        "ces déclarations sont citées dans la note markdown qui précède la cellule"),
    ("lot48", "GROTH-10", "2, 4, 24"): (
        "cellules à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt",
        "invariants, pas le commité : les cellules Rust gardent une sortie vide (zéro caractère) ; "
        "ces déclarations sont citées dans la note markdown qui précède la cellule"),
    ("lot48", "LANGLANDS-03", "18"): (
        DEPOT[0],
        "invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; "
        "les déclarations de Hecke/FltRoute.lean sont citées dans la note markdown qui précède la cellule"),
    ("lot47", "SERRE-01", "46"): (
        DEPOT[0],
        "invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; "
        "ces données (nombres de fichiers, commit) sont citées dans la note markdown qui précède la cellule"),
    ("lot47", "RAG-04", "40"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas le tokenizer Qwen",
        "invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; "
        "les données de la section « (2) Mesure » sont citées dans la note markdown qui précède la cellule"),
    # RAG-04b 20/22/25 : the contract is NOT silence (critic, 01/01 17:47Z, findings 2-4) -- the
    # Rust cell prints what its own toy tokenizers compute ; the real-library data is quoted in
    # the markdown note that precedes the cell, never printed.
    ("lot47", "RAG-04b", "20"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas la bibliothèque `tokenizers`",
        "invariants, pas le commité : le jumeau Rust imprime ce que donnent les trois variantes jouet "
        "(BPE, WordPiece, Unigram) calculées par le carnet ; aucune colonne ni aucun compteur de la "
        "bibliothèque réelle n'est imprimé"),
    ("lot47", "RAG-04b", "22"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas les tokenizers réels",
        "invariants, pas le commité : le jumeau Rust imprime ce que donnent les trois variantes jouet "
        "sur les quatre mots de la source (corbeau, dépourvue, chanté, strawberry) ; les valeurs de "
        "DistilBERT et de Qwen sont citées dans la note markdown qui précède la cellule, jamais imprimées"),
    ("lot47", "RAG-04b", "25"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas le tokenizer Qwen",
        "invariants, pas le commité : le jumeau Rust imprime le tableau des trois langues recalculé pour "
        "les trois variantes jouet (BPE, WordPiece, Unigram) ; la colonne « Qwen réel » est absente de "
        "la sortie Rust et ses trois comptes (13, 14, 14) sont cités dans la note markdown qui précède la cellule"),
    ("lot47", "Echelles-01", "1"): (
        "cellule à contrat d'invariants côté Rust : le jumeau Rust n'annonce pas une version de Python",
        "invariants, pas le commité : le jumeau Rust imprime sa propre ligne d'environnement "
        "(toolchain Rust) ; aucun numéro de version n'est recopié"),
}

# Specs whose silent/different cells get a contract OTHER than an empty output (stated on purpose
# above) : the safety check on « n imprime rien » does not hold them.
CONTRACT_CHANGED = {("lot47", "RAG-04b"), ("lot47", "Echelles-01"), ("lot50", "Geometry-03")}
NEW[("lot48", "GROTH-12", "2, 16")] = (
    "cellules à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt",
    "invariants, pas le commité : les cellules Rust gardent une sortie vide (zéro caractère) ; "
    "ces déclarations sont citées dans la note markdown qui précède la cellule")

OLD_TOL_RE = re.compile(r"cellules? non comparables? cote Rust\s*:", re.I)
OLD_CMP_RE = re.compile(r"non comparee?\s*:", re.I)
FORBID = re.compile(r"sorties?\s+python|python\s+cellule|jumeau\s+python", re.I)


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def build_row(cells: str, quantity: str, tol: str, cmp_: str) -> str:
    parts = [cells, quantity, tol, cmp_]
    return "| " + " | ".join(parts) + " |"


by_file: dict[tuple[str, str], list[tuple[str, tuple[str, str]]]] = {}
for (lot, name, cells), pair in NEW.items():
    by_file.setdefault((lot, name), []).append((cells, pair))

KEEP.mkdir(parents=True, exist_ok=True)
bad = 0
for (lot, name), items in sorted(by_file.items()):
    path = LOTS / lot / "specs" / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    # the Tolerances section : from its heading to the next heading
    start = next(i for i, ln in enumerate(lines) if ln.strip().startswith("## Toler"))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    kinds = []
    for cells, (tol, cmp_) in items:
        assert not FORBID.search(tol + " " + cmp_), (name, cells, "mot interdit dans une ligne invariants")
        hits = [i for i in range(start, end)
                if lines[i].strip().startswith("|") and split_row(lines[i])[0] == cells]
        if len(hits) != 1:
            print(f"STOP {lot}/{name} cellule(s) {cells} : {len(hits)} ligne(s) trouvée(s)")
            bad += 1
            continue
        i = hits[0]
        c = split_row(lines[i])
        if len(c) != 4 or not OLD_TOL_RE.search(c[2]) or not OLD_CMP_RE.search(c[3]):
            print(f"STOP {lot}/{name} cellule(s) {cells} : la ligne n'est pas de l'ancienne forme : {c}")
            bad += 1
            continue
        if "n imprime rien" in c[3] and "sortie vide" not in cmp_ and (lot, name) not in CONTRACT_CHANGED:
            print(f"STOP {lot}/{name} cellule(s) {cells} : silence declare sans « sortie vide » dans la nouvelle ligne")
            bad += 1
            continue
        kinds.append((cells, c[2]))
        lines[i] = build_row(cells, c[1], tol, cmp_)
    if bad:
        continue
    new_text = "\n".join(lines)
    print(f"OK {lot}/{name} : {len(items)} ligne(s) -> {KEEP.name if apply else '(essai a sec)'}")
    for cells, old in kinds:
        print(f"     cellule(s) {cells} : ancienne tolerance = {old[:70]}…")
    if apply:
        keep = KEEP / lot / f"{name}.md"
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, keep)
        path.write_text(new_text, encoding="utf-8", newline="\n")
print("apply" if apply else "dry", "| keep =", KEEP, "| ecarts =", bad)
sys.exit(1 if bad else 0)
