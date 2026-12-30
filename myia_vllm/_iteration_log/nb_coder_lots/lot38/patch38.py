"""patch38.py : finalise the five drafts of lot 38 (add the « Tolerances » and « Interdits » sections pubx demands),
plus the per-page clauses read on the page itself (agent reading of 30/12, 05:20-05:30Z).
Reads the standard prohibition block from the last Rust lot (lot 31) and replaces its three page-specific bullets.
"""
import pathlib, re, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot38_3012")
BASE_INTRO = ("Toutes les sorties texte se comparent à l'octet près, lignes vides structurantes comprises, sauf les lignes "
              "listées ci-dessous. Une valeur numérique est comparée sur sa VALEUR ; la forme que Python donne à un "
              "rationnel (`Fraction(9, 4)`, `9/4`) n'est libre que si une ligne le déclare.")
BASE_CLOSE = ("Tout le reste de la sortie texte se compare à l'octet près, lignes vides structurantes comprises. Une ligne "
              "déclarée n'autorise jamais une valeur numérique différente sur les autres lignes ; une tolérance ne dispense "
              "pas de recalculer les mesures.")
STD_ALEA = ("**Aléa.** La source ne tire pas au hasard (mesuré : aucun appel de générateur aléatoire dans ses cellules de code) ; "
            "le carnet n'en tire pas non plus : aucune valeur tirée n'est écrite en dur, et changer une graine, une taille ou "
            "un budget ne doit pas faire paniquer une cellule.")
NOFIG = ("**Figures.** La source n'en trace aucune (mesuré : aucune sortie `image/*`, aucun `plt.` dans le code) ; le carnet "
         "n'en ajoute aucune (aucun bloc `image/svg+xml`, aucune image bitmap).")
FIG1 = ("**Figures.** La source en trace une (cellule 31, mesuré) ; le carnet la rejoue en SVG écrit à la main par le carnet "
        "lui-même et affiché par `println!(\"EVCXR_BEGIN_CONTENT image/svg+xml\\n{}\\nEVCXR_END_CONTENT\", svg);` — un "
        "`execute_result`, jamais un SVG imprimé dans le texte ; la couleur n'est jamais comparée.")
STD_STD = ("**`std` seulement.** Aucune crate, aucune cellule `:dep`, aucun pont Python, aucune lecture de fichier, aucun réseau, "
           "aucun solveur : les racines d'import de la source (`fractions`, `itertools`, `math`, `numpy`, `matplotlib`) sont "
           "réimplémentées en Rust standard dans le carnet, sans substitution ni bibliothèque tierce.")
NO_TOL_ROW = "| — | aucune | — | la sortie est entièrement exacte (entiers et rationnels) : la comparaison se fait sur la valeur |"
RATIONAL_ROW = ("| toutes | valeurs rationnelles que la source affiche sous la forme Python (`Fraction(a, b)`, `9/4`, `1/3`) | "
                "valeur exacte ; la forme affichée par le carnet Rust est libre (la forme Python n'est pas exigée) | la valeur du "
                "jumeau Python |")
TOL = {
 "complexity03q": [RATIONAL_ROW],
 "informationtheory04": [NO_TOL_ROW],
 "gol08": ["| 5, 9, 12 | durée d'exécution imprimée (`en X.X s`) | non comparable : durée mesurée à l'exécution, seule la structure de la ligne est vérifiée | une durée lue à l'exécution, jamais une constante |"],
 "serre05": [RATIONAL_ROW,
              "| 31 | couleur de la figure (échelle `RdBu_r`, `vmin`/`vmax`, barres de couleur) | non comparée | une échelle de couleur, jamais une valeur |"],
 "echelles09": [
   "| toutes | temps et distances en Ga et Gal (arrondis `.5f`, `.6f`, `.4f`, `.3f`) | 1e-6 | la valeur du jumeau Python |",
   "| — | écarts de raffinement 2048 → 4096 (`.3g`, bruit de sommation) | 1e-9 | la valeur du jumeau Python, à l'ordre de grandeur près |",
 ],
}
INTRO_TOL = {
 "complexity03q": "La page est entièrement déterministe et n'affiche que des valeurs exactes ; une seule ligne est déclarée, sur la FORME d'affichage des rationnels.",
 "informationtheory04": "La page n'affiche que des entiers et des booléens ; aucune tolérance de mesure n'est nécessaire.",
 "gol08": "Les résultats combinatoires de la page sont exacts ; les trois durées imprimées dépendent de la machine et sont déclarées non comparables.",
 "serre05": "Les valeurs de la page sont exactes ; la forme d'affichage des rationnels et la couleur de la figure sont déclarées.",
 "echelles09": "Toutes les valeurs de la page sont des flottants : le dernier chiffre dépend de l'ordre de sommation, la comparaison porte donc sur la valeur avec la tolérance ci-dessous.",
}
EXTRA = {
 "complexity03q": ["Les rationnels de la source sont affichés par Python sous la forme `9/4`, `1/3`, `1`, et certaines listes sous la forme `Fraction(1, 1)` : la VALEUR est celle du jumeau, la forme est libre (ligne de tolérance déclarée). Le flottant `48.0` de la cellule 12 est exact et s'imprime avec son `.0`."],
 "informationtheory04": ["L'import `numpy` de la source est inutilisé (zéro occurrence de `np.` dans le carnet) : il ne se porte pas. La table des syndromes s'imprime dans l'ORDRE D'INSERTION de la source (sept entrées : `(1,)`, `(0, 1)`, `(0, 0, 1)`, `(1, 1)`, `(0, 1, 1)`, `(1, 1, 1)`, `(1, 0, 1)`) ; une table triée s'imprime autrement et échoue."],
 "gol08": ["Les trois durées (`en X.X s`, cellules 5, 9 et 12) sont mesurées à l'exécution et ne sont jamais comparées ; le reste de la ligne est ancré. Les opérations `numpy` de la source (`pad`, `where`, `fliplr`, `array_equal`) sont réimplémentées en Rust standard, sans tableau numpy. L'énumération des motifs suit l'ordre lexicographique de `itertools.combinations` sur `range(b * b)` : une autre ordre d'énumération imprime les témoins dans un autre ordre."],
 "serre05": ["La figure de la cellule 31 est rejouée en SVG écrit par le carnet (voir « Figures ») ; la couleur n'a pas de référence numérique. Le représentant de chaque classe de conjugaison est l'élément représentant la classe ; l'ordre de tri sur `str()` de Python n'est pas portable et n'est pas comparé."],
 "echelles09": ["L'intégrale de Simpson est rejouée avec le même nombre de points (4096) ; les valeurs affichées sont des flottants, la comparaison porte sur la valeur avec la tolérance déclarée, jamais sur le dernier chiffre."],
}
def interdits(al_a, fig):
    src = pathlib.Path("D:/vllm/.tmp/lot31_2712/draft/sl01.md").read_text(encoding="utf-8")
    block = src[src.index("## Interdits"):]
    block = re.sub(r"- \*\*Helper local et `std`\.\*\*.*?(?=\n- \*\*)", "- " + STD_STD, block, flags=re.S)
    block = re.sub(r"- \*\*Aléa\.\*\*.*?(?=\n- \*\*)", "- " + al_a, block, flags=re.S)
    block = re.sub(r"- \*\*Figures\.\*\*.*?(?=\n- \*\*)", "- " + fig, block, flags=re.S)
    assert "aima_knowledge" not in block, "page-specific bullet left"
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
    inter = interdits(STD_ALEA, FIG1 if page == "serre05" else NOFIG)
    marker = "\n---\n*Depot depuis la spec a blanc"
    assert marker in t, page
    t = t.replace(marker, "\n" + extra + "\n" + tol + inter + "\n" + marker, 1)
    p.write_text(t, encoding="utf-8", newline="\n")
    print(page, "bytes", len(t.encode()), "| tolerances", len(TOL[page]))
if __name__ == "__main__":
    for pg in ("complexity03q", "informationtheory04", "gol08", "serre05", "echelles09"):
        patch(pg)
