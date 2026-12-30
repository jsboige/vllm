"""patch_makers.py : porter les deux corrections MESUREES (amend_specs37.py) dans les generateurs
de specs des lots 36 et 37, pour que les lots ulterieurs naissent avec les regles justes.

(a) « meme echelle » -> la regle des limites de cadre de matplotlib (mesuree le 30/12, mpl_limits.py) ;
(b) valeurs tracees : chacune verifiee par `Exige`, a une unite du dernier chiffre imprime.
Chaque cible doit etre trouvee EXACTEMENT une fois par fichier.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

OLD_A = '"même échelle, même légende, mêmes titres que la source. "'
NEW_A = (
    '"même légende, mêmes titres que la source. "\n{i}'
    '"**ÉCHELLE (règle mesurée le 30/12 sur le siège, `matplotlib` 3.11.0)** : même type "\n{i}'
    '"d\'échelle que la source — linéaire ou logarithmique — et des **limites de cadre "\n{i}'
    '"calculées comme `matplotlib` les prend par défaut** (`axes.xmargin` et `axes.ymargin` "\n{i}'
    '"valent `0.05`) : sur un axe linéaire, 5 % de l\'étendue des valeurs tracées de part et "\n{i}'
    '"d\'autre ; sur un axe logarithmique, 5 % de l\'étendue de leurs logarithmes (en décades) "\n{i}'
    '"de part et d\'autre ; sur l\'histogramme en densité, la limite basse reste `0`. Deux "\n{i}'
    '"exemples relevés sur ce siège : des points de `10` à `100000` en échelle logarithmique "\n{i}'
    '"ont pour cadre `[6,3096 ; 158489,32]`, pas `[10 ; 100000]` ; des valeurs de `0,1` à "\n{i}'
    '"`1/6` ont pour cadre vertical `[0,096667 ; 0,170000]`. Le jumeau calcule ses quatre "\n{i}'
    '"limites par cette règle — les hauteurs des `vlines`, des barres et des courbes y "\n{i}'
    '"comptent comme des données tracées — et les **imprime en clair** dans la cellule de "\n{i}'
    '"figure : un cadre arrondi à la main (« de 0 à 0,25 ») n\'est pas la même échelle. "'
)
OLD_B = 'imprimées (et vérifiées par `Exige`), "'
NEW_B = (
    'imprimées, et **chacune d\'elles est vérifiée par `Exige`** — à une unité de son dernier chiffre '
    'imprimé, jamais plus lâche (une tolérance dix fois plus large est un rejet) — par une seconde voie '
    'de calcul (recomptage direct, formule fermée) ou par une identité que la source établit ; une '
    'valeur imprimée sans contrôle est un rejet ; "'
)

for f in sys.argv[1:]:
    p = Path(f)
    t = p.read_text(encoding="utf-8")
    assert t.count(OLD_A) == 1 and t.count(OLD_B) == 1, (f, t.count(OLD_A), t.count(OLD_B))
    line = next(l for l in t.split("\n") if OLD_A in l)
    indent = line[: len(line) - len(line.lstrip())]
    t2 = t.replace(OLD_A, NEW_A.replace("{i}", indent)).replace(OLD_B, NEW_B)
    p.write_text(t2, encoding="utf-8", newline="")
    compile(t2, f, "exec")          # le fichier doit rester du Python valide
    print(f"{p.name} : 2 corrections, {len(t.encode())} -> {len(t2.encode())} octets, compile OK")
