"""verify_specs_inv.py -- MESURE, en lecture seule, de ce que la porte « rust-conformance » du
harnais epingle fait de la ligne de tolerance de chaque spec corrigee (fix_rows.py).

Pour chaque spec : un jumeau Rust SYNTHETIQUE est ecrit sous .tmp (le carnet Python a
« origin/main », lu par « git show » sans ecrire dans D:/CoursIA), identique a la source sauf les
cellules qui portent une ligne de tolerance : sortie VIDE quand la ligne dit « sortie vide », une
ligne propre du jumeau sinon. La porte est rejouee deux fois : avec l'ancienne spec (sauvegarde
specs_before_rowfix_*) et avec la nouvelle. Attendu : ancienne = une divergence par cellule
declares (« la cellule Rust n'imprime rien » ou un ecart de texte) ; nouvelle = 0 divergence sur
ces cellules (cote Rust declare absent par contrat).

Interpreteur : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B
"""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
LOTS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots")
KEEP = sorted(Path("D:/vllm/.tmp/cyc0730").glob("specs_before_rowfix_*"))[-1]
OUT = Path("D:/vllm/.tmp/cyc0730/synth")
OUT.mkdir(parents=True, exist_ok=True)
only = [a for a in sys.argv[1:] if not a.startswith("--")]

sys.path.insert(0, str(HARNESS))
spec_mod = importlib.util.spec_from_file_location("nb_coder_integrate", HARNESS / "nb_coder_integrate.py")
mod = importlib.util.module_from_spec(spec_mod)
sys.modules["nb_coder_integrate"] = mod
spec_mod.loader.exec_module(mod)

OWN = "ligne propre du jumeau Rust : contrat a invariants, sortie non comparee au committe"


def gate(spec: str, py: Path, rs: Path, ref: str):
    divs = mod.conformance_divergences(py, rs, spec_body=spec, spec_ref=ref)
    return divs


total_old = total_new = 0
bad = 0
names = sorted(p for p in LOTS.glob("lot4[789]/specs/*.md")) + sorted(LOTS.glob("lot50/specs/*.md"))
for new_path in names:
    if only and new_path.stem not in only:
        continue
    old_path = KEEP / new_path.parent.parent.name / new_path.name
    new_spec = new_path.read_text(encoding="utf-8")
    m = re.search(r"^- Source Python : `([^`]+)`", new_spec, re.M)
    if not m or not old_path.exists():
        print(f"-- {new_path.parent.parent.name}/{new_path.stem} : sans ligne de tolerance corrigee, non teste")
        continue
    py_rel = m.group(1)
    raw = subprocess.run(["git", "-C", "D:/CoursIA", "show", f"origin/main:{py_rel}"],
                         capture_output=True).stdout
    py_path = OUT / f"{new_path.stem}_py.ipynb"
    rs_path = OUT / f"{new_path.stem}_rs.ipynb"
    py_path.write_bytes(raw)
    nb = json.loads(raw.decode("utf-8"))
    rows = mod.parse_spec_tolerance_rows(new_spec)
    declared = {i: mod.spec_row_kind({"rows": r}) for i, r in sorted(rows.items())}
    for i, kind in declared.items():
        if kind != "invariants":
            continue
        cell = nb["cells"][i]
        silent = all("sortie vide" in (r.get("compare") or "") for r in rows[i])
        cell["outputs"] = [] if silent else [{
            "name": "stdout", "output_type": "stream", "text": [OWN + "\n"]}]
        cell["execution_count"] = None if silent else 1
    rs_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    old_spec = old_path.read_text(encoding="utf-8")
    d_old = gate(old_spec, py_path, rs_path, "ancienne")
    d_new = gate(new_spec, py_path, rs_path, "nouvelle")
    old_rows = mod.parse_spec_tolerance_rows(old_spec)
    old_kinds = {i: mod.spec_row_kind({"rows": r}) for i, r in sorted(old_rows.items())}
    on_declared_old = [d for d in d_old if d.get("cell") in declared]
    on_declared_new = [d for d in d_new if d.get("cell") in declared]
    stale = mod.stale_declared_rows(new_spec, py_path)
    total_old += len(on_declared_old)
    total_new += len(on_declared_new)
    ok = (len(on_declared_old) >= 1 and not on_declared_new and not stale
          and all(k == "invariants" for k in declared.values()))
    bad += 0 if ok else 1
    print(f"{'OK ' if ok else 'KO '}{new_path.parent.parent.name}/{new_path.stem} | cellules declarees {declared}"
          f" | ancienne {old_kinds} : {len(on_declared_old)} divergence(s) sur ces cellules"
          f" | nouvelle : {len(on_declared_new)} | autres divergences (synthetique) : {len(d_new) - len(on_declared_new)}"
          f" | lignes perimees : {len(stale)}")
    for d in on_declared_old[:2]:
        print("      ancienne :", d.get("id"), "|", (d.get("text") or "").replace("\n", " ⏎ ")[:150])
    for d in on_declared_new[:3]:
        print("      NOUVELLE :", d.get("id"), "|", (d.get("text") or "").replace("\n", " ⏎ ")[:300])
    for s in stale[:3]:
        print("      perimee  :", s[:200])
print(f"TOTAL divergences sur les cellules declarees : ancienne {total_old}, nouvelle {total_new} | specs en ecart : {bad}")
sys.exit(1 if bad or total_new else 0)
