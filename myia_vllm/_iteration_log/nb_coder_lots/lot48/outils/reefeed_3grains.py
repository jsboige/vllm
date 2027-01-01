"""reefeed_3grains.py — re-offre les trois grains refusés, avec la spec qui va avec.

Trois grains, trois causes, trois reponses :

* NLP-10 (lot 48, issue 36499) : premiere tentative, `verify-reject` a 16:25:44Z. La
  spec publiee (comment 8285130885) ne portait pas les deux rectifications exigees
  (la prose `sklearn`, l'indice de l'exercice 2 en Rust) : la spec amdee est publiee
  (comment 8285596275, 16:29:48Z) et le grain est re-offert avec `retry: 1`.
* Echelles-01 (lot 47, issue 36458) : `verify-reject` a 16:13Z. Le grain est parti a
  15:16:42Z, AVANT la republication de sa spec (comment 8285120356, 16:07:06Z) : il a
  lu l'ancienne. Re-offert avec `retry: 2`.
* RAG-04b (lot 47, issue 36458) : `verify-reject` a 16:09Z. Parti a 15:20:54Z, avant la
  republication de sa spec (comment 8285125170, 16:07:21Z) : il a lu l'ancienne. Re-
  offert avec `retry: 2`.

Un seul point d'entree : le pending du feeder. Validation par le chargeur du scheduler
vivant, puis par le controle de ligne du feeder, avant deposition.

Usage : reefeed_3grains.py [--dry]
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

CIBLES = [
    # (issue, cible, source, retry)
    (36499,
     "MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb",
     "MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Python.ipynb",
     1),
    (36458,
     "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Rust.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Python.ipynb",
     2),
    (36458,
     "MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04b-Tokenisateurs-Compares-Rust.ipynb",
     "MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04b-Tokenisateurs-Compares-Python.ipynb",
     2),
]

lignes = []
for issue, cible, source, retry in CIBLES:
    lignes.append(json.dumps({"issue": issue, "claim": True, "max_stage": 5,
                              "hold_pr": True, "repair_rounds": 3, "timeout": 5400,
                              "claim_late": True, "notebook": cible, "source_nb": source,
                              "meta_from": META, "retry": retry}, ensure_ascii=False))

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
        deja.add((d.get("issue"), d.get("notebook")))
nouvelles = [c for c in CIBLES if (c[0], c[1]) not in deja]
print("deja en attente :", len(CIBLES) - len(nouvelles), "| a deposer :", len(nouvelles))
if "--dry" in sys.argv:
    for l in lignes:
        print("DRY :", l)
    raise SystemExit(0)
if not nouvelles:
    print("rien a deposer")
    raise SystemExit(0)
with PENDING.open("a", encoding="utf-8", newline="") as f:
    for issue, cible, source, retry in nouvelles:
        f.write(json.dumps({"issue": issue, "claim": True, "max_stage": 5,
                            "hold_pr": True, "repair_rounds": 3, "timeout": 5400,
                            "claim_late": True, "notebook": cible, "source_nb": source,
                            "meta_from": META, "retry": retry}, ensure_ascii=False) + "\n")
print("depose :", len(nouvelles), "ligne(s) dans", PENDING)
