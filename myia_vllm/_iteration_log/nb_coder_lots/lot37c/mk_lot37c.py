"""Lot 37 (neuvième lot C# de la lane) : les cinq specs de la série Serre100,
rendus par le générateur du harnais épinglé (`nb_coder_blank_spec.render_body`,
langage C#, import en lecture seule).

Série : MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/ -- SERRE-07, 16, 27, 30, 30b :
les cinq carnets Python de la série qui n'ont pas encore de jumeau C# sur origin/main,
après le lot 36 (SERRE-02, 09, 21, 25, 26). Mesuré le 30/12 sur l'arbre 8f983e3206 :
  - SERRE-07, 16, 27, 30 portent UNE cellule à sortie `image/*` (matplotlib) et n'importent
    que la bibliothèque standard Python (+ matplotlib) ;
  - SERRE-30b ne porte AUCUNE figure et n'importe que `functools` : c'est un portage
    stdlib seul (BCL seule), sans amorce ;
  - SERRE-27 et SERRE-30 n'ont PAS de jumeau Rust sur origin/main (mesuré) : leur clause
    « liens entrants » ne mentionne donc pas la barre de navigation du jumeau Rust ;
  - aucune des cinq sources ne tire au hasard ni ne lit de fichier (mesuré, assertion).

Les blocs par carnet (CONV, BANNIERE, objets nommés, mots réservés) sont MESURÉS
sur la source : lecture du AST Python (fonctions, classes, formats, operations),
jamais recopiés d'un autre carnet.

usage :
    python mk_lot37c.py <checkout>     -> draft/<key>.md, lot37c.json, lot37c_measure.json
"""
import ast
import importlib.util as _il
import json
import re
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = "D:/Production/nbcoder/harness-1a9ef9af/servers/sk-agent/harness/nb_coder"
ROOT = Path(__file__).resolve().parent
WT = sys.argv[1]
TODAY = time.strftime("%Y-%m-%d", time.gmtime())

_m = _il.spec_from_file_location("nb_coder_blank_spec", HARNESS + "/nb_coder_blank_spec.py")
B = _il.module_from_spec(_m)
sys.modules["nb_coder_blank_spec"] = B      # dataclasses resolve `cls.__module__` through sys.modules
_m.loader.exec_module(B)

SERIES = "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/"
KEYS = ("s07", "s16", "s27", "s30", "s30b")
BASE = {
    "s07": "SERRE-07-zeros-fonctions-l-gaps-gue",
    "s16": "SERRE-16-fonctions-l-dirichlet-progression-premiers",
    "s27": "SERRE-27-pell-fermat",
    "s30": "SERRE-30-fonction-partition-nombres-pentagonaux",
    "s30b": "SERRE-30b-identites-rogers-ramanujan",
}
SHORT = {
    "s07": "SERRE-07 — Zéros de fonctions L, gaps et statistique GUE",
    "s16": "SERRE-16 — Fonctions L de Dirichlet et théorème des progressions arithmétiques",
    "s27": "SERRE-27 — Pell-Fermat : l'équation x² − d·y² = 1, fractions continues et unité fondamentale",
    "s30": "SERRE-30 — La fonction de partition p(n) par le théorème des nombres pentagonaux",
    "s30b": "SERRE-30b — Identités de Rogers–Ramanujan : partitions espacées contre résidus prescrits",
}
# La cellule de figure de chaque source (mesuré 30/12 : sortie image/* dans une cellule exécutée).
FIG = {"s07": 41, "s16": 27, "s27": 19, "s30": 13}
# les cellules de figure dont la premiere ligne est un import (mesure 30/12) : SERRE-16, 27, 30
FIG_IMPORT_FIRST = {"s16", "s27", "s30"}
# Les pages qui ont un jumeau Rust sur origin/main (mesuré 30/12, arbre 8f983e3206).
WITH_RUST = {"s07", "s16", "s30b"}
GRAIN = "MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35745"
SRC = {k: SERIES + v + "-Python.ipynb" for k, v in BASE.items()}
TARGET = {k: SERIES + v + "-CSharp.ipynb" for k, v in BASE.items()}
RUST = {k: SERIES + v + "-Rust.ipynb" for k, v in BASE.items()}

# Mots reserves de C# (liste du compilateur, sous-ensemble pertinent) : un
# identifiant de la source qui en est un doit etre renomme.
CSHARP_KEYWORDS = {
    "abstract", "as", "base", "bool", "break", "byte", "case", "catch", "char",
    "checked", "class", "const", "continue", "decimal", "default", "delegate", "do",
    "double", "else", "enum", "event", "explicit", "extern", "false", "finally",
    "fixed", "float", "for", "foreach", "goto", "if", "implicit", "in", "int",
    "interface", "internal", "is", "lock", "long", "namespace", "new", "null",
    "object", "operator", "out", "override", "params", "private", "protected",
    "public", "readonly", "ref", "return", "sbyte", "sealed", "short", "sizeof",
    "stackalloc", "static", "string", "struct", "switch", "this", "throw", "true",
    "try", "typeof", "uint", "ulong", "unchecked", "unsafe", "ushort", "using",
    "virtual", "void", "volatile", "while",
}

# Modules Python sans equivalent direct dans la BCL : leur usage est mesure.
TRAPS = [
    # (regex sur le code de la cellule, nom de la regle)
    (r"\bisqrt\(", "`math.isqrt` → fonction nommee `Isqrt` (racine entiere, exacte)"),
    (r"\bgcd\(", "`math.gcd` → fonction nommee `Gcd`"),
    (r"\bcomb\(", "`math.comb` → fonction nommee `Comb` (coefficient binomial)"),
    (r"\bfactorial\(", "`math.factorial` → fonction nommee `Factorial`"),
    (r"\bmath\.sqrt\(", "`math.sqrt` → `Math.Sqrt` (double)"),
    (r"\bmath\.log\(", "`math.log` → `Math.Log` (double)"),
    (r"\bmath\.exp\(", "`math.exp` → `Math.Exp` (double)"),
    (r"\bmath\.pi\b|\bmath\.e\b", "`math.pi` / `math.e` → constantes `double` du carnet"),
    (r"cmath\.exp|cmath\.log", "`cmath.exp` / `cmath.log` → `Complex.Exp` / `Complex.Log`"),
    (r"(?<![\w.])(\d+(?:\.\d+)?)j\b", "litteral imaginaire de Python (`2j`, `17.3j`) → `Complex` "
                                     "(`new Complex(0, 2)`, `Complex.ImaginaryOne * t`)"),
    (r"\.conjugate\(\)", "`.conjugate()` → `Complex.Conjugate`"),
    (r"\.imag\b", "`.imag` → `Complex.Imaginary`"),
    (r"\.real\b", "`.real` → `Complex.Real`"),
    (r"\*\*", "puissance `**` → `PowInt` (jamais `Math.Pow`, qui rend un `double`)"),
    (r"//", "`//` de Python → `FloorDiv` (division entiere, signe du diviseur)"),
    (r"%", "`%` de Python → `Mod` (reste au signe du diviseur)"),
    (r"\[::-1\]", "`[::-1]` (retournement d'une liste) → `Array.Reverse` / `Enumerable.Reverse`"),
    (r"\.sort\(reverse=True\)", "`.sort(reverse=True)` → `OrderByDescending` (tri descendant explicite)"),
    (r"\.items\(\)", "`.items()` → paires `(cle, valeur)` parcours ensemble (jamais un `Dictionary` indexe par une cle de type valeur)"),
    (r"\.keys\(\)", "`.keys()` → les cles, dans l'ordre d'insertion"),
    (r"zip\(", "`zip` → deux suites parcourues ensemble (LINQ `Zip`)"),
    (r"\.split\(", "`.split()` → `Split` (jamais `Regex` pour un separateur litteral)"),
    (r"\.strip\(\)", "`.strip()` → `Trim`"),
    (r"\.join\(", "`str.join` → `string.Join`"),
    (r"\{[^}]*for [^}]*\}", "comprehension de dictionnaire → table ordonnee par cle (jamais un `Dictionary` dont l'ordre n'est pas promis)"),
    (r"\[[^]]*for [^]]*\]", "comprehension de liste → `List<T>` construite cellule par cellule"),
    (r"sorted\(", "`sorted` → `OrderBy` (ordre stable, cle de tri explicite si besoin)"),
    (r"\brepr\(", "`repr` → fonction nommee de rendu (jamais l'implicite de C#)"),
    (r"\{[^}]*:[<>^][^}]*\}", "chaine f avec alignement (`:>n`, `:<n`, `:^n`) → `PadLeft` / `PadRight`"),
    (r"\{[^}]*:[^}]*,[^}]*\}", "chaine f avec separateur de milliers `:,` → "
                               "`ToString(\"N0\", CultureInfo.InvariantCulture)` (VIRGULE, culture invariante)"),
    (r"\{[^}]*:\.\d+[eEfFgG]\}", "chaine f au format `{:.2e}` → `ToString(\"0.00e+00\", "
                                "CultureInfo.InvariantCulture)` (exposant a deux chiffres, signe obligatoire)"),
    (r"\.format\(", "`.format()` → interpolation `$` ou `string.Format`"),
    (r"\bTrue\b|\bFalse\b", "booleens Python → `true` / `false` (jamais `1` / `0`)"),
    (r"\bNone\b", "`None` → `null` pour une reference, `int?` pour une valeur"),
    (r"\bisinstance\(", "`isinstance` → test de type (`is` pour une reference)"),
    (r"\benumerate\(", "`enumerate` → index et valeur, parcours ensemble"),
    (r"\brange\(", "`range` → boucle `for` sur un index (jamais un `Range` LINQ pour un index brut)"),
    (r"\bint\(", "`int()` → `long` (entier 64 bits)"),
    (r"\bfloat\(", "`float()` → `double`"),
    (r"\bstr\(", "`str()` → `ToString` (jamais l'interpolation sans format)"),
    (r"\babs\(", "`abs()` → `Math.Abs`"),
    (r"\bmin\(|\bmax\(", "`min` / `max` → `Math.Min` / `Math.Max`"),
    (r"\bsum\(", "`sum` → `Sum` (LINQ sur `long` / `double`)"),
    (r"\bany\(|\ball\(", "`any` / `all` → `Any` / `All` (LINQ)"),
    (r"\btuple\(", "`tuple()` → type nomme du carnet (egalite par valeur) ou tableau"),
    (r"\blist\(", "`list()` → `List<T>`"),
    (r"\bdict\(", "`dict()` → `Dictionary<K, V>`"),
    (r"\bset\(|\{[^}]*\}", "ensemble → `HashSet<T>`"),
    (r"lru_cache", "`@lru_cache` → table de memoisation explicite du carnet "
                   "(`Dictionary<(long, long), long>`), jamais un attribut .NET"),
    (r"bytearray\(", "`bytearray` du crible → `bool[]` (jamais un `byte` signe) ; la tranche "
                     "`es[p * p::p]` → une boucle qui vide les multiples"),
]


def source_cells(cells):
    """(index, code) des cellules de code, indexees comme le portage."""
    out = []
    for i, c in enumerate(cells):
        if c["cell_type"] == "code":
            out.append((i, "".join(c["source"])))
    return out


def noms_definis(code):
    """Fonctions et classes definies dans le code (AST)."""
    noms, args = [], []
    try:
        t = ast.parse(code)
    except SyntaxError:
        return noms, args
    for n in ast.walk(t):
        if isinstance(n, ast.FunctionDef):
            noms.append(n.name)
            args.append((n.name, [a.arg for a in n.args.args]))
        elif isinstance(n, ast.ClassDef):
            noms.append(n.name)
            args.append((n.name, []))
    return noms, args


def variables_locales(code):
    noms = set()
    try:
        t = ast.parse(code)
    except SyntaxError:
        return noms
    for n in ast.walk(t):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            noms.add(n.id)
    return noms


def premiere_ligne(code):
    for l in code.split("\n"):
        s = l.strip()
        if s and not s.startswith("#"):
            return s
    return code.strip().split("\n")[0] if code.strip() else ""


def sans_commentaires(code):
    """Le code sans commentaires ni chaines : les pieges d'idiome sont cherches
    la ou ils sont ECRITS, pas la ou ils sont commentes. Les docstrings sur
    plusieurs lignes sont retirees entieres (une ligne par ligne les laisserait
    passer : un piege y serait annonce a tort)."""
    nu = re.sub(r'"""[\s\S]*?"""', '""', code)
    nu = re.sub(r"'''[\s\S]*?'''", "''", nu)
    out = []
    for ligne in nu.split("\n"):
        ligne = re.sub(r'"[^"\\\\]*"', '""', ligne)
        ligne = re.sub(r"'[^'\\\\]*'", "''", ligne)
        ligne = re.sub(r'#.*$', '', ligne)
        out.append(ligne)
    return "\n".join(out)


def scan_traps(cells):
    """Regles C# declenchees, avec la cellule ou elles apparaissent."""
    trouve = []
    for i, code in cells:
        nu = sans_commentaires(code)
        for motif, regle in TRAPS:
            if re.search(motif, nu):
                trouve.append((regle, i))
    out, vus = [], set()
    for regle, i in trouve:
        if regle not in vus:
            vus.add(regle)
            out.append((regle, i))
    return out


STRUCT = (
    "Structure : mêmes cellules que la source, mêmes indices et mêmes types (le portage ne peut ni ajouter ni "
    "retirer de cellule, scellé par twin-parity) ; les `using`, les constantes de formatage et les fonctions "
    "nommées s'écrivent dans la première cellule de code, avant leur premier usage, sans produire de sortie. "
    "Chaque nom de haut niveau est déclaré UNE fois dans le carnet (le noyau `.net-csharp` partage un seul espace "
    "de noms entre toutes les cellules) : une réaffectation de même type est une affectation, un nom réutilisé "
    "pour un autre type reçoit un second nom."
)
CULTURE = (
    "Culture (mesuré sur le siège le 27/12 : la culture courante du noyau `.net-csharp` y est `fr-FR`, runtime "
    ".NET 10.0.16) : la première cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = "
    "CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = "
    "CultureInfo.InvariantCulture;`, et chaque formatage passe `CultureInfo.InvariantCulture` explicitement "
    "(`x.ToString(\"F2\", CultureInfo.InvariantCulture)`) ; chaque cellule qui utilise `CultureInfo` porte "
    "`using System.Globalization;`. Les sorties numériques portent le point décimal de la source, indépendamment de "
    "la machine. 31 des 33 jumeaux C# de `SciencesCalcul/Mathematiques/` sur `origin/main` (mesuré le 30/12) "
    "épinglent la culture invariante dans leur code."
)
NULLABLE = (
    "Avertissements nullable : aucune sortie ne porte `CS8632`. Toute cellule qui annote un type référence avec "
    "`?` commence par `#nullable enable` ; sinon le `?` est retiré. (`double?`, `int?` sur les types valeur ne "
    "déclenchent pas l'avertissement.)"
)


def libs_note(k, libs):
    if k in FIG:
        return (
            "Bibliothèques nommées avant l'écriture. La source n'importe aucune bibliothèque tierce de calcul : "
            f"ses racines d'import sont {libs} (mesuré sur la source). `matplotlib` ne sert qu'à la figure ; il n'est "
            "pas qualifié sur la carte `docs/reference/dotnet-ecosystem-map.md` (CoursIA #34786), dont la règle "
            "actuelle pour le tracé est le pattern SVG inline `PlotSvg`, zéro NuGet : ce portage est donc une "
            "accrétion from scratch — bibliothèque standard .NET seule — aucun `#r`, aucun `#load`, "
            "aucun paquet NuGet, aucun pont Python.NET. La source n'a ni tirage (aucun appel de générateur aléatoire "
            "dans les cellules de code, mesuré), ni lecture de fichier (mesuré) : le jumeau C# rejoue les mêmes "
            "entrées avec la BCL seule et rend les mêmes sorties."
        )
    return (
        "Bibliothèques nommées avant l'écriture. La source n'importe AUCUNE bibliothèque tierce de calcul : "
        f"ses racines d'import sont {libs} (mesuré sur la source) ; toutes appartiennent à la bibliothèque "
        "standard Python, dont l'équivalent est la bibliothèque standard .NET seule — aucun `#r`, "
        "aucun `#load`, aucun paquet NuGet, aucun pont Python.NET. La source n'a ni figure (aucune sortie "
        "`image/*` dans ses cellules exécutées, mesuré), ni tirage (aucun appel de générateur aléatoire dans les "
        "cellules de code, mesuré), ni lecture de fichier (mesuré) : le jumeau C# rejoue les mêmes entrées avec "
        "la BCL seule et rend les mêmes sorties."
    )


def pairs_note(k):
    if k in WITH_RUST:
        return (
            "Fiche de paire (schéma des entrées nouvelles, #34219) : `parity_level: semantic`, "
            "`bridge_verdict: SOTA-OK`, `engines:` par côté (`engine: \"code du carnet\"` ; `entry` : Python "
            "« bibliothèque standard seule », C# « bibliothèque standard .NET seule », Rust « bibliothèque "
            "standard seule »), `implementation_independence: independent-rewrite` — la forme de "
            "`scripts/notebook_tools/twin_pairs.d/chaines-02-born-unitarite-incertitude.yaml` sur `origin/main`. "
            "`known_differences` nomme les écarts d'idiomes : les formats et `repr` de Python rendus par des fonctions "
            "nommées du carnet, `//` et `%` de Python sur opérandes négatifs par `FloorDiv`/`Mod`, la division flottante "
            "de Python 3 (`/`) contre la division entière de C# (`/`), et les tables indexées par un type à égalité par "
            "valeur rendues par un type nommé du carnet."
        )
    return (
        "Fiche de paire (schéma des entrées nouvelles, #34219) : `parity_level: semantic`, "
        "`bridge_verdict: SOTA-OK`, `engines:` par côté (`engine: \"code du carnet\"` ; `entry` : Python "
        "« bibliothèque standard seule », C# « bibliothèque standard .NET seule »), "
        "`implementation_independence: independent-rewrite` — la forme de "
        "`scripts/notebook_tools/twin_pairs.d/chaines-02-born-unitarite-incertitude.yaml` sur `origin/main`. "
        "Mesuré le 30/12 sur `origin/main` : cette page n'a PAS de jumeau Rust (aucun "
        "`…-Rust.ipynb` dans la série), la fiche de paire ne porte donc que les deux côtés Python et C#. "
        "`known_differences` nomme les écarts d'idiomes : les formats et `repr` de Python rendus par des fonctions "
        "nommées du carnet, `//` et `%` de Python sur opérandes négatifs par `FloorDiv`/`Mod`, la division flottante "
        "de Python 3 (`/`) contre la division entière de C# (`/`), et les tables indexées par un type à égalité par "
        "valeur rendues par un type nommé du carnet."
    )


def backlink(k):
    tgt = "[jumeau C#](" + BASE[k] + "-CSharp.ipynb"
    tgt = tgt + ")"
    if k in WITH_RUST:
        return (
            "Liens entrants (mesuré sur `origin/main`) — le `[Version C#]` des lignes d'acceptation ci-dessous EST ce "
            f"lien `[jumeau C#]`, la forme de la série : (1) barre de navigation du carnet Python source (cellule 0, "
            f"markdown seul) : après `[jumeau Rust]({BASE[k]}-Rust.ipynb)`, ajouter ` | {tgt}` ; (2) barre de navigation "
            f"du jumeau Rust (cellule 0, markdown seul, aucune cellule de code touchée) : après le lien vers le carnet "
            f"Python, ajouter ` | {tgt}` ; (3) `README.md` de la série : la ligne du carnet dans la table gagne "
            f"` · {tgt}` à la suite du lien du jumeau Rust, dans la même cellule, ET une phrase qui dit ce que porte le "
            "jumeau C# (noyau `.net-csharp`, bibliothèque standard .NET seule, mêmes sorties que la source) dans la "
            "dernière colonne de la même ligne — pas un lien seul, aucune ligne ajoutée ni déplacée ; la série ne porte "
            "aucun `_quarto.yml` (mesuré)."
        )
    return (
        "Liens entrants (mesuré sur `origin/main`) — le `[Version C#]` des lignes d'acceptation ci-dessous EST ce "
        f"lien `[jumeau C#]`, la forme de la série : (1) barre de navigation du carnet Python source (cellule 0, "
        f"markdown seul) : à la fin de la barre, après le lien vers le carnet suivant, ajouter ` | {tgt}` ; "
        f"(2) `README.md` de la série : la ligne du carnet dans la table gagne ` · {tgt}` à la suite du lien du "
        "carnet Python, dans la même cellule, ET une phrase qui dit ce que porte le jumeau C# (noyau `.net-csharp`, "
        "bibliothèque standard .NET seule, mêmes sorties que la source) dans la dernière colonne de la même ligne — "
        "pas un lien seul, aucune ligne ajoutée ni déplacée ; la série ne porte aucun `_quarto.yml` (mesuré). "
        "Mesuré : cette page n'a pas de jumeau Rust sur `origin/main` (aucun `…-Rust.ipynb` à son nom), il n'y a "
        "donc pas de barre de navigation de jumeau Rust à compléter."
    )


def statements(k, noms, params, collisions):
    liste = ", ".join("`%s`" % n for n in noms) or "aucun objet nommé"
    coll = ("les identifiants de la source qui sont des MOTS RÉSERVÉS de C# ("
            + ", ".join("`%s`" % c for c in collisions) + ") sont renommés là où ils sont déclarés") if collisions \
        else "aucun identifiant de la source n'est un mot réservé de C# (mesuré)"
    return (
    "Énoncés et commentaires de stub : les cellules markdown d'exercice et les commentaires des cellules de stub "
    f"nomment les objets C# que le carnet fournit déjà ({liste}) — jamais une construction Python (`lambda`, "
    "`range(`, `len(`, `def `, `dict(`, f-string) ni un identifiant absent du code C# : un nom cité dans la prose ou "
    "dans une consigne existe dans le code C# sous ce nom et avec sa signature C#. Les noms de la source sont "
    f"conservés quand ce sont des identifiants C# valides ; mesuré : {coll}. Les stubs sont compilables et exécutés, "
    "`// TODO etudiant`, sans solution ni indice ajouté, et impriment exactement les lignes de la source."
    )


def conv(k, traps, cell_count, code_count):
    lignes = []
    for regle, i in traps:
        lignes.append(f"cellule {i} : {regle}")
    corps = (" ; ".join(lignes) if lignes else "aucun piège d'idiome mesuré")
    return (
    f"Conventions dans CE carnet (mesuré dans la source, {code_count} cellules de code, {cell_count} cellules) : "
    f"{corps}. Les nombres entiers sont `long` dès que la source les manipulate en `int` sans borne (les "
    "comptages, les produits, les puissances) ; une division `/` entre deux `long` est une division ENTIÈRE en C# "
    "— la division flottante de Python 3 passe par un cast explicite `(double)` quand la source la veut ; les "
    "listes d'entiers s'impriment comme le `repr` de Python (`[1, 2, 3]`) via une fonction nommée ; un tableau "
    "indexé par un type à égalité par valeur devient un type nommé du carnet ou une clé texte."
    )


def objet(k, titre, libs, cell_count, code_count):
    if k in FIG:
        return (
        f"Jumeau C# du carnet {BASE[k]} : {titre}. "
        "Le carnet Python calcule avec la bibliothèque standard Python seule (racines d'import mesurées : "
        f"{libs}) ; `matplotlib` n'y sert qu'à la figure (cellule {str(FIG[k])}), et n'a pas d'équivalent dans la bibliothèque "
        "standard .NET : le jumeau C# fait le même parcours pédagogique (mêmes sections, mêmes exercices, mêmes tableaux "
        "de résultats) avec la bibliothèque standard .NET seule — aucun paquet NuGet, aucun pont — et redessine la figure "
        "en SVG écrit à la main, par le pattern `PlotSvg` des jumeaux C# à figure de la série. Aucun tirage, aucune "
        "lecture de fichier. Prose reprise intégralement."
        ).replace("{fig}", str(FIG[k]))
    return (
    f"Jumeau C# du carnet {BASE[k]} : {titre}. "
    "Le carnet Python n'utilise que la bibliothèque standard Python "
    f"({libs}) ; aucune figure, aucun tirage, aucune lecture de fichier. Le jumeau C# fait le même parcours "
    "pédagogique (mêmes sections, mêmes exercices, mêmes tableaux de résultats) avec la bibliothèque standard .NET "
    "seule — aucun paquet NuGet, aucun pont — et rend les mêmes sorties. Prose reprise intégralement."
    )


# Ce que trace chaque cellule de figure (mesuré 30/12 sur les quatre sources à figure).
FIGTRACE = {
    "s07": (
        "un histogramme (`ax.hist`, 40 classes sur l'intervalle `[0, 3]`, en densité, alpha `0.55`, couleur "
        "`#4477aa`) des gaps normalisés réunis des deux familles (ζ et χ₄), la courbe de la loi de Wigner "
        "(`#cc3311`, épaisseur `2.2`) et l'exponentielle de Poisson en pointillés (`#228833`), l'axe des abscisses "
        "« gap normalise », l'axe des ordonnées « densite », le titre « Repulsion des petits gaps : familles L "
        "mesurees contre Wigner et Poisson », la légende en haut à droite (corps 9) et l'annotation fléchée "
        "« zone repoussée »"
    ),
    "s16": (
        "deux panneaux côte à côte (`plt.subplots(1, 2, figsize=(11, 4))`) : à gauche (`q = 4`), les deux courbes "
        "`4·π(x;4,a)/π(x)` tracées en points et segments pour `a = 1` (`tab:blue`) et `a = 3` (`tab:red`), les "
        "légendes « a = 1 mod 4 » et « a = 3 mod 4 », la droite horizontale noire en pointillés à `1.0`, l'axe des "
        "abscisses en échelle logarithmique, le titre « q = 4 : pi(x;4,a).phi(4)/pi(x) -> 1 » et l'étiquette « x » ; "
        "à droite (`q = 5`), les quatre courbes des classes `a = 1, 2, 3, 4` (`tab:blue`, `tab:green`, `tab:orange`, "
        "`tab:red`), la même droite, le titre « q = 5 : pi(x;5,a).phi(5)/pi(x) -> 1 », l'étiquette « x » et la légende "
        "en corps 8 ; les abscisses sont `10^2, 10^3, 10^4, 10^5, 10^6`"
    ),
    "s27": (
        "un nuage de points (`ax.scatter`, taille `22`) de `x1`, la plus petite solution de `x^2 - d y^2 = 1`, en "
        "fonction de `d` pour `2 <= d <= 100` non carré, en deux séries selon la parité de la période de √d "
        "(« periode impaire (Pell -1 soluble) » et « periode paire (Pell -1 insoluble) »), l'axe des ordonnées en "
        "échelle logarithmique, l'étiquette « d », l'étiquette « x1 — plus petite solution de x^2 - d y^2 = 1 "
        "(echelle log) », le titre « L'unite fondamentale de Z[sqrt(d)] : taille erratique, echelle logarithmique », "
        "une grille (alpha `0.3`), la légende en haut à gauche (corps 9) et l'annotation `d={d} (l={l})` des trois "
        "plus grandes valeurs de `x1`"
    ),
    "s30": (
        "une courbe (`ax.semilogy`, points et segments, couleur `navy`, taille de point `3`) de `p(n)` pour "
        "`n = 0..100`, l'axe des ordonnées en échelle logarithmique, les traits verticaux gris en pointillés aux "
        "nombres pentagonaux généralisés `g(j) <= 100`, les légendes « p(n) — récurrence pentagonale » et "
        "« nombres pentagonaux g(j) », l'étiquette « n », l'étiquette « p(n)  (échelle log) » et le titre "
        "« Croissance de la fonction de partition p(n) »"
    ),
}

# Ce que la cellule de figure IMPRIME (mesuré 30/12 : sorties de flux texte de la cellule).
FIGPRINT = {
    "s07": (
        "la cellule n'IMPRIME RIEN (mesuré : aucun flux texte en sortie) : le jumeau n'y reproduit donc aucune "
        "ligne de la source ; il y imprime les valeurs qu'il trace (les 40 densités de l'histogramme et les valeurs "
        "des deux courbes de référence, calculées, vérifiées par `Exige`) et affiche la figure, comme le font sur "
        "`origin/main` les jumeaux de SERRE-17, 18 et 20, dont la cellule Python n'imprime rien non plus."
    ),
    "s16": (
        "la cellule n'IMPRIME RIEN (mesuré : aucun flux texte en sortie) : le jumeau n'y reproduit donc aucune "
        "ligne de la source ; il y imprime les valeurs qu'il trace (les rapports `4·π(x;4,a)/π(x)` et "
        "`5·π(x;5,a)/π(x)` aux cinq abscisses, calculés, vérifiés par `Exige`) et affiche la figure, comme le font "
        "sur `origin/main` les jumeaux de SERRE-17, 18 et 20, dont la cellule Python n'imprime rien non plus."
    ),
    "s27": (
        "la cellule IMPRIME six lignes, APRÈS `plt.show()` : l'en-tête `{'rang':>4} {'d':>4} {'l':>3} {'x1':>14}` "
        "puis les cinq lignes du classement des plus grandes unités fondamentales, chacune de la forme "
        "`{'rang':>4} {'d':>4} {'l':>3} {'x1':>14}` (rang 1 à 5). Le jumeau affiche la figure, puis rend ces six "
        "lignes à l'identique, dans cet ordre."
    ),
    "s30": (
        "la cellule n'IMPRIME RIEN (mesuré : aucun flux texte en sortie) : le jumeau n'y reproduit donc aucune "
        "ligne de la source ; il y imprime les valeurs qu'il trace (les 101 valeurs `p(n)` pour `n = 0..100` et les "
        "nombres pentagonaux généralisés inférieurs ou égaux à 100, calculées, vérifiées par `Exige`) et affiche la "
        "figure, comme le font sur `origin/main` les jumeaux de SERRE-17, 18 et 20, dont la cellule Python n'imprime "
        "rien non plus."
    ),
}


def figure_note(k):
    return (
        "Figure (mesuré sur la source) : la cellule {fig} est la SEULE cellule à sortie `image/*` du carnet "
        "(`image/png`, produite par `matplotlib`) ; elle trace {trace}. {imprime} "
        "Le jumeau C# redessine cette figure en SVG écrit à la main, dans la MÊME cellule, avec la bibliothèque "
        "standard .NET seule — aucun paquet de tracé, aucun pont : mêmes données, mêmes libellés, mêmes axes, "
        "même légende, mêmes titres que la source. "
        "**ÉCHELLE (règle mesurée le 30/12 sur le siège, `matplotlib` 3.11.0)** : même type "
        "d'échelle que la source — linéaire ou logarithmique — et des **limites de cadre "
        "calculées comme `matplotlib` les prend par défaut** (`axes.xmargin` et `axes.ymargin` "
        "valent `0.05`) : sur un axe linéaire, 5 % de l'étendue des valeurs tracées de part et "
        "d'autre ; sur un axe logarithmique, 5 % de l'étendue de leurs logarithmes (en décades) "
        "de part et d'autre ; sur l'histogramme en densité, la limite basse reste `0`. Deux "
        "exemples relevés sur ce siège : des points de `10` à `100000` en échelle logarithmique "
        "ont pour cadre `[6,3096 ; 158489,32]`, pas `[10 ; 100000]` ; des valeurs de `0,1` à "
        "`1/6` ont pour cadre vertical `[0,096667 ; 0,170000]`. Le jumeau calcule ses quatre "
        "limites par cette règle — les hauteurs des `vlines`, des barres et des courbes y "
        "comptent comme des données tracées — et les **imprime en clair** dans la cellule de "
        "figure : un cadre arrondi à la main (« de 0 à 0,25 ») n'est pas la même échelle. "
        "Le pattern de restitution est celui des jumeaux C# à figure de la série, mesuré sur `origin/main` "
        "(SERRE-17, 18, 20, 20b, 20c : 5 jumeaux à figure sur les 15 jumeaux C# de la série ; chacun avec une "
        "seule sortie `image/svg+xml` dans la cellule de figure et 0 erreur) : `record PlotSvg(string Content);`, "
        "`Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), \"image/svg+xml\");` et "
        "`Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), \"image/svg+xml\");` déclarés UNE fois dans la "
        "première cellule de code (avec `using Microsoft.DotNet.Interactive;` et "
        "`using Microsoft.DotNet.Interactive.Formatting;`), puis `display(new PlotSvg(svg.ToString()));` dans la "
        "cellule de figure — jamais un SVG échappé dans une sortie texte, ni l'arbre `text/html` de l'objet. "
        "Les valeurs que la figure trace sont CALCULÉES par la cellule et imprimées, et **chacune d'elles est vérifiée par `Exige`** — à une unité de son dernier chiffre imprimé, jamais plus lâche (une tolérance dix fois plus large est un rejet) — par une seconde voie de calcul (recomptage direct, formule fermée) ou par une identité que la source établit ; une valeur imprimée sans contrôle est un rejet ; "
        "jamais recopiées : c'est la règle du harnais pour les figures, et le précédent mesuré le dit (pour "
        "SERRE-17, 18 et 20, la cellule Python n'imprime rien et le jumeau imprime les valeurs tracées ; pour "
        "SERRE-20b et 20c, la cellule Python imprime et le jumeau reproduit ses lignes à l'identique)."
    ).replace("{fig}", str(FIG[k])).replace("{trace}", FIGTRACE[k]) \
     .replace("{imprime}", FIGPRINT[k][0].upper() + FIGPRINT[k][1:])


# --- amorce du specificateur ---------------------------------------------------
# Ecrite et executee UNE fois sous `.net-csharp` sur le siege ai-01 le 30/12 (fichiers
# amorce/<key>.csx, sorties observees dans amorce/<key>.json ; SDK .NET 10.0.116,
# dotnet-interactive 1.0.712001). Le generateur ecrit une section a trous pour une
# entree `from_scratch` : chaque trou est remplace par la ligne MESUREE de la feuille.
AMORCE_TYPES = {
    "s07": (
        "`record Rat(BigInteger Num, BigInteger Den);` — la fraction exacte (les nombres de Bernoulli : la source "
        "utilise `fractions.Fraction`) ; `record PlotSvg(string Content);` — le type de restitution de la figure."
    ),
    "s16": (
        "`record Caractere(SortedDictionary<long, Complex> Valeurs);` — le caractère de Dirichlet (une valeur "
        "complexe par classe inversible : la source utilise un dictionnaire `a -> complex`) ; "
        "`record PlotSvg(string Content);` — le type de restitution de la figure."
    ),
    "s27": (
        "`record Solution(BigInteger X, BigInteger Y);` — une solution `(x, y)` de l'équation de Pell (en "
        "`BigInteger` : la troisième puissance de l'unité fondamentale de `d = 61` a 29 chiffres dans la source) ; "
        "`record PlotSvg(string Content);` — le type de restitution de la figure."
    ),
    "s30": (
        "`record TablePartitions(long[] Valeurs);` — la table des valeurs de la fonction de partition (la source la "
        "construit comme une liste `p = [0] * (n + 1)` ; `long` suffit, `p(200) = 3 972 999 029 388`) ; "
        "`record PlotSvg(string Content);` — le type de restitution de la figure."
    ),
    "s30b": (
        "`record TablePartitions(long[] Valeurs);` — la table d'un dénombrement (la source construit ses tables "
        "comme des listes `dp = [0] * (nmax + 1)` ; `long` suffit sur sa fenêtre `n <= 60`) ; "
        "`record SerieGauche(long[] Coefficients);` — les coefficients de la série de gauche (la fonction "
        "`lhs_series` de la source). La source mémoïse sa récurrence avec `@lru_cache(maxsize=None)` : le jumeau "
        "tient la même table explicitement, `Dictionary<(long Rem, long Maxp), long>`."
    ),
}
FORMATT = (
    "`Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), \"image/svg+xml\");` puis "
    "`Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), \"image/svg+xml\");` (à la suite de "
    "`using Microsoft.DotNet.Interactive;` et `using Microsoft.DotNet.Interactive.Formatting;`)"
)
AMORCE_APPEL = {
    "s07": FORMATT + ", puis `var b4 = new Rat(-1, 30); Console.WriteLine($\"{b4.Num}/{b4.Den}\");`",
    "s16": FORMATT + (
        ", puis `var chi = new Caractere(new SortedDictionary<long, Complex> { [1] = Complex.One, "
        "[4] = -Complex.One }); Console.WriteLine(chi.Valeurs[4].Real.ToString(\"+0;-0\", "
        "CultureInfo.InvariantCulture));`"
    ),
    "s27": (
        FORMATT + ", puis `static Solution Composer(Solution s1, Solution s2, BigInteger d) => "
        "new(s1.X * s2.X + d * s1.Y * s2.Y, s1.X * s2.Y + s2.X * s1.Y);` (l'identité de "
        "Brahmagupta-Fibonacci, celle de la fonction `composer` de la source), puis "
        "`var u = new Solution(3, 2); Console.WriteLine($\"({u.X}, {u.Y})\");` et "
        "`var epsilon = new Solution(1766319049, 226153980); var e2 = Composer(epsilon, epsilon, 61); "
        "var e3 = Composer(e2, epsilon, 61);` puis l'affichage de `e2` et `e3`"
    ),
    "s30": FORMATT + (
        ", puis `var t = new TablePartitions(new long[] { 1, 1, 2, 3, 5, 7 }); "
        "Console.WriteLine(string.Join(\" | \", t.Valeurs.Select((v, i) => $\"p({i})={v}\")));`"
    ),
    "s30b": (
        "`var t = new TablePartitions(new long[] { 1, 1, 1, 1, 2, 2, 3, 3, 4 }); "
        "Console.WriteLine($\"table = {string.Join(\", \", t.Valeurs)}\");` puis "
        "`var memo = new Dictionary<(long, long), long> { [(0L, 0L)] = 1L }; "
        "Console.WriteLine($\"memo(0,0) = {memo[(0L, 0L)]}\");` (à la suite de "
        "`using System.Collections.Generic;`)"
    ),
}
AMORCE_OBS = {
    "s07": "`-1/30`, 0 erreur.",
    "s16": (
        "`-1` puis `+1.0`, 0 erreur. Le format signé `\"+0;-0\"` (et `\"+0.0;-0.0\"`) rend la partie réelle d'un "
        "nombre complexe comme la fonction `fmt` de la source : **jamais le `ToString` par défaut d'un `Complex`** "
        "(mesuré : il rend `<-1.0-00i; -+0.0+00i>`)."
    ),
    "s27": (
        "`(3, 2)`, puis `unite^2 : 6239765965720528801 + 798920165762330040 sqrt61   (19 chiffres)`, puis "
        "`unite^3 : 22042834973108102061352541449 + 2822295814832482312327709940 sqrt61   (29 chiffres)`, "
        "0 erreur. Les deux dernières lignes sont IDENTIQUES aux deux lignes que la source affiche pour `d = 61` "
        "(mesuré sur la source) : l'amorce ne les recopie pas, elle les recompose par l'identité de "
        "Brahmagupta-Fibonacci."
    ),
    "s30": "`p(0)=1 | p(1)=1 | p(2)=2 | p(3)=3 | p(4)=5 | p(5)=7`, 0 erreur.",
    "s30b": (
        "`table = 1, 1, 1, 1, 2, 2, 3, 3, 4` puis `memo(0,0) = 1`, 0 erreur. La table est celle que la source "
        "affiche elle-même pour `n = 0..8` (ses partitions en parties espacées)."
    ),
}
AMORCE_DOC = {
    "s07": (
        "[`System.Numerics.BigInteger`](https://learn.microsoft.com/dotnet/api/system.numerics.biginteger) et "
        "[`CultureInfo.InvariantCulture`](https://learn.microsoft.com/dotnet/api/system.globalization.cultureinfo) "
        "sur learn.microsoft.com ; le formateur de figure : le code du jumeau "
        "`SERRE-20-sylow-p-sous-groupes-CSharp.ipynb` sur `origin/main` (blob `44523be22b80`, cellules 2 et 22)."
    ),
    "s16": (
        "[`System.Numerics.Complex`](https://learn.microsoft.com/dotnet/api/system.numerics.complex), "
        "[`System.Numerics.BigInteger`](https://learn.microsoft.com/dotnet/api/system.numerics.biginteger) et "
        "[`CultureInfo.InvariantCulture`](https://learn.microsoft.com/dotnet/api/system.globalization.cultureinfo) "
        "sur learn.microsoft.com ; le formateur de figure : le code du jumeau "
        "`SERRE-20-sylow-p-sous-groupes-CSharp.ipynb` sur `origin/main` (blob `44523be22b80`, cellules 2 et 22)."
    ),
    "s27": (
        "[`System.Numerics.BigInteger`](https://learn.microsoft.com/dotnet/api/system.numerics.biginteger) et "
        "[`CultureInfo.InvariantCulture`](https://learn.microsoft.com/dotnet/api/system.globalization.cultureinfo) "
        "sur learn.microsoft.com ; le formateur de figure : le code du jumeau "
        "`SERRE-20-sylow-p-sous-groupes-CSharp.ipynb` sur `origin/main` (blob `44523be22b80`, cellules 2 et 22)."
    ),
    "s30": (
        "[`CultureInfo.InvariantCulture`](https://learn.microsoft.com/dotnet/api/system.globalization.cultureinfo) "
        "sur learn.microsoft.com ; le formateur de figure : le code du jumeau "
        "`SERRE-20-sylow-p-sous-groupes-CSharp.ipynb` sur `origin/main` (blob `44523be22b80`, cellules 2 et 22)."
    ),
    "s30b": (
        "[`Dictionary<TKey,TValue>`](https://learn.microsoft.com/dotnet/api/system.collections.generic.dictionary-2) "
        "(la table de mémoïsation, à clé tuple) et "
        "[`CultureInfo.InvariantCulture`](https://learn.microsoft.com/dotnet/api/system.globalization.cultureinfo) "
        "sur learn.microsoft.com ; jumeau de convention du dossier (sans figure, culture invariante épinglée) : "
        "`SERRE-29-reciprocite-quadratique-legendre-CSharp.ipynb` sur `origin/main`."
    ),
}
STUB_ANCHOR = ("- Les exercices de la source deviennent des stubs compilables et exécutables sans "
               "erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et "
               "les indices écrits dans la source sont conservés.\n")
STUB_RULE = (
    "- **Stub sans résultat, markdown et portée arithmétique (règle mesurée le 30/12 sur la page SERRE-02, "
    "trois refus du critique)** : une fonction de la source dont le squelette rend `None` donne un stub C# "
    "qui rend **`null`** — type nullable (`long?`, `BigInteger?`), jamais `0` ni une autre valeur inventée ; "
    "la cellule markdown de l'exercice nomme les cases vides du carnet C# (« `null` »), jamais `None` ; les "
    "**lignes imprimées** restent celles de la source, mot pour mot, y compris celles qui contiennent le mot "
    "`None` ; et tout produit intermédiaire qui peut dépasser `long.MaxValue` (9,22×10^18) — par exemple deux "
    "résidus modulo `p^N` quand `p^N` dépasse ≈ 3,04×10^9 — se calcule en `BigInteger` : un débordement "
    "`long` est silencieux et donne un résultat faux.\n"
)
FORMAT_RULE = (
    "- **Format scientifique : l'exposant se réécrit (règle mesurée le 30/12 sur le siège, page SERRE-07)** : "
    "quand la source imprime un nombre en notation scientifique (`:.1e`, `:.0e`, `:.3e`…), le jumeau C# ne "
    "s'en remet pas au format `\"E\"` de .NET, qui écrit l'exposant sur **trois chiffres** (`1.7E-009`, "
    "`3.2E-015`, `4E-015`, `1E-014` — mesuré : .NET 10, culture invariante) alors que Python l'écrit sur "
    "**deux chiffres au moins**, en minuscule (`1.7e-09`, `3.2e-15`, `4e-15`, `1e-14`) : le jumeau sépare "
    "mantisse et exposant et réécrit l'exposant (deux chiffres au moins, `+` devant un exposant positif, "
    "lettre `e`) ; un remplissage de zéros ne suffit pas. Les lignes imprimées sont EXACTEMENT celles de "
    "la source, et le formateur est vérifié par un `Exige` sur un exposant à un seul chiffre significatif.\n"
)
CONSTANT_RULE = (
    "- **Aucune constante recopiée de la sortie du jumeau Python (règle mesurée le 30/12 sur le siège, page "
    "SERRE-30)** : la valeur que la source affiche n'apparaît NULLE PART dans le carnet C# — ni dans une "
    "comparaison (`x == 190569292`), ni dans un `Exige`/`ExigeProche`, ni comme valeur par défaut ; une "
    "tolérance de mesure (`1e-5`) reste permise. Le contrôle d'une valeur affichée passe par une **seconde "
    "voie calculée** (autre algorithme, formule fermée) ou par une **propriété mathématique** (signe, "
    "monotonie, ordre de grandeur) ; sans seconde route, la valeur est calculée et affichée, et rien "
    "d'autre.\n"
)
PLACEHOLDERS = (
    ("- Types centraux : <2 ou 3 déclarations (class, record, struct, alias de type) avec leur signature>",
     lambda k: "- Types centraux : " + AMORCE_TYPES[k]),
    ("- Premier appel : <la ou les lignes qui ouvrent l'usage du paquet> — sortie observée : <sortie>",
     lambda k: "- Premier appel : " + AMORCE_APPEL[k] + " — sortie observée (exécutée le 30/12 sur le siège ai-01, "
               "noyau `.net-csharp`, SDK .NET 10.0.116, dotnet-interactive 1.0.712001) : " + AMORCE_OBS[k]),
    ("- Documentation d'API : <pages learn.microsoft.com ou du dépôt amont utiles au codeur>",
     lambda k: "- Documentation d'API : " + AMORCE_DOC[k]),
)

# Mesures de la source : aucun tirage, aucune lecture de fichier (affirmation des notes).
FORBIDDEN = re.compile(r"\brandom\b|np\.random|default_rng|\bopen\(|\.read_text\(|__file__|subprocess|os\.environ")


# --- lecture des sources -----------------------------------------------------
tree = B.GitTree(WT, "origin/main")
ref_sha = tree.short_sha()
print("arbre mesure :", ref_sha)

mesures = {}
for k in KEYS:
    nb = json.loads(tree.blob(SRC[k])[1])
    cells = source_cells(nb["cells"])
    noms, params = [], []
    collisions = set()
    for i, code in cells:
        n, a = noms_definis(code)
        noms += n
        params += a
        collisions |= (variables_locales(code) & CSHARP_KEYWORDS)
    libs = ", ".join("`%s`" % r for r in B.import_roots(nb)) or "aucune"
    titre = SHORT[k].split(" — ", 1)[1]
    nb_cells = len(nb["cells"])
    code_count = len(cells)
    code_all = "\n".join(c for _i, c in cells)
    assert not FORBIDDEN.search(code_all), (k, "tirage ou lecture de fichier dans la source")
    assert (k in FIG) == bool(B.detect_figures(nb)), (k, "figure mesuree inattendue", B.detect_figures(nb))
    assert tree.exists(RUST[k]) == (k in WITH_RUST), (k, "jumeau Rust : presence inattendue")
    mesures[k] = {
        "cells": nb_cells, "code": code_count, "libs": libs,
        "noms": sorted(set(noms)), "collisions": sorted(collisions),
        "traps": scan_traps(cells),
        "premiere": premiere_ligne(cells[0][1]) if cells else "",
        "figures": B.detect_figures(nb), "alea": B.detect_alea(nb),
        "titre": titre,
    }
    print(k, nb_cells, "cells", code_count, "code |", libs, "| noms",
          len(mesures[k]["noms"]), "| collisions", mesures[k]["collisions"],
          "| figures", mesures[k]["figures"])

GRAIN_TAIL = ""
lang = B.LANGS["csharp"]
ctx = B.Context(lang=lang, ref="origin/main", ref_sha=ref_sha, today=TODAY)
(ROOT / "draft").mkdir(exist_ok=True)

for k in KEYS:
    m_ = mesures[k]
    if k in FIG:
        banniere = (
            "Pas de bannière d'environnement dans la source : la première cellule de code commence par `"
            + m_["premiere"].replace("`", "'") + "` ; le jumeau C# n'ajoute aucune ligne d'environnement et déclare "
            "ses `using` et ses fonctions nommées dans cette première cellule de code, sans sortie propre. La figure "
            "de la source (cellule " + str(FIG[k]) + ") est produite par `matplotlib` dans la source ; dans le jumeau C# "
            "elle est redessinée en SVG écrit à la main et restituée par `display(new PlotSvg(...))` — la seule sortie "
            "riche de cette cellule."
        )
        deps = (
            "Dépendances : aucune — bibliothèque standard .NET seule ; aucun paquet NuGet, aucun pont Python.NET, "
            "aucun `#r`, aucun `#load` ; aucun réseau, aucun Lean, aucun accès au compendium privé, aucune "
            "lecture de fichier, aucun tirage ; la figure `matplotlib` de la source est redessinée en SVG écrit à la "
            "main (BCL seule, aucun paquet de tracé)."
        )
    else:
        banniere = (
            "Pas de bannière d'environnement dans la source : la première cellule de code commence par `"
            + m_["premiere"].replace("`", "'") + "` ; le jumeau C# n'ajoute aucune ligne d'environnement et déclare "
            "ses `using` et ses fonctions nommées dans cette première cellule de code."
        )
        deps = (
            "Dépendances : aucune — bibliothèque standard .NET seule ; aucun paquet NuGet, aucun pont Python.NET, "
            "aucun `#r`, aucun `#load` ; aucun réseau, aucun Lean, aucun accès au compendium privé, aucune "
            "lecture de fichier, aucun tirage."
        )
    notes = [pairs_note(k), libs_note(k, m_["libs"]), STRUCT, banniere,
             statements(k, m_["noms"], [], m_["collisions"]),
             backlink(k), CULTURE, NULLABLE, {"clause": "py_repr"}, {"clause": "executed"},
             {"clause": "printed"}, {"clause": "nav"}, conv(k, m_["traps"], m_["cells"], m_["code"])]
    if k in FIG:
        notes.insert(2, figure_note(k))
    spec = {
        "file": "lot37c.json",
        "from_scratch": k in FIG,   # matplotlib n'est pas qualifie (carte dotnet-ecosystem-map.md) : tracage par le
                                    # pattern SVG inline PlotSvg (zero NuGet), donc accretion from scratch (BCL seule).
                                    # une cellule de figure dont la premiere ligne est un import est typee
                                    # « preamble » par le generateur (priorite a l'import en tete), ce qui ferait
                                    # passer ses impressions et sa figure a la trappe : forcee « porte entierement ».
        "force_solved": [FIG[k]] if k in FIG_IMPORT_FIRST else [],
        "title": f"Spec portage C# -- {SHORT[k]} (lot C# · vllm n°37)",
        "grain": GRAIN,
        "parent": 99999,
        "source": SRC[k], "target": TARGET[k],
        "objet": objet(k, m_["titre"], m_["libs"], m_["cells"], m_["code"]),
        "notes": notes,
        "deps_clause": deps,
    }
    m = B.measure(tree, spec)
    assert not m.target_on_ref and not m.csharp_on_ref, (k, "cible deja sur origin/main")
    m.rust_on_ref = False           # le refus C# du generateur epingle ne connait pas le melange Rust/C# (#2457)
    body = B.render_body(spec, m, ctx)
    if STUB_ANCHOR in body:            # regle du 30/12 (SERRE-02) : stub `null`, markdown `null`, `BigInteger`
        body = body.replace(STUB_ANCHOR, STUB_ANCHOR + STUB_RULE
                                 + FORMAT_RULE + CONSTANT_RULE)      # regles 5 et 6 du 30/12
    NAV_OLD = "Navigation : `[Version Python]` vers le carnet Python"
    NAV_NEW = "Navigation : `[jumeau Python]` vers le carnet Python"
    if NAV_OLD in body:
        body = body.replace(NAV_OLD, NAV_NEW)
    for ph, make in PLACEHOLDERS:
        assert ph in body, (k, ph)
        body = body.replace(ph, make(k))
    assert "#99999" in body and "`" + TARGET[k] + "`" in body
    assert len(body.encode()) < 60000, (k, len(body.encode()))
    (ROOT / f"draft/{k}.md").write_text(body, encoding="utf-8", newline="")
    print(k, "->", len(body.encode()), "octets |", len(m.nb["cells"]), "cellules")

leaves = [{"target": TARGET[k], "short": SHORT[k]} for k in KEYS]
body = (ROOT / "lot37c_body.md").read_text(encoding="utf-8").replace("\r\n", "\n").strip("\n")
cfg = {"title": ("[C#] Lot « C# · vllm n°37 » — jumeaux C# de cinq carnets de la série Serre100 "
                 "(SciencesCalcul/Mathematiques/Serre100 : SERRE-07, 16, 27, 30, 30b — quatre sources à une figure "
                 "matplotlib redessinée en SVG, une source sans figure ; bibliothèque standard Python seule), "
                 "auto-approvisionnement de la lane vllm"),
       "body": body, "leaves": leaves, "seen": []}
(ROOT / "lot37c.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
(ROOT / "lot37c_measure.json").write_text(json.dumps({"tree": ref_sha, "leaves": mesures},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
print("tree", ref_sha)
