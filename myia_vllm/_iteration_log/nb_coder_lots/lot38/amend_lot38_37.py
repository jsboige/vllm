"""amend_lot38_37.py [--apply] : correct the specs of the leaves that failed this cycle, from the
critic's and the gate's measured reasons (30/12, 05:19-05:47Z).

Rust leaves (lot 38): a `## Tolerances` row is read by the gate only when its first column holds
cell numbers -- « toutes » and « — » rows were invisible (spec_tolerances: 0, every cell compared
strictly); bools are printed as Python prints them; the optional argument of the source keeps its
public signature. C# leaves (lot 37): mantissa precision of the scientific format, the named
tolerance against the printed unit, the figure limits checked, the grid merged per class.

Without --apply: writes the amended bodies next to this script and prints what changed."""
import difflib
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("D:/vllm/.tmp/cyc30b")
APPLY = "--apply" in sys.argv
REPO = "jsboige/CoursIA"

COMMON_RUST = [
    "- **Booléens (règle mesurée le 30/12 sur une feuille de ce lot).** Python imprime `True` / `False` ; Rust imprime `true` / `false`. "
    "Le carnet Rust écrit la forme Python, y compris dans un tuple ou un vecteur affiché : la casse compte et la comparaison est stricte.",
    "- **Affichage des conteneurs.** Un tuple s'imprime entre parenthèses, une liste entre crochets, les chaînes entre quotes simples "
    "(`('a', 'b')`, `['a', 'b']`), séparées par `, ` ; un tuple d'un élément garde sa virgule (`('a',)`), le tuple vide s'écrit `()`.",
    "- **Arguments facultatifs (règle mesurée le 30/12 sur une feuille de ce lot).** Une fonction de la source dont un paramètre a une "
    "valeur par défaut garde, en Rust, une fonction publique de même nom et d'arité minimale (les seuls paramètres obligatoires) ; la "
    "variante qui prend le paramètre explicitement porte un autre nom.",
]
RATIONALS = ("la VALEUR est celle du jumeau, la forme est libre (ligne de tolérance déclarée)",
             "la VALEUR et la FORME sont celles du jumeau (comparaison stricte)")
TAIL = ("Tout le reste de la sortie texte se compare à l'octet près, lignes vides structurantes comprises. "
        "Une ligne déclarée n'autorise jamais une valeur numérique différente sur les autres cellules ; "
        "une tolérance ne dispense pas de recalculer les mesures.")
TABLE_HEAD = "| Cellule (source) | Grandeur comparee | Tolerance | Compare a |\n|---|---|---|---|"

TOL = {
    "35824": (
        "La page est entièrement déterministe et n'affiche que des valeurs exactes. Une seule cellule est déclarée : celle où la source "
        "annonce ses imports Python. Ailleurs la valeur ET la forme se comparent : rationnels (`Fraction(a, b)` dans un conteneur, `a/b` "
        "seul, `a` quand le dénominateur vaut 1), booléens (`True`, `False`), `.0` du flottant de la cellule 12.\n\n"
        + TABLE_HEAD + "\n"
        "| 2 | **invariants** : annonce de l'environnement — le carnet Rust annonce le sien (Rust, bibliothèque standard seule), jamais "
        "les imports de la source ; sa seconde ligne est conservée à l'identique | invariants | invariants, pas le texte de la source |\n\n"
        + TAIL),
    "35825": (
        "La page n'affiche que des entiers, des listes d'entiers et des booléens ; aucune ligne de tolérance : chaque cellule se compare "
        "à l'octet près, booléens compris (`True`, `False`).\n\n" + TAIL),
    "35826": (
        "Les résultats combinatoires de la page sont exacts ; les trois durées imprimées dépendent de la machine et sont déclarées non "
        "comparables. Ailleurs la comparaison est stricte : booléens (`True`, `False`), tuples et listes comme Python les imprime.\n\n"
        + TABLE_HEAD + "\n"
        "| 5, 9, 12 | durée d'exécution imprimée (`en X.X s`) | non comparable : durée mesurée à l'exécution, seule la structure de la "
        "ligne est vérifiée | une durée lue à l'exécution, jamais une constante |\n\n" + TAIL),
    "35827": (
        "Les valeurs de la page sont exactes (entiers et rationnels) et se comparent en valeur ET en forme : `Fraction(a, b)` dans un "
        "conteneur, `a/b` seul, `a` si le dénominateur vaut 1 ; les booléens s'écrivent `True` / `False`. La cellule 2 (« Outils "
        "chargés : … », « Exemple MN : … ») imprime des résultats calculés, pas une annonce d'environnement : elle se compare strictement. "
        "Une seule ligne est déclarée : la couleur de la figure.\n\n"
        + TABLE_HEAD + "\n"
        "| 31 | couleur de la figure (échelle `RdBu_r`, `vmin`/`vmax`, barres de couleur) | non comparée | une échelle de couleur, jamais une valeur |\n\n"
        + TAIL),
    "35828": (
        "Toutes les valeurs de la page sont des flottants affichés avec un nombre fixe de décimales (`.5f`, `.6f`, `.4f`, `.3f`) : le "
        "carnet Rust reproduit les mêmes décimales, la comparaison est stricte et aucune ligne de tolérance n'est déclarée. Les écarts "
        "de raffinement 2048 → 4096 (`.3g`) se reproduisent de la même façon.\n\n" + TAIL),
}

EXTRA_RUST = {
    "35825": [
        "- **Provenance (règle mesurée le 30/12 sur cette feuille).** La source écrit sa provenance sous forme de chemin absolu de "
        "disque (cellules 0 et 22) : le port écrit le chemin RELATIF `Bibliographie IA/InformationTheory/…` — même sous-dossier, même "
        "nom de fichier, même empreinte SHA-256 — et ne recopie jamais le chemin absolu.",
    ],
}

CSHARP = {
    "35752": [
        "- **Précision de la mantisse (règle mesurée le 30/12 05:31Z sur cette page, deuxième refus du critique).** La source affiche "
        "`.1e` (une décimale : `3.2e-15`) et `.0e` (aucune : `4e-15`). Après la réécriture de l'exposant, la mantisse garde le nombre "
        "de décimales de son format : un formateur par précision rencontrée dans la source, jamais le « E » à six décimales de .NET "
        "(`3.219647e-15` est un refus). Cellules 2, 12, 16, 27 et 32.",
        "- **`TolPoissonSerie` (même refus).** Les valeurs de la série de Poisson sont affichées à six décimales : leur tolérance nommée "
        "vaut `1e-6`, pas `1e-9`.",
    ],
    "35755": [
        "- **Limites de la figure contrôlées (règle mesurée le 30/12 05:30Z sur cette page, deuxième refus du critique).** La cellule "
        "de la figure affiche ses quatre limites (`XMin`, `XMax`, `LogMin`, `LogMax`) et les valeurs `10^logMin`, `10^logMax` : chacune "
        "est vérifiée avant l'affichage par une seconde voie (formule fermée ou relecture des bornes) et contrôlée par `ExigeProche` "
        "à `1e-6`. Un flottant affiché n'est jamais laissé sans contrôle.",
        "- **Grille de la figure (même refus).** Le fond de grille est dessiné par classe : les graduations verticales sont fusionnées "
        "dans un seul `<path>`, les horizontales dans un autre ; les axes, les points et la légende restent des classes distinctes. "
        "Pas un `<line>` par maille.",
    ],
}


def fetch(n):
    r = subprocess.run(["gh", "api", f"repos/{REPO}/issues/{n}", "--jq", ".body"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, (n, r.stderr[:200])
    return r.stdout


def replace_tol_section(body, new):
    lines = body.split("\n")
    start = next(i for i, ln in enumerate(lines) if re.match(r"^#{2,6}\s*tolerances?\b", ln.strip(), re.I))
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^#{1,6}\s+\S", lines[i].strip())), len(lines))
    return "\n".join(lines[:start] + ["## Tolerances", ""] + new.split("\n") + [""] + lines[end:])


def insert_before(body, anchor_prefix, block):
    lines = body.split("\n")
    idx = [i for i, ln in enumerate(lines) if ln.startswith(anchor_prefix)]
    assert len(idx) == 1, (anchor_prefix, len(idx))
    i = idx[0]
    return "\n".join(lines[:i] + block + [""] + lines[i:])


def append_before_footer(body, block):
    lines = body.split("\n")
    idx = [i for i, ln in enumerate(lines) if ln.strip() == "---"]
    assert idx, "no footer rule"
    i = idx[-1]
    while i > 0 and not lines[i - 1].strip():
        i -= 1
    return "\n".join(lines[:i] + block + lines[i:])


def amend(n, body):
    if n in TOL:
        body = replace_tol_section(body, TOL[n])
        block = list(COMMON_RUST) + EXTRA_RUST.get(n, [])
        body = insert_before(body, "Dépendances mesurées :", block)
        if n == "35824":
            assert body.count(RATIONALS[0]) == 1, body.count(RATIONALS[0])
            body = body.replace(RATIONALS[0], RATIONALS[1])
    else:
        body = append_before_footer(body, CSHARP[n])
    return body


for n in sys.argv[1:] if not sys.argv[1:] == ["--apply"] and len(sys.argv) > 1 and sys.argv[1] != "--apply" else list(TOL) + list(CSHARP):
    old = fetch(n)
    new = amend(n, old)
    assert "🤖 Generated with" in new and new.lstrip().startswith("**Statut : [SPEC-DRAFT]**"), n
    (ROOT / f"amended_{n}.md").write_text(new, encoding="utf-8")
    plus = minus = 0
    for ln in difflib.unified_diff(old.split("\n"), new.split("\n"), lineterm="", n=0):
        if ln.startswith("+") and not ln.startswith("+++"):
            plus += 1
        elif ln.startswith("-") and not ln.startswith("---"):
            minus += 1
    line = f"#{n}: {len(old)} -> {len(new)} chars (+{plus}/-{minus})"
    if APPLY:
        r = subprocess.run(["gh", "api", "-X", "PATCH", f"repos/{REPO}/issues/{n}", "-F", f"body=@{ROOT / f'amended_{n}.md'}",
                            "--jq", ".body|length"], capture_output=True, text=True, encoding="utf-8")
        line += f" | PATCH rc={r.returncode} -> {r.stdout.strip()[:12]} {r.stderr.strip()[:120]}"
    print(line)
