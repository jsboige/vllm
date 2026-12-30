"""patch_makers_rules5_6.py : portent les deux regles mesurees le 30/12 sur les feuilles
SERRE-07 (#35752) et SERRE-30 (#35755) dans les deux makeurs de lots C# (lot 36, lot 37),
a cote de la regle des stubs (STUB_RULE, 30/12) :

  regle 5  format scientifique  : le format "E" de .NET ecrit l'exposant sur trois chiffres
           (`1.7E-009`), Python sur deux au moins en minuscule (`1.7e-09`) -> le jumeau
           reecrit l'exposant lui-meme (mesure 30/12 02:47Z, pwsh 7.6.11 / .NET 10, Python 3.14.3) ;
  regle 6  aucune constante recopiee de la sortie du jumeau Python : ni comparaison, ni
           `Exige`, ni valeur par defaut ; seconde voie calculee ou propriete mathematique
           (verdict du critique 30/12 02:33:37Z).

Chaque makeur : sauvegarde `.bak-rules5-6`, puis (a) les deux constantes inserees avant
`PLACEHOLDERS = (`, (b) l'insertion `STUB_ANCHOR + STUB_RULE` devenue
`STUB_ANCHOR + STUB_RULE + FORMAT_RULE + CONSTANT_RULE`. Idempotent : refuse si deja applique.
"""
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LOTS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots")
MAKERS = [LOTS / "lot36c" / "mk_lot36c.py", LOTS / "lot37c" / "mk_lot37c.py"]
SCRATCH = Path("D:/vllm/.tmp/cyc30a/makers_bak_rules5_6")

OLD_LINE = "        body = body.replace(STUB_ANCHOR, STUB_ANCHOR + STUB_RULE)\n"
NEW_LINE = ("        body = body.replace(STUB_ANCHOR, STUB_ANCHOR + STUB_RULE\n"
            "                                 + FORMAT_RULE + CONSTANT_RULE)      # regles 5 et 6 du 30/12\n")
ANCHOR_DEF = "PLACEHOLDERS = (\n"

BLOCK = r'''FORMAT_RULE = (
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
'''

SCRATCH.mkdir(parents=True, exist_ok=True)
for mk in MAKERS:
    raw = mk.read_bytes()
    src = raw.decode("utf-8")                    # no newline translation: the file's EOLs are kept
    crlf = "\r\n" in src
    eol = "\r\n" if crlf else "\n"
    if "FORMAT_RULE" in src or "CONSTANT_RULE" in src:
        print(f"{mk.name} : deja applique, rien fait")
        continue
    old_line, new_line, anchor_def, block = (OLD_LINE, NEW_LINE, ANCHOR_DEF, BLOCK)
    if crlf:
        old_line, new_line, anchor_def, block = (OLD_LINE.replace("\n", "\r\n"),
                                                 NEW_LINE.replace("\n", "\r\n"),
                                                 ANCHOR_DEF.replace("\n", "\r\n"),
                                                 BLOCK.replace("\n", "\r\n"))
    assert src.count(old_line) == 1, (mk.name, "ligne d'insertion", src.count(old_line))
    assert src.count(anchor_def) == 1, (mk.name, "PLACEHOLDERS", src.count(anchor_def))
    bak = SCRATCH / (mk.name + ".bak-rules5-6")
    shutil.copy2(mk, bak)
    assert bak.read_bytes() == raw
    new = src.replace(anchor_def, block + anchor_def).replace(old_line, new_line)
    mk.write_bytes(new.encode("utf-8"))
    back = mk.read_bytes().decode("utf-8")
    assert back == new
    print(f"{mk.name} : +{len(new) - len(src)} caracteres, 2 constantes, 1 ligne d'insertion, "
          f"EOL={'CRLF' if crlf else 'LF'} ({time.strftime('%H:%M:%SZ', time.gmtime())})")
