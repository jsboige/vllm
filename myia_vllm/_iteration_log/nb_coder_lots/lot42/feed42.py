"""Alimente la file du tapis nb_coder avec le lot C# n°42 (issue #36382).

Usage : python -I feed42.py <tag> [<tag> ...]      (tags de targets42.json, ecrit par publish42 targets)
Ne fait rien si la ligne est deja presente (cle de dedup "#<issue>:<notebook>").
Meme forme de ligne que feed41.py (quatre grains partis au premier essai le 01/01).
"""
import io
import json
import pathlib
import sys

P = "D:/vllm/.tmp/nbcoder/feeder/pending.jsonl"
ISSUE = 36382
META = "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/Automata-04-MachinesDeTuring-CSharp.ipynb"
HERE = pathlib.Path(__file__).resolve().parent

tags = sys.argv[1:]
if not tags:
    raise SystemExit(__doc__)
rows = {r["tag"]: r for r in json.loads((HERE / "targets42.json").read_text(encoding="utf-8"))}
for t in tags:
    if t not in rows:
        raise SystemExit("tag absent de targets42.json : %s" % t)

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
for t in tags:
    nb, src = rows[t]["target"], rows[t]["source"]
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

print("lot %d : %d ligne(s) ecrite(s) dans %s" % (ISSUE, len(new), P))
for l in new:
    print("   #%s %s <- %s" % (l["issue"], l["notebook"], l["source_nb"]))
print("total lignes en file :", len([x for x in io.open(P, encoding="utf-8").read().splitlines() if x.strip()]))
