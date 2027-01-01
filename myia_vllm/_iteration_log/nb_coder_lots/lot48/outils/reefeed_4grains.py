"""reefeed_4grains.py — re-offre les quatre grains du lot 48 etablis a 17:05Z.

Quatre grains, quatre causes, quatre reponses. Ordre respecte pour chacun :
**la spec republiee d'abord, la re-offre ensuite** (le grain lit la derniere spec
de sa cible ; un grain parti avant la republication lit l'ancienne — mesure du
lot 47, 01/01).

* GROTH-09 (issue 36499) : parti a 16:06:55Z, soit **49 s avant** la republication de
  sa spec (16:07:44Z) — il a lu l'ancienne ; puis il est mort pendant la coupure prod
  (fenetre d'essai `--block-size 32`, 16:48:35Z-16:57:26Z) : aucun verify. Spec
  republiee avec la regle de silence (comment 8286255187, 17:04:04Z), re-offre avec
  `retry: 1`.
* GROTH-10 (issue 36499) : `verify-reject` a 16:48:34Z — la cause est la REGLE, pas
  la coupure : les cellules 2, 4, 24 (silencieuses par tolerance) imprimaient
  « lac : present », « archive : presente », les quatre declarations, les 25
  declarations et « 25 declarations lues sur disque, 0 introuvable(s) ». Spec
  republiee avec la regle de silence imperative (comment 8286255923, 17:04:06Z),
  re-offre avec `retry: 1`.
* GROTH-12 (issue 36499) : `verify-reject` a 16:44:35Z — meme cause, plus deux
  constats de prose (cellule 0 : la lecture sur disque pretendue ; cellule 1 : la note
  ne cite ni le nombre de fichiers, ni le nombre de lignes, ni l'empreinte). Spec
  republiee (comment 8286256660, 17:04:09Z), re-offre avec `retry: 1`.
* NLP-10 (issue 36499) : refus de forme a 16:25:44Z, spec republiee a 16:29:48Z,
  re-offre a 16:31:08Z ; le grain est parti a 16:55:26Z — **pendant la variante** de la
  fenetre prod — et a ete `deferred` a la fermeture de la variante. Sa spec est la
  bonne (republiee avant son depart) : re-offre avec `retry: 2`, sans republier.

Un seul point d'entree : le pending du feeder. Validation par le chargeur du scheduler
vivant, puis par le controle de ligne du feeder, avant deposition.

Usage : refeed_4grains.py [--dry]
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
D = "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/"

CIBLES = [
    (36499, D + "GROTH-09-Sites-Topologies-Rust.ipynb",
     D + "GROTH-09-Sites-Topologies-Python.ipynb", 1),
    (36499, D + "GROTH-10-SheavesOnSpaces-Rust.ipynb",
     D + "GROTH-10-SheavesOnSpaces-Python.ipynb", 1),
    (36499, D + "GROTH-12-CohomologieDesFaisceaux-Rust.ipynb",
     D + "GROTH-12-CohomologieDesFaisceaux-Python.ipynb", 1),
    (36499, "MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb",
     "MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Python.ipynb", 2),
]


def ligne(issue, cible, source, retry):
    return json.dumps({"issue": issue, "claim": True, "max_stage": 5,
                       "hold_pr": True, "repair_rounds": 3, "timeout": 5400,
                       "claim_late": True, "notebook": cible, "source_nb": source,
                       "meta_from": META, "retry": retry}, ensure_ascii=False)


lignes = [ligne(*c) for c in CIBLES]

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
    for c in nouvelles:
        f.write(ligne(*c) + "\n")
print("depose :", len(nouvelles), "ligne(s) dans", PENDING)
