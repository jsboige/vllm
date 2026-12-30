"""patch40.py : finalise the draft of lot 40 (adds the « Tolerances » and « Interdits » sections pubx demands),
plus the per-page clauses read on the page itself (readings of 30/12, 06:40-06:50Z).

State as published : ONE page, SERRE-23. A second draft (Lean-19) was written with the same constants, then refused by
pubx.py at its leaf (`target named elsewhere`) ; it is kept under draft_dropped/ as the trace of that refusal.

The tolerance vocabulary is the one the gate reads (`nb_coder_integrate.parse_spec_tolerance_rows`):
- the first column of a row holds the CELL NUMBERS (a row whose first column holds no digit is invisible) ;
- a mask row is only consulted when the strict comparison already failed ;
- `la ligne N … declare` lets the LISTED lines differ by ONE numeric token each, every other line byte-identical.
"""
import pathlib, re, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot40_3012")
BASE_CLOSE = ("Tout le reste de la sortie texte se compare a l'octet pres, lignes vides structurantes comprises. Une ligne "
              "declaree n'autorise jamais une valeur numerique differente sur les autres lignes ; une tolerance ne dispense "
              "pas de recalculer les mesures.")
ALEA_NP = ("**Aléa.** La source tire au hasard (mesuré : `numpy.random.default_rng(graine)`, la lignée PCG64 de NumPy) ; le "
           "carnet rejoue ces tirages **tirage pour tirage** par la crate locale `myia_nb` (`nprandom::default_rng(graine)`), "
           "dans l'ordre exact de remplissage de la source : aucune sortie tirée n'est écrite en dur, et changer une graine "
           "ne fait pas paniquer une cellule.")
NOFIG = ("**Figures.** La source n'en trace aucune (mesuré : aucune sortie `image/*`, aucun `plt.` dans le code) ; le carnet "
         "n'en ajoute aucune (aucun bloc `image/svg+xml`, aucune image bitmap).")
# one `../` per directory between the notebook and MyIA.AI.Notebooks/ : measured on origin/main (30/12 06:45Z,
# measure_dep.py) -- depth 1 : 18 twins, depth 2 : 21, depth 3 : 6 ; the crate is MyIA.AI.Notebooks/Config/rust/myia_nb.
MYNB = {
    2: ("**`std` et la crate locale `myia_nb`.** La seule dépendance admise est la crate locale `myia_nb` du dépôt, "
        "déclarée une seule fois en tête de la première cellule de code par "
        "`:dep myia_nb = { path = \"../../Config/rust/myia_nb\" }` (chemin relatif au dossier du carnet ; "
        "`python scripts/notebook_tools/wire_myia_nb.py --apply <carnet>` l'écrit et le corrige) ; aucune autre crate, "
        "aucun pont Python, aucune lecture de fichier, aucun réseau. Les racines d'import de la source (`math`, "
        "`statistics`, `itertools`, `numpy`, `matplotlib`) sont réimplémentées en Rust standard dans le carnet, sans "
        "substitution ni bibliothèque tierce."),
    3: ("**`std` et la crate locale `myia_nb`.** La seule dépendance admise est la crate locale `myia_nb` du dépôt, "
        "déclarée une seule fois en tête de la première cellule de code par "
        "`:dep myia_nb = { path = \"../../../Config/rust/myia_nb\" }` (chemin relatif au dossier du carnet ; "
        "`python scripts/notebook_tools/wire_myia_nb.py --apply <carnet>` l'écrit et le corrige) ; aucune autre crate, "
        "aucun pont Python, aucune lecture de fichier, aucun réseau. Les racines d'import de la source (`math`, "
        "`statistics`, `itertools`, `numpy`, `matplotlib`) sont réimplémentées en Rust standard dans le carnet, sans "
        "substitution ni bibliothèque tierce."),
}
MYNB_TAIL = ""
LAST = "la valeur du jumeau Python, a son dernier chiffre pres"
def row_gap(cell, cells):
    """A `la ligne N … declare` / `les lignes N et M … declare` row: each listed line may differ by ONE numeric token."""
    what = (f"la ligne {cells[0]} : ecart tolere declare, un seul jeton numerique" if len(cells) == 1
            else "les lignes " + ", ".join(str(c) for c in cells[:-1]) + " et " + str(cells[-1])
                 + " : ecart tolere declare, un seul jeton numerique par ligne")
    return f"| {cell} | {{}} | " + what + " | " + LAST + " |"
TOL = {
 "serre23": [
   "| — | aucune | — | les compteurs de l'enumeration (2 882 401, 5 764 802, 112, 128, 240), les densites (7 decimales) "
   "et le rapport final se comparent a l'octet pres ; seule la distance maximale mesuree admet un ecart d'un jeton |",
   row_gap(8, [1]).format("la distance maximale mesuree au plus proche point de E8 (6 decimales)"),
 ],
}
INTRO_TOL = {
 "serre23": "La page n'affiche que des entiers (comptages), des flottants a six ou sept decimales et des chaines "
            "structurees. Les compteurs et les densites sont exacts (formes closes de la source) ; seule la distance "
            "maximale mesuree sur 20 000 points tires depend du rejeu des tirages et de l'ordre de sommation : la ligne "
            "declaree admet un ecart d'un seul jeton numerique.",
}
EXTRA = {
 "serre23": [
   "Le generateur de la source est cree une seule fois, en cellule 8 : `numpy.random.default_rng(42)`. Les 160 000 "
   "doublets sont tires dans l'ordre de remplissage de la source (huit doublets par point, `uniform(-1.5, 1.5)`), et le "
   "carnet rejoue ce tirage tirage pour tirage par `myia_nb::nprandom::default_rng(42)` puis `uniform(-1.5, 1.5)`. La "
   "distance maximale mesuree (0.925064) est le resultat de ce rejeu.",
   "La boite est `[-3, 3]^8`, bornes incluses (sept valeurs par axe, 5 764 801 points) ; `D8` est l'ensemble des points "
   "dont la somme des coordonnees est paire (arithmetique entiere) et le coset est `D8 + 0.5`. Le carnet fait ce calcul "
   "en entiers : les compteurs (2 882 401, 5 764 802, 112, 128, 240) sont exacts, sans tolerance.",
   "Les densites sont les formes closes de la source, dans le meme ordre d'operations : "
   "`math.pi**4 / math.factorial(4) * r**8` avec `r = math.sqrt(2) / 2`, puis la division par le covolume. Aucune "
   "integration numerique, aucune sommation de volumes.",
   "Les trois cellules d'exercice (les stubs `# TODO etudiant`) restent des gabarits : elles ne sont pas remplies et "
   "n'impriment rien.",
   "Les formes Python sont conservees : `1.0` et `2.0` avec leur point decimal, les entiers sans separateur de "
   "milliers, le caractere `∩` de la source, et les doubles espaces qui alignent les colonnes (ils font partie de la ligne).",
 ],
}
DEPTH = {"serre23": 3}
ALEA = {"serre23": ALEA_NP}
FIG = {"serre23": NOFIG}
def interdits(helper, al_a, fig):
    src = pathlib.Path("D:/vllm/.tmp/lot31_2712/draft/sl01.md").read_text(encoding="utf-8")
    block = src[src.index("## Interdits"):]
    block = re.sub(r"- \*\*Helper local et `std`\.\*\*.*?(?=\n- \*\*)", lambda m: "- " + helper, block, flags=re.S)
    block = re.sub(r"- \*\*Aléa\.\*\*.*?(?=\n- \*\*)", lambda m: "- " + al_a, block, flags=re.S)
    block = re.sub(r"- \*\*Figures\.\*\*.*?(?=\n- \*\*)", lambda m: "- " + fig, block, flags=re.S)
    assert "aima_knowledge" not in block, "page-specific bullet left"
    assert "MT19937 et un mélange CPython" not in block, "the standard RNG bullet is left"
    return block.rstrip()
DRAFT = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else "draft"      # `patch40.py draft_verify` replays elsewhere
def patch(page):
    p = ROOT / DRAFT / f"{page}.md"
    t = p.read_text(encoding="utf-8")
    assert "## Tolerances" not in t and "## Interdits" not in t, page
    rows = "\n".join(TOL[page])
    tol = ("## Tolerances\n\n" + INTRO_TOL[page] + "\n\n"
           + "| Cellule (source) | Grandeur comparee | Tolerance | Compare a |\n|---|---|---|---|\n" + rows + "\n\n"
           + BASE_CLOSE + "\n\n")
    extra = "".join("- " + b + "\n" for b in EXTRA[page])
    inter = interdits(MYNB[DEPTH[page]] + MYNB_TAIL, ALEA[page], FIG[page])
    marker = "\n---\n*Depot depuis la spec a blanc"
    assert marker in t, page
    t = t.replace(marker, "\n" + extra + "\n" + tol + inter + "\n" + marker, 1)
    p.write_text(t, encoding="utf-8", newline="\n")
    print(page, "bytes", len(t.encode()), "| tolerance rows", len(TOL[page]))
if __name__ == "__main__":
    for pg in ("serre23",):
        patch(pg)
