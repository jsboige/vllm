"""amend_specs37.py [--apply] : deux corrections MESUREES dans les specs des feuilles a figure.

Cause mesuree : le grain #35745 (SERRE-26, lot n°36) a ete REJETE par le critique (verdict
`reject`, 30/12 01:15Z, modele servi : MiniMax-M3.1-Flash, 4e repli) sur deux constats majeurs :
  1. « meme echelle » n'etait pas defini — le jumeau avait impose un cadre arrondi a la main
     (vertical 0 ; 0,25) la ou matplotlib prend par defaut [0,096667 ; 0,170000] ;
  2. des valeurs tracees et imprimees n'etaient verifiees par `Exige` que pour deux d'entre
     elles, avec une tolerance (3e-5) trente fois l'unite du dernier chiffre imprime (1e-6).
Regle d'echelle, mesuree sur ce siege le 30/12 avec matplotlib 3.11.0 (`xmargin = ymargin = 0.05`,
sonde `mpl_limits.py`) :
  - axe lineaire : 5 % de l'etendue des valeurs tracees de part et d'autre ;
  - axe logarithmique : 5 % de l'etendue de leurs logarithmes (en decades) de part et d'autre ;
  - histogramme en densite : la limite basse reste 0 (bords collants des barres).
Deux exemples releves : des points de 10 a 100000 en echelle log -> [6,3096 ; 158489,32] ; des
valeurs de 0,1 a 1/6 -> [0,096667 ; 0,170000].

Le script remplace DEUX phrases, chacune exactement une fois dans chaque corps ; il ne touche
que les specs des feuilles a figure (SERRE-26 rejete et les quatre pages a figure du lot n°37).
Sans --apply : essai a sec.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
APPLY = "--apply" in sys.argv
ROOT = Path("D:/vllm/.tmp/lot37c_pub_0100")
REPO = "repos/jsboige/CoursIA"

OLD_A = ("mêmes données, mêmes libellés, mêmes axes, même échelle, même légende, mêmes titres "
         "que la source. ")
NEW_A = ("mêmes données, mêmes libellés, mêmes axes, même légende, mêmes titres que la source. "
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
         "figure : un cadre arrondi à la main (« de 0 à 0,25 ») n'est pas la même échelle. ")

OLD_B = ("Les valeurs que la figure trace sont CALCULÉES par la cellule et imprimées (et vérifiées "
         "par `Exige`), jamais recopiées :")
NEW_B = ("Les valeurs que la figure trace sont CALCULÉES par la cellule et imprimées, et **chacune "
         "d'elles est vérifiée par `Exige`** — à une unité de son dernier chiffre imprimé, jamais "
         "plus lâche (une tolérance dix fois plus large est un rejet) — par une seconde voie de "
         "calcul (recomptage direct, formule fermée) ou par une identité que la source établit ; "
         "une valeur imprimée sans contrôle est un rejet ; jamais recopiées :")

# feuilles a figure : lot 36 (#35745, rejete, a remettre en file) et lot 37 (4 pages a figure)
ISSUES = {
    35745: "SERRE-26-trois-carres-legendre-CSharp.ipynb",
    35752: "SERRE-07-zeros-fonctions-l-gaps-gue-CSharp.ipynb",
    35753: "SERRE-16-fonctions-l-dirichlet-progression-premiers-CSharp.ipynb",
    35754: "SERRE-27-pell-fermat-CSharp.ipynb",
    35755: "SERRE-30-fonction-partition-nombres-pentagonaux-CSharp.ipynb",
}


def get_body(n):
    r = subprocess.run(["gh", "api", "-X", "GET", f"{REPO}/issues/{n}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"GET {n}: {r.stderr[:300]}")
    return json.loads(r.stdout)["body"].replace("\r\n", "\n")


for n, cible in ISSUES.items():
    body = get_body(n)
    (ROOT / f"spec_{n}_before.md").write_text(body, encoding="utf-8", newline="")
    ca, cb = body.count(OLD_A), body.count(OLD_B)
    assert ca == 1 and cb == 1, (n, cible, "occurrences", ca, cb)
    new = body.replace(OLD_A, NEW_A).replace(OLD_B, NEW_B)
    (ROOT / f"spec_{n}_after.md").write_text(new, encoding="utf-8", newline="")
    print(f"#{n} {cible[:34]:34} : 2 corrections | {len(body.encode())} -> {len(new.encode())} octets"
          + ("" if APPLY else "  (essai a sec)"))
    if APPLY:
        p = ROOT / f"_spec_{n}.json"
        p.write_text(json.dumps({"body": new}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["gh", "api", "-X", "PATCH", f"{REPO}/issues/{n}", "--input", str(p),
                            "--jq", "{number,html_url}"], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise SystemExit(f"PATCH {n}: {r.stderr[:300]}")
        back = get_body(n)
        assert back == new, (n, "corps relu different", len(back), len(new))
        print(f"#{n} : PATCH relu, corps identique au corps envoye, {time.strftime('%H:%M:%SZ', time.gmtime())}")
