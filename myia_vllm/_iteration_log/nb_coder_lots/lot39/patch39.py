"""patch39.py : finalise the five drafts of lot 39 (adds the « Tolerances » and « Interdits » sections pubx demands),
plus the per-page clauses read on the page itself (readings of 30/12, 06:10-06:20Z).
Reads the standard prohibition block from the last Rust lot (lot 31) and replaces its three page-specific bullets.

The tolerance vocabulary is the one the gate reads (`nb_coder_integrate.parse_spec_tolerance_rows`):
- the first column of a row holds the CELL NUMBERS (a row whose first column holds no digit is invisible) ;
- a mask row is only consulted when the strict comparison already failed (a mask that holds replaces the
  strict measure of the cell, a mask that does not hold is named beside the divergence) ;
- `lignes N et M … declare` lets the LISTED lines differ by ONE numeric token each, every other line byte-identical ;
- `invariants` replaces the strict measure of a cell that carries no comparable result (the environment cell).
"""
import pathlib, re, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot39_3012")
BASE_INTRO = ("Toutes les sorties texte se comparent à l'octet près, lignes vides structurantes comprises, sauf les lignes "
              "listées ci-dessous. Une valeur numérique est comparée sur sa VALEUR ; la forme que Python donne à un "
              "rationnel (`Fraction(9, 4)`, `9/4`) n'est libre que si une ligne le déclare.")
BASE_CLOSE = ("Tout le reste de la sortie texte se compare à l'octet près, lignes vides structurantes comprises. Une ligne "
              "déclarée n'autorise jamais une valeur numérique différente sur les autres lignes ; une tolérance ne dispense "
              "pas de recalculer les mesures.")
STD_ALEA = ("**Aléa.** La source ne tire pas au hasard (mesuré : aucun appel de générateur aléatoire dans ses cellules de code) ; "
            "le carnet n'en tire pas non plus : aucune valeur tirée n'est écrite en dur, et changer une graine, une taille ou "
            "un budget ne doit pas faire paniquer une cellule.")
ALEA_PY = ("**Aléa.** La source tire au hasard (mesuré : `random.Random(seed)`, la lignée MT19937 de CPython) ; le carnet "
           "rejoue ces tirages **tirage pour tirage** par la crate locale `myia_nb` (`pyrandom::PyRandom::new(graine)`), "
           "dans l'ordre exact de la source : aucune sortie tirée n'est écrite en dur, et changer une graine ne fait pas "
           "paniquer une cellule.")
ALEA_NP = ("**Aléa.** La source tire au hasard (mesuré : `numpy.random.default_rng(graine)`, la lignée PCG64 de NumPy) ; le "
           "carnet rejoue ces tirages **tirage pour tirage** par la crate locale `myia_nb` (`nprandom::default_rng(graine)`), "
           "dans l'ordre exact de remplissage de la source : aucune sortie tirée n'est écrite en dur, et changer une graine "
           "ne fait pas paniquer une cellule.")
NOFIG = ("**Figures.** La source n'en trace aucune (mesuré : aucune sortie `image/*`, aucun `plt.` dans le code) ; le carnet "
         "n'en ajoute aucune (aucun bloc `image/svg+xml`, aucune image bitmap).")
FIG2 = ("**Figures.** La source en trace (mesuré : une sortie `image/png` dans chaque cellule de figure) ; le carnet rejoue "
        "chacune en SVG écrit à la main par le carnet lui-même et affiché par "
        "`println!(\"EVCXR_BEGIN_CONTENT image/svg+xml\\n{}\\nEVCXR_END_CONTENT\", svg);` — un `execute_result`, jamais un SVG "
        "imprimé dans le texte ; la couleur n'est jamais comparée.")
STD_STD = ("**`std` seulement.** Aucune crate, aucune cellule `:dep`, aucun pont Python, aucune lecture de fichier, aucun réseau, "
           "aucun solveur : les racines d'import de la source (`math`, `statistics`, `collections`, `itertools`, `numpy`, "
           "`matplotlib`) sont réimplémentées en Rust standard dans le carnet, sans substitution ni bibliothèque tierce.")
MYNB_1 = ("**`std` et la crate locale `myia_nb`.** La seule dépendance admise est la crate locale `myia_nb` du dépôt, "
          "déclarée une seule fois en tête de la première cellule de code par "
          "`:dep myia_nb = { path = \"../Config/rust/myia_nb\" }` (chemin relatif au dossier du carnet ; "
          "`python scripts/notebook_tools/wire_myia_nb.py --apply <carnet>` l'écrit et le corrige) ; aucune autre crate, "
          "aucun pont Python, aucune lecture de fichier, aucun réseau. Les racines d'import de la source (`math`, "
          "`statistics`, `numpy`, `matplotlib`) sont réimplémentées en Rust standard dans le carnet, sans substitution ni "
          "bibliothèque tierce.")
MYNB_2 = ("**`std` et la crate locale `myia_nb`.** La seule dépendance admise est la crate locale `myia_nb` du dépôt, "
          "déclarée une seule fois en tête de la première cellule de code par "
          "`:dep myia_nb = { path = \"../../Config/rust/myia_nb\" }` (chemin relatif au dossier du carnet ; "
          "`python scripts/notebook_tools/wire_myia_nb.py --apply <carnet>` l'écrit et le corrige) ; aucune autre crate, "
          "aucun pont Python, aucune lecture de fichier, aucun réseau. Les racines d'import de la source (`math`, "
          "`statistics`, `numpy`, `matplotlib`) sont réimplémentées en Rust standard dans le carnet, sans substitution ni "
          "bibliothèque tierce.")
LAST = ("la valeur du jumeau Python, a son dernier chiffre pres")
def rows_gap(cells):
    """A `lignes N et M … declare` row: the listed lines may differ by ONE numeric token each."""
    listed = ", ".join(str(c) for c in cells[:-1]) + " et " + str(cells[-1])
    return (f"les lignes {listed} : ecart tolere declare, un seul jeton numerique par ligne", LAST)
TOL = {
 "semantickernel00": [
   "| — | aucune | — | les deux cellules qui impriment (2 et 5) se comparent a l'octet pres, la forme des listes comprise |"],
 "gametheory11g": [
   "| — | aucune | — | les six lignes de la cellule 15 (les estimations de Monte-Carlo) se comparent a l'octet pres |"],
 "langlands09": [
   "| 4 | les deux valeurs `L(11a1, 1)` et `L'(37a1, 1)` (12 decimales) | " + rows_gap([10, 11])[0] + " | " + LAST + " |",
   "| 6 | les dix-huit valeurs `L = ...` et `L' = ...` du tableau (9 decimales) | " + rows_gap(list(range(2, 20)))[0] + " | " + LAST + " |",
   "| 8 | les quatre valeurs `L(E_d, 1)` (12 decimales), dont le zero negatif | " + rows_gap([4, 5, 6, 7])[0] + " | " + LAST + " |",
 ],
 "gol11": [
   "| — | aucune | — | les populations mesurees (cellules 9, 12 et 15) se comparent a l'octet pres |"],
 "serre06": [
   "| 2 | **invariants** : annonce de l'environnement — le carnet Rust annonce le sien (Rust, bibliothèque standard seule), "
   "jamais les imports de la source | invariants | invariants, pas le texte de la source |",
   "| 19 | les sept densites du tableau des dimensions (6 decimales) et la colonne `2^(1-n)` en notation scientifique | "
   + rows_gap([2, 3, 4, 5, 6, 7, 8])[0] + " | " + LAST + " |",
 ],
}
INTRO_TOL = {
 "semantickernel00": "La page n'imprime que du texte : trois lignes, dont deux listes de noms de variables. Aucune tolerance de mesure n'est necessaire ; la comparaison est exacte, listes Python comprises.",
 "gametheory11g": "La page n'affiche que du texte et des flottants ; la cellule 15 estime 100 000 ordres par regime et par graine. Le rejeu des tirages doit etre exact : une valeur differente est un defaut du rejeu, pas une tolerance.",
 "langlands09": "Les valeurs de la page sont des flottants (12, 9 et 6 decimales) issus de sommes compensees et de `exp`, `log`, `sqrt` ; la comparaison porte sur la valeur, a son dernier chiffre pres. Les lignes declarees admettent un ecart d'un seul jeton numerique chacune ; tout le reste de la ligne reste identique.",
 "gol11": "La page n'affiche que des entiers, des booleens et deux listes ; les populations mesurees viennent d'un semis aleatoire rejoue tirage pour tirage. Aucune tolerance de mesure n'est necessaire : une population differente est un defaut du rejeu des tirages.",
 "serre06": "Les valeurs de la page sont des densites (6 decimales), des volumes (3 decimales) et un tableau en notation scientifique. La cellule 2 est une annonce d'environnement, declaree par invariants ; les lignes du tableau des dimensions admettent un ecart d'un seul jeton numerique chacune.",
}
EXTRA = {
 "semantickernel00": [
   "Les listes s'impriment dans la forme Python (`['EMBEDDING_API_KEY']`, guillemets simples, virgule) : la forme de Rust (`[\"EMBEDDING_API_KEY\"]`) n'est pas acceptee. L'espace avant les deux-points vient de l'espace de separation de `print` ; il fait partie de la ligne.",
   "Le contrat des variables est un dictionnaire dont l'ordre de declaration est celui de la source (generation, embeddings, proxy, qdrant_distant) : une table trie s'imprime autrement. La fonction de la source ne renvoie que des NOMS, jamais une valeur.",
   "La cellule 5 est un gabarit d'exercice : elle reste un gabarit (la configuration de l'exercice est vide), et les deux lignes qu'elle imprime le sont aussi.",
 ],
 "gametheory11g": [
   "Les tirages de la cellule 15 sont rejoues tirage pour tirage par `myia_nb::pyrandom::PyRandom::new(graine)` (la lignée MT19937 de CPython), dans l'ordre de la source : la valeur, puis le statut informe, puis le bruit (deux tirages quand l'ordre est informe, trois sinon). Un generateur neuf est cree pour chaque regime et chaque graine.",
   "L'ecart-type est celui d'un echantillon (denominateur `n - 1`), comme `statistics.stdev` de CPython ; l'intervalle est a 95 % (`1.96`). Le tableau de la cellule 15 s'imprime avec ses largeurs de colonnes (27, 7, 9, 9, 11, 11 et 25) et le separateur de milliers (`100,000`).",
   "Les formes Python sont conservees : `True` pour les booleens, et les intervalles (`[7.905, 8.132]`) ecrits comme la source les ecrit, avec la virgule et l'espace.",
 ],
 "langlands09": [
   "Le noyau de la source est Python 3.13 : `sum()` sur des flottants y est **compense** (Neumaier). Un carnet qui somme naivement ne reproduit pas les derniers chiffres de LANGLANDS-09 : la somme du carnet est compensee de la meme facon, et les operations sont faites dans l'ordre de la source.",
   "Le zero negatif de la cellule 8 (`-0.000000000000`) fait partie du texte : le signe est compare, un zero positif ne vaut pas ce zero.",
   "La valeur `L(E_d, 1)` de la cellule 8 sort d'une somme de termes qui s'annulent presque : la serie de la cellule 10 (`n_max = 5000`) et le produit d'Euler (`premiers <= 2000`) sont deux implementations distinctes, l'une par serie, l'autre par produit ; le carnet les rejoue toutes les deux.",
 ],
 "gol11": [
   "Le semis aleatoire des cellules 9 et 12 rejoue les 14 400 tirages du `default_rng(graine)` de NumPy dans l'ordre de remplissage de la source (rang par rang), par `myia_nb::nprandom::default_rng(graine)` ; la graine 0 donne le meme champ dans les deux cellules, et les trois graines de la cellule 9 (0, 1 et 7) donnent les trois populations annoncees.",
   "Les formes Python sont conservees : `True` pour les booleens (comparaison de deux grilles et du planeur) et `[1, 1]` pour le deplacement du planeur ; `py_bool` et `py_list` de la crate locale les ecrivent.",
   "Les deux figures sont rejouees en SVG ecrit par le carnet (voir « Figures ») : la courbe de population des trois graines (cellule 9) et la courbe de persistance (cellule 12) ; les valeurs tracees et leurs quatre limites sont nommees dans le SVG, la couleur n'est jamais comparee.",
   "Le moteur B3/S23 compte les huit voisines et applique la regle ; les trois figures d'attracteur (block, blinker, planeur) sont l'oracle du carnet : elles doivent se comporter comme la source, sinon les mesures qui suivent n'ont pas de sens.",
 ],
 "serre06": [
   "La ligne d'environnement de la cellule 2 (`imports OK`) n'est pas rejouee : le carnet Rust annonce le sien (`Rust, bibliothèque standard seule`). C'est la seule ligne du carnet qui change, et elle est declaree.",
   "La notation scientifique de la colonne `2^(1-n)` s'imprime avec deux chiffres d'exposant (`5.00e-01`, comme la source) : la forme de Rust (`5.00e-1`) n'est pas acceptee.",
   "La fonction `gamma` de `math` n'existe pas dans la bibliotheque standard de Rust : le carnet la reimplemente (les arguments de la page donnent des formes closes : `gamma(2)`, `gamma(3)`, `gamma(5)`, `gamma(6)` et `gamma(13)` sont des entiers, `gamma(5/2)` vaut `3/4` fois la racine de pi). Les densites imprimees (6 decimales) et le rapport final (entier) restent identiques.",
   "La preuve de Fermat s'execute dans l'ordre de la source (b externe, a interne, croissants) : le couple `(a, b)` imprime depend de cet ordre.",
   "Les deux figures sont rejouees en SVG ecrit par le carnet (voir « Figures ») : l'empilement carre et hexagonal (cellule 7) et la maille FCC en 3D (cellule 16) ; les valeurs tracees et leurs quatre limites sont nommees dans le SVG, la couleur n'est jamais comparee.",
 ],
}
HELPER = {"semantickernel00": STD_STD, "gametheory11g": MYNB_1, "langlands09": STD_STD,
          "gol11": MYNB_2, "serre06": STD_STD}
# The generator writes one bullet of its own that forbids every `:dep`; on the two pages that rejoue
# their draws with the local crate, that bullet contradicts the Interdits below -- it is rewritten, not left.
FIX_ACCEPT = {
 "gametheory11g": ("- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.",
                   "- `std` et la crate locale `myia_nb` (voir « Interdits ») : la ligne `:dep` de cette crate, "
                   "en tête de la première cellule de code, et rien d'autre ; aucun pont Python, ni réseau, Lean, "
                   "solveur ni accès au compendium privé."),
 "gol11": ("- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.",
           "- `std` et la crate locale `myia_nb` (voir « Interdits ») : la ligne `:dep` de cette crate, "
           "en tête de la première cellule de code, et rien d'autre ; aucun pont Python, ni réseau, Lean, "
           "solveur ni accès au compendium privé."),
}
ALEA = {"semantickernel00": STD_ALEA, "gametheory11g": ALEA_PY, "langlands09": STD_ALEA,
        "gol11": ALEA_NP, "serre06": STD_ALEA}
FIG = {"semantickernel00": NOFIG, "gametheory11g": NOFIG, "langlands09": NOFIG,
       "gol11": FIG2, "serre06": FIG2}
def interdits(helper, al_a, fig):
    src = pathlib.Path("D:/vllm/.tmp/lot31_2712/draft/sl01.md").read_text(encoding="utf-8")
    block = src[src.index("## Interdits"):]
    block = re.sub(r"- \*\*Helper local et `std`\.\*\*.*?(?=\n- \*\*)", lambda m: "- " + helper, block, flags=re.S)
    block = re.sub(r"- \*\*Aléa\.\*\*.*?(?=\n- \*\*)", lambda m: "- " + al_a, block, flags=re.S)
    block = re.sub(r"- \*\*Figures\.\*\*.*?(?=\n- \*\*)", lambda m: "- " + fig, block, flags=re.S)
    assert "aima_knowledge" not in block, "page-specific bullet left"
    assert "MT19937 et un mélange CPython" not in block, "the standard RNG bullet is left"
    return block.rstrip()
def patch(page):
    p = ROOT / "draft" / f"{page}.md"
    t = p.read_text(encoding="utf-8")
    assert "## Tolerances" not in t and "## Interdits" not in t, page
    rows = "\n".join(TOL[page])
    tol = ("## Tolerances\n\n" + INTRO_TOL[page] + "\n\n"
           + "| Cellule (source) | Grandeur comparee | Tolerance | Compare a |\n|---|---|---|---|\n" + rows + "\n\n"
           + BASE_CLOSE + "\n\n")
    extra = "".join("- " + b + "\n" for b in EXTRA[page])
    if page in FIX_ACCEPT:
        old, new = FIX_ACCEPT[page]
        assert old in t, (page, "acceptance bullet not found")
        t = t.replace(old, new, 1)
    inter = interdits(HELPER[page], ALEA[page], FIG[page])
    marker = "\n---\n*Depot depuis la spec a blanc"
    assert marker in t, page
    t = t.replace(marker, "\n" + extra + "\n" + tol + inter + "\n" + marker, 1)
    p.write_text(t, encoding="utf-8", newline="\n")
    print(page, "bytes", len(t.encode()), "| tolerance rows", len(TOL[page]))
if __name__ == "__main__":
    for pg in ("semantickernel00", "gametheory11g", "langlands09", "gol11", "serre06"):
        patch(pg)
