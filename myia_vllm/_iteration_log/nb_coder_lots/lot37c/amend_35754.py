"""amend_35754.py [--apply] : ajoute au corps de la feuille #35754 (SERRE-27, lot C# n°37) la
regle manquante, mesuree sur le verdict du critique du 30/12 02:47:30Z (run
issue-35754-e4a79922) :

  c19 (majeur) : les quatre limites calculees (XMin, XMax, LogMin, LogMax) ne sont jamais
       imprimees, alors que la spec l'impose (« les imprime en clair dans la cellule de
       figure ») ; et les 90 valeurs x1 tracees ne sont pas toutes imprimees — seuls les
       cinq records du tableau final le sont, alors que l'Acceptation impose que CHAQUE
       valeur tracee soit imprimee par une sortie reelle et verifiee par une assertion.
       Mesure sur la source (`origin/main` ef495470b7c, cellule 19) : la figure trace les
       points (d, x1) pour d de 2 a 100, les carres exclus — 99 valeurs moins 9 carres = 90
       points ; l'axe vertical est logarithmique ; les annotations des trois records sont
       decalees en `xytext=(6, 4)` (6 points a droite, 4 points vers le haut).
  c19 (mineur) : l'annotation est decalee vers le bas au lieu de vers le haut.
  c29 (mineur) : l'indice de l'exercice 2 garde la construction Python `composer(u, (3, 2), 2)`,
       incompatible avec la signature C# `composer(Solution, Solution, BigInteger)`.

La feuille recoit aussi la regle generique des stubs (30/12, mesuree sur SERRE-02) : elle a ete
publiee avant que cette regle ne soit connue.

Le script insere les puces APRES la puce des stubs (une seule occurrence) et relit le corps
apres PATCH. Sans --apply : essai a sec.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
APPLY = "--apply" in sys.argv
ROOT = Path("D:/vllm/.tmp/cyc30a")
REPO = "repos/jsboige/CoursIA"
ISSUE = 35754

ANCHOR = ("- Les exercices de la source deviennent des stubs compilables et exécutables sans "
          "erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les "
          "consignes et les indices écrits dans la source sont conservés.\n")

STUB_RULE = (
    "- **Stub sans résultat, markdown et portée arithmétique (règle mesurée le 30/12 sur la page "
    "SERRE-02, trois refus du critique)** : une fonction de la source dont le squelette rend "
    "`None` donne un stub C# qui rend **`null`** — type nullable (`long?`, `BigInteger?`), jamais "
    "`0` ni une autre valeur inventée ; la cellule markdown de l'exercice nomme les cases vides "
    "du carnet C# (« `null` »), jamais `None` ; les **lignes imprimées** restent celles de la "
    "source, mot pour mot, y compris celles qui contiennent le mot `None` ; et tout produit "
    "intermédiaire qui peut dépasser `long.MaxValue` (9,22×10^18) — par exemple deux résidus "
    "modulo `p^N` quand `p^N` dépasse ≈ 3,04×10^9 — se calcule en `BigInteger` : un débordement "
    "`long` est silencieux et donne un résultat faux.\n"
)

FIGURE_RULE = (
    "- **La figure imprime TOUTES les valeurs qu'elle trace, et ses quatre limites (règle mesurée "
    "le 30/12 02:47Z, refus du critique sur cette page)** : la source (cellule 19, mesurée) trace "
    "les points `(d, x1)` pour `d` de 2 à 100, **les carrés exclus** — 99 valeurs moins 9 carrés = "
    "**90 points** — sur un axe vertical logarithmique, et décale l'annotation des trois records en "
    "`xytext=(6, 4)` (6 points vers la droite, **4 points vers le haut**). L'Acceptation impose que "
    "chaque valeur tracée soit **imprimée** par une sortie réelle et vérifiée par une assertion : "
    "le jumeau C# affiche donc les **90 triplets `(d, ℓ, x1)`** — pas seulement les cinq records du "
    "tableau final — et **les quatre limites qu'il calcule** (`XMin`, `XMax`, `LogMin`, `LogMax`), "
    "imprimées en clair dans la cellule de figure ; une valeur tracée sans sortie ni contrôle est "
    "un rejet. Les annotations suivent le décalage de la source, vers le **haut**. Un indice "
    "d'exercice qui nomme une construction Python nomme son équivalent C# (ici "
    "`composer(u, new Solution(3, 2), 2)` et non `composer(u, (3, 2), 2)`), sinon l'étudiant ne "
    "peut pas le suivre littéralement dans le carnet C#.\n"
)


def get_body(n):
    r = subprocess.run(["gh", "api", "-X", "GET", f"{REPO}/issues/{n}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"GET {n}: {r.stderr[:300]}")
    return json.loads(r.stdout)["body"].replace("\r\n", "\n")


body = get_body(ISSUE)
(ROOT / f"spec_{ISSUE}_before.md").write_text(body, encoding="utf-8", newline="")
assert body.count(ANCHOR) == 1, ("ancre", body.count(ANCHOR))
assert "La figure imprime TOUTES les valeurs" not in body, "la regle est deja presente"
new = body.replace(ANCHOR, ANCHOR + STUB_RULE + FIGURE_RULE)
(ROOT / f"spec_{ISSUE}_after.md").write_text(new, encoding="utf-8", newline="")
print(f"#{ISSUE} : 2 puces ajoutees | {len(body.encode())} -> {len(new.encode())} octets"
      + ("" if APPLY else "  (essai a sec)"))
if APPLY:
    p = ROOT / f"_spec_{ISSUE}.json"
    p.write_text(json.dumps({"body": new}, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(["gh", "api", "-X", "PATCH", f"{REPO}/issues/{ISSUE}", "--input", str(p),
                        "--jq", "{number,html_url}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"PATCH {ISSUE}: {r.stderr[:300]}")
    back = get_body(ISSUE)
    assert back == new, (ISSUE, "corps relu different", len(back), len(new))
    print(f"#{ISSUE} : PATCH relu, corps identique, {time.strftime('%H:%M:%SZ', time.gmtime())}")
