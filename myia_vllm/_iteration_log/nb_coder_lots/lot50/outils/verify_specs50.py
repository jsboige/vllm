"""verify_specs50.py — verifie la spec du lot 50 avec les fonctions du harnais epingle (lecture seule).

Trois lectures, dans l'ordre où un refus doit arriver :

1. `myia_vllm/scripts/testing/spec_declared_cells_check.py` (le controle generique) : le texte des
   lignes, puis la VRAIE porte rejouee sur un jumeau synthetique (cellules declarees vides ou a
   sortie propre), puis `stale_declared_rows` ;
2. `spec_row_kind` : chaque ligne tombe dans la famille attendue -- une cellule sans cote Rust ou a
   sortie propre est `invariants`, une duree est `duration` ;
3. le motif du pilote (`SPEC_DRAFT_TARGET_RE`) reconnait la ligne « Cible : `…` » une fois.

MESURE du 01/01 (17:50Z) : la version d'avant de cet outil attendait `non_comparable` pour les
cellules declarees sans cote Rust et donnait « la spec est lisible par le harnais » -- vrai et
inutile : reconnu n'est pas applique. « Non comparee » est un masque de colonne (autant de lignes
des deux cotes) ; une cellule vide restait comparee strictement et la porte demandait le texte de la
source. Le grain Geometry-03 parti a 17:46:01Z a lu cette spec-la.

Usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B verify_specs50.py
"""
import importlib.util
import re
import runpy
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
SPECS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot50/specs")
CHECK = Path("D:/vllm/myia_vllm/scripts/testing/spec_declared_cells_check.py")

# (fichier, genre attendu par cellule) -- aucun `non_comparable` : la spec n'a aucune colonne masquee.
LOT = [
    ("Geometry-03",
     {3: "invariants", 9: "invariants", 15: "duration", 24: "duration",
      20: "invariants", 27: "invariants"}),
]

ok = True
rc = runpy.run_path(str(CHECK))["main"]([str(SPECS / (nom + ".md")) for nom, _ in LOT]
                                        + ["--harness", str(HARNESS)])
if rc != 0:
    ok = False
    print("!! le controle generique refuse (code %d)" % rc)

spec_mod = importlib.util.spec_from_file_location("nb_coder_integrate", HARNESS / "nb_coder_integrate.py")
integ = importlib.util.module_from_spec(spec_mod)
sys.modules["nb_coder_integrate"] = integ
spec_mod.loader.exec_module(integ)
drv_src = (HARNESS / "nb_coder_driver.py").read_text(encoding="utf-8")
m = re.search(r"SPEC_DRAFT_TARGET_RE\s*=\s*re\.compile\(\s*(r?\"[^\"]*\")", drv_src, re.S)
lit = m.group(1)
rx = re.compile(lit[2:-1] if lit.startswith("r") else lit[1:-1], re.M)

for nom, attendu in LOT:
    body = (SPECS / (nom + ".md")).read_text(encoding="utf-8")
    rows = integ.parse_spec_tolerance_rows(body)
    print("=" * 90)
    print(nom, "|", len(body), "car. | ligne(s) « Cible : » reconnues :", rx.findall(body))
    if len(rx.findall(body)) != 1:
        ok = False
        print("  !! la ligne « Cible : » n'est pas reconnue (ou reconnue plusieurs fois)")
    if not rows:
        ok = False
        print("  !! aucune ligne de tolerance lue")
    vus = set()
    for cell, rl in sorted(rows.items()):
        for r in rl:
            kind = integ.spec_row_kind(r)
            vus.add(cell)
            bon = attendu.get(cell) == kind
            ok = ok and bon
            print("  cellule %-3d kind=%-12s %s | quantite=%s"
                  % (cell, kind, "OK" if bon else "!! attendu %s" % attendu.get(cell), r["quantity"][:60]))
    manques = sorted(set(attendu) - vus)
    if manques:
        ok = False
        print("  !! cellules sans ligne lue :", manques)
print("\nVERDICT :", "aucun refus, chaque ligne tombe dans sa famille" if ok else "PROBLEME")
sys.exit(0 if ok else 1)
