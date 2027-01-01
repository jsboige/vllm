"""feed_resharp_retry1.py — remet en file Resharp-01 (lot 36437) apres le refus du critique
(run 9f2a4bd3, tour 0 a 09:26:30Z, findings dans critique/resharp01_r1.md) : trois constats
major (cellules 1, 3, 5 : le bras Err de Regex::new ecrit assert!(false, ...), interdit par
« aucun assert! ») et un minor (cellule 9 : commentaire renvoyer True -> true). Spec patchee
(commentaire 8277607406, version 2 : valeur neutre Option<Regex> + if let Some, modele ecrit
dans la spec). Le grain en etat porte retry 0 -> ligne avec "retry": 1.

usage : python feed_resharp_retry1.py [--dry]
"""
import importlib.util, json, os, sys, tempfile, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
LOT = 36437
META = "MyIA.AI.Notebooks/GameTheory/GameTheory-15-CooperativeGames-Rust.ipynb"
CIBLE = "MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb"
SOURCE = "MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Python.ipynb"
ligne = {"issue": LOT, "meta_from": META, "claim": True, "max_stage": 5, "hold_pr": True,
         "repair_rounds": 3, "timeout": 5400, "claim_late": True,
         "notebook": CIBLE, "source_nb": SOURCE, "retry": 1}
l = json.dumps(ligne, ensure_ascii=False)

# --- validation par le chargeur du scheduler vivant ------------------------------------------------
spec = importlib.util.spec_from_file_location("nb_coder_scheduler", HARNESS / "nb_coder_scheduler.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["nb_coder_scheduler"] = mod
spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "queue.jsonl"
    p.write_text(l + "\n", encoding="utf-8", newline="")
    items, digest = mod.load_queue(p)
print("chargeur du scheduler : %d ligne(s) acceptee(s), sha256=%s" % (len(items), digest[:12]))

# --- anti-doublon : pending + journal du feeder ---------------------------------------------------
existant = PENDING.read_text(encoding="utf-8-sig").splitlines() if PENDING.exists() else []
if any(x.strip() and json.loads(x).get("notebook") == CIBLE for x in existant if x.strip()):
    print("deja en attente : %s" % CIBLE)
    raise SystemExit(0)
log = Path("D:/vllm/.tmp/nbcoder/feeder/feeder.log").read_text(encoding="utf-8", errors="replace")
print("journal : lignes mentionnant 36437 :", log.count("36437"))
if "--dry" in sys.argv:
    print("DRY : ligne a deposer :")
    print("   " + l)
    raise SystemExit(0)
with open(PENDING, "a", encoding="utf-8", newline="\n") as fh:
    fh.write(l + "\n")
print("depose dans %s a %s" % (PENDING, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
print("   " + l)
