"""verify_specs51.py — verifie les cinq specs du lot 51 avec les fonctions du harnais epingle (lecture seule).

1. `myia_vllm/scripts/testing/spec_declared_cells_check.py` : texte des lignes, porte rejouee sur un
   jumeau synthetique, `stale_declared_rows` ;
2. `spec_row_kind` : chaque ligne tombe dans la famille attendue (`invariants` pour une cellule
   declaree par contrat, `strict` sinon) ;
3. le motif du pilote (`SPEC_DRAFT_TARGET_RE`) reconnait la ligne « Cible : `…` » une fois.

Usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B verify_specs51.py
"""
import importlib.util
import re
import runpy
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
SPECS = Path("D:/vllm/.tmp/cyc0730/lots/specs51")
CHECK = Path("D:/vllm/myia_vllm/scripts/testing/spec_declared_cells_check.py")

INV = "invariants"
LOT = [
    ("Fallacy-01-taxonomy-intro-Python.ipynb.md", {5: INV, 7: INV, 10: INV, 14: INV}),
    ("Fallacy-03-taxonomy-coverage-gap-Python.ipynb.md", {2: INV, 4: INV, 6: INV, 8: INV, 13: INV, 15: INV}),
    ("Lean-38-Capstone-Geometry-Lean-Python.ipynb.md", {6: INV, 9: INV, 12: INV, 15: INV}),
    ("Geometry-05-Pont-Formel-Python.ipynb.md", {3: INV, 6: INV, 9: INV, 12: INV, 15: INV, 17: INV, 20: INV}),
    ("GOL-06-Translateur-Life-Python.ipynb.md", {2: INV, 4: INV, 7: INV, 9: INV, 12: INV}),
]

ok = True
rc = runpy.run_path(str(CHECK))["main"]([str(SPECS / nom) for nom, _ in LOT] + ["--harness", str(HARNESS)])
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
    body = (SPECS / nom).read_text(encoding="utf-8")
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
