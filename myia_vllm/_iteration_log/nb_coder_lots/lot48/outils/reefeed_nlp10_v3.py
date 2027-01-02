"""reefeed_nlp10_v3.py — re-offre du grain NLP-10 apres la republication de sa spec (02/01).

Ordre respecte : la spec v3 (commentaire 8296995172, 02:38:57Z) est PUBLIEE avant
cette re-offre. Le grain lit la derniere spec de sa cible ; un grain parti avant
la publication lit l'ancienne (mesure du lot 47, 01/01).

Cause de la re-offre : la revue du coordinateur (01/01 01:33Z) — le temoin de la
cellule 12 doit etre une vraie bibliotheque (`linfa-bayes` 0.9.0, `MultinomialNb`),
pas une reimplantation Rust qui se compare a elle-meme. La spec v3 le dit, avec
l'API, les dependances, le meme split, le meme vocabulaire et la meme tokenisation.

Compteur : generations 0 (premiere), 1 (16:31:08Z), 2 (17:05Z) -> 3.

Usage : reefeed_nlp10_v3.py [--dry]
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
META = "MyIA.AI.Notebooks/GenAI/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb"
RUST = "MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb"
PY = "MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Python.ipynb"

ISSUE = 36499
RETRY = 3


def ligne(issue, cible, source, retry):
    return json.dumps({"issue": issue, "claim": True, "max_stage": 5,
                       "hold_pr": True, "repair_rounds": 3, "timeout": 5400,
                       "claim_late": True, "notebook": cible, "source_nb": source,
                       "meta_from": META, "retry": retry}, ensure_ascii=False)


lignes = [ligne(ISSUE, RUST, PY, RETRY)]

spec = importlib.util.spec_from_file_location("nb_coder_scheduler", HARNESS / "nb_coder_scheduler.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["nb_coder_scheduler"] = mod
spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "queue.jsonl"
    p.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="")
    items, digest = mod.load_queue(p)
print("chargeur du scheduler : %d/%d ligne(s) acceptee(s), sha256=%s"
      % (len(items), len(lignes), digest[:12]))

try:
    spec2 = importlib.util.spec_from_file_location("nb_coder_feeder", HARNESS / "nb_coder_feeder.py")
    fed = importlib.util.module_from_spec(spec2)
    sys.modules["nb_coder_feeder"] = fed
    spec2.loader.exec_module(fed)
    for it in items:
        print("  line_defect ->", fed.line_defect(it) or "OK")
except Exception as e:  # noqa: BLE001
    print("line_defect indisponible :", e)

deja = set()
if PENDING.exists():
    for l in PENDING.read_text(encoding="utf-8-sig").splitlines():
        l = l.strip()
        if not l:
            continue
        try:
            d = json.loads(l)
        except Exception:  # noqa: BLE001
            continue
        deja.add((d.get("issue"), d.get("notebook"), d.get("retry")))
nouvelles = [c for c in [(ISSUE, RUST, PY, RETRY)] if (c[0], c[1], c[3]) not in deja]
print("deja en attente (issue, notebook, retry) :", len(deja), "| a deposer :", len(nouvelles))
if "--dry" in sys.argv:
    for l in lignes:
        print("DRY :", l)
    raise SystemExit(0)
if not nouvelles:
    print("rien a deposer")
    raise SystemExit(0)
with PENDING.open("a", encoding="utf-8", newline="") as f:
    for c in nouvelles:
        f.write(ligne(*c) + "\n")
print("depose :", len(nouvelles), "ligne(s) dans", PENDING)
