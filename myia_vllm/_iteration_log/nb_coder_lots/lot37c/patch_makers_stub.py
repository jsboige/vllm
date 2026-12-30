"""patch_makers_stub.py <mk_lot36c.py> <mk_lot37c.py> : porter dans les generateurs de specs
des lots 36 et 37 la regle MESUREE sur la page SERRE-02 (#35741, trois refus du critique,
verdict `reject` du 30/12 01:46:14Z) :
  - un squelette de la source qui rend `None` donne un stub C# qui rend `null` (type nullable),
    jamais `0` ni une valeur inventee ;
  - la cellule markdown de l'exercice nomme `null`, jamais `None` ; les lignes imprimees
    restent celles de la source, mot pour mot ;
  - un produit intermediaire qui peut depasser `long.MaxValue` se calcule en `BigInteger`
    (exercice 3 de SERRE-02 : p = 16843, N = 3, produit de deux residus ~2,28e25).

Insertion APRES le rendu du generateur epingle (qui n'est jamais edite) : la puce est ajoutee
a la suite de la puce « Les exercices de la source deviennent des stubs compilables... » quand
elle existe dans le corps rendu. Chaque ancre doit exister EXACTEMENT une fois par fichier.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ANCHOR_LINE = "    body = B.render_body(spec, m, ctx)\n"
CONST_LINE = "PLACEHOLDERS = (\n"

CONSTS = '''STUB_ANCHOR = ("- Les exercices de la source deviennent des stubs compilables et exécutables sans "
               "erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et "
               "les indices écrits dans la source sont conservés.\\n")
STUB_RULE = (
    "- **Stub sans résultat, markdown et portée arithmétique (règle mesurée le 30/12 sur la page SERRE-02, "
    "trois refus du critique)** : une fonction de la source dont le squelette rend `None` donne un stub C# "
    "qui rend **`null`** — type nullable (`long?`, `BigInteger?`), jamais `0` ni une autre valeur inventée ; "
    "la cellule markdown de l'exercice nomme les cases vides du carnet C# (« `null` »), jamais `None` ; les "
    "**lignes imprimées** restent celles de la source, mot pour mot, y compris celles qui contiennent le mot "
    "`None` ; et tout produit intermédiaire qui peut dépasser `long.MaxValue` (9,22×10^18) — par exemple deux "
    "résidus modulo `p^N` quand `p^N` dépasse ≈ 3,04×10^9 — se calcule en `BigInteger` : un débordement "
    "`long` est silencieux et donne un résultat faux.\\n"
)
'''
REPLACE = ("    if STUB_ANCHOR in body:            # regle du 30/12 (SERRE-02) : stub `null`, markdown `null`, "
           "`BigInteger`\n"
           "        body = body.replace(STUB_ANCHOR, STUB_ANCHOR + STUB_RULE)\n")

for f in sys.argv[1:]:
    p = Path(f)
    t = p.read_text(encoding="utf-8")
    assert t.count(ANCHOR_LINE) == 1 and t.count(CONST_LINE) == 1, (f, t.count(ANCHOR_LINE), t.count(CONST_LINE))
    assert "STUB_ANCHOR" not in t, (f, "deja patche")
    t2 = t.replace(ANCHOR_LINE, ANCHOR_LINE + REPLACE).replace(CONST_LINE, CONSTS + CONST_LINE)
    p.write_text(t2, encoding="utf-8", newline="")
    compile(t2, f, "exec")          # le fichier doit rester du Python valide
    print(f"{p.name} : regle stub ajoutee, {len(t.encode())} -> {len(t2.encode())} octets, compile OK")
