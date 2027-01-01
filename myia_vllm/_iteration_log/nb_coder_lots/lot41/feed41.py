"""Alimente la file du tapis nb_coder avec le lot C# n°41 (issue #36371).

Usage : python -I feed41.py wave1|wave2
Ne fait rien si la ligne est deja presente (cle de dedup "#<issue>:<notebook>").
"""
import io
import json
import sys

P = "D:/vllm/.tmp/nbcoder/feeder/pending.jsonl"
ISSUE = 36371
META = "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/Automata-04-MachinesDeTuring-CSharp.ipynb"

WAVES = {
    # LANGLANDS-09 a ete retire du lot (revendique par myia-po-2025:roo-extensions,
    # lot #35932 : spec + [CLAIMED] du 30-31/12).
    "wave1": [
        ("MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb",
         "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-Python.ipynb"),
        ("MyIA.AI.Notebooks/GenAI/Video/02-Advanced/Video-02-6-Video-Architecture-Licensing-CSharp.ipynb",
         "MyIA.AI.Notebooks/GenAI/Video/02-Advanced/Video-02-6-Video-Architecture-Licensing-Python.ipynb"),
    ],
    "wave2": [
        ("MyIA.AI.Notebooks/QuantConnect/Python/QC-Py-Cloud-09-OptionWheel-CSharp.ipynb",
         "MyIA.AI.Notebooks/QuantConnect/Python/QC-Py-Cloud-09-OptionWheel-Python.ipynb"),
        ("MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb",
         "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb"),
    ],
}

wave = sys.argv[1] if len(sys.argv) > 1 else "wave1"
if wave not in WAVES:
    raise SystemExit("vague inconnue: %s (attendu: wave1|wave2)" % wave)

existing = set()
try:
    with io.open(P, encoding="utf-8") as fh:
        for raw in fh:
            raw = raw.strip()
            if not raw:
                continue
            d = json.loads(raw)
            existing.add((d.get("issue"), d.get("notebook")))
except FileNotFoundError:
    pass

new = []
for nb, src in WAVES[wave]:
    if (ISSUE, nb) in existing:
        print("deja en file, ignore :", nb)
        continue
    new.append({"issue": ISSUE, "notebook": nb, "source_nb": src, "meta_from": META,
                "claim": True, "max_stage": 5, "hold_pr": True, "repair_rounds": 3,
                "timeout": 5400, "claim_late": True})

if new:
    with io.open(P, "a", encoding="utf-8", newline="\n") as fh:
        for l in new:
            fh.write(json.dumps(l, ensure_ascii=False) + "\n")

print("vague %s : %d ligne(s) ecrite(s) dans %s" % (wave, len(new), P))
for l in new:
    print("   #%s %s <- %s" % (l["issue"], l["notebook"], l["source_nb"]))
print("total lignes en file :", len([x for x in io.open(P, encoding='utf-8').read().splitlines() if x.strip()]))
