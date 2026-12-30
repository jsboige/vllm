"""amend_35741.py [--apply] : ajoute au corps de la feuille #35741 (SERRE-02) la regle
manquante, mesuree sur trois refus du critique (verdict `reject` du 30/12 01:46:14Z, run
issue-35741-3de6e117, 3e tentative) :

  c1  (majeur) : `PowMod(long a, long e, long m)` fait `r * a` et `a * a` en `long` ; pour
       l'exercice 3 (p = 16843, N = 3 -> m = p^3 ~ 4,78e12) le produit de deux residus
       atteint ~2,28e25, tres au-dela de long.MaxValue (9,22e18) : le debordement est
       SILENCIEUX et le resultat est faux. Il faut `BigInteger`.
  c29 (majeur) : le stub `zeta_p3` rend `0` la ou la source rend `None` (absence de
       resultat) : il faut un type nullable (`long?`) et `null`.
  c12 (majeur) : la consigne markdown garde le `None` de Python : elle doit nommer `null`.

Fait verifie sur la source (`origin/main` ef495470b7c de l'arbre du tapis) : cellule 12
(« les cases vides (`None`) marquent le travail a faire »), cellule 13 (les lignes imprimees
contiennent `None`), cellule 29 (`return None  # TODO etudiant`), cellule 33 (`zeta_p(16843,
1, N=3)`).

Le script insere UNE puce apres la puce des stubs (une seule occurrence) et relit le corps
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
ISSUE = 35741

ANCHOR = ("- Les exercices de la source deviennent des stubs compilables et exécutables sans "
          "erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les "
          "consignes et les indices écrits dans la source sont conservés.\n")

ADDED = (
    "- **Stub sans résultat, markdown et portée arithmétique (règle mesurée le 30/12 02:15Z, "
    "après trois refus du critique sur cette page)** : (a) la source rend `None` quand elle "
    "n'a pas de résultat (cellule 29 : `def zeta_p3(...)` se termine par `return None  # TODO "
    "etudiant`) ; le stub C# rend alors **`null`** — type nullable (`long?`, `BigInteger?`), "
    "jamais `0`, jamais `0/1`, jamais une valeur inventée : `0` se lit comme le résultat d'une "
    "fonction implémentée ; (b) la cellule markdown de l'exercice (cellule 12) nomme les cases "
    "vides du carnet C# : « cases vides (`null`) », jamais `None` — `None` est absent du code "
    "C# ; les **lignes imprimées** restent celles de la source, mot pour mot, y compris celles "
    "qui contiennent le mot `None` (cellule 13) ; (c) **portée arithmétique** : un produit de "
    "deux résidus modulo `p^N` dépasse `long` dès que `p^N` est grand — exercice 3, "
    "`p = 16843`, `N = 3` : module ≈ 4,78×10^12, produit de deux résidus jusqu'à ≈ 2,28×10^25, "
    "bien au-delà de `long.MaxValue` (9,22×10^18) ; l'exponentiation modulaire "
    "(`BigInteger.ModPow`), l'inverse modulaire (algorithme d'Euclide étendu sur `BigInteger`, "
    "comme `pow(k, -1, m)` côté source) et leurs produits intermédiaires se font donc en "
    "`BigInteger`, jamais en `long` : un débordement `long` est silencieux et donne un résultat "
    "faux.\n"
)


def get_body(n):
    r = subprocess.run(["gh", "api", "-X", "GET", f"{REPO}/issues/{n}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"GET {n}: {r.stderr[:300]}")
    return json.loads(r.stdout)["body"].replace("\r\n", "\n")


body = get_body(ISSUE)
(ROOT / f"spec_{ISSUE}_before.md").write_text(body, encoding="utf-8", newline="")
assert body.count(ANCHOR) == 1, ("ancrene", body.count(ANCHOR))
assert "portée arithmétique" not in body, "la regle est deja presente"
new = body.replace(ANCHOR, ANCHOR + ADDED)
(ROOT / f"spec_{ISSUE}_after.md").write_text(new, encoding="utf-8", newline="")
print(f"#{ISSUE} : 1 puce ajoutee | {len(body.encode())} -> {len(new.encode())} octets"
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
