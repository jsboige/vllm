"""resume_infer07b.py [--dry] -- remet en file, par « verify_from », le grain Infer-07b du lot 47
(issue 36458) : construit, approuve par le critique (16:34:53Z), porte verte, et perdu a l'etape 5
sur « late-claim-refused:refused-claim-post-failed » (reservation tardive refusee par le garde sur
un chemin perime de la reservation du lot ; reservation corrigee a 17:37:40Z).

Lu dans le pilote epingle (nb_coder_driver.py l.14646-14651) : « a late-claim refusal is resumable
… the build was approved and only the reservation failed ». La ligne ne porte ni source_nb ni
meta_from (un grain repris lit son mode de creation dans la trace) ; « retry » passe de 1 a 2.
Validation par le chargeur du scheduler vivant, puis par le controle de ligne du feeder, avant tout
depot dans l'unique point d'entree.
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
RUN = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/runs/issue-36458-f1e40554")
BACKUP = Path("D:/vllm/.tmp/cyc0730/infer07b_approved_1634Z")
NB = "MyIA.AI.Notebooks/Probas/Infer/Infer-07b-TrueSkill-Formules-Fermees-Rust.ipynb"

LIGNE = {"issue": 36458, "claim": True, "max_stage": 5, "hold_pr": True, "repair_rounds": 3,
         "timeout": 5400, "claim_late": True, "notebook": NB,
         "verify_from": (RUN / "issue-36458.json").as_posix(), "retry": 2}
ligne = json.dumps(LIGNE, ensure_ascii=False)

# 1. sauvegarde hors du dossier du run (un run suivant peut ecraser le carnet construit)
import hashlib
BACKUP.mkdir(parents=True, exist_ok=True)
manifest = []
for name in ("nb_36458_built.ipynb", "issue-36458.json", "verify-36458.json"):
    src = RUN / name
    dst = BACKUP / name
    if not dst.exists():
        shutil.copy2(src, dst)
    h = hashlib.sha256(dst.read_bytes()).hexdigest()
    manifest.append("%s  %s  %d octets" % (h, name, dst.stat().st_size))
(BACKUP / "MANIFEST.sha256").write_text("\n".join(manifest) + "\n", encoding="utf-8", newline="\n")
print("sauvegarde :", BACKUP)
for m in manifest:
    print("   ", m)

# 2. validation par le chargeur du scheduler vivant
spec = importlib.util.spec_from_file_location("nb_coder_scheduler", HARNESS / "nb_coder_scheduler.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["nb_coder_scheduler"] = mod
spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "queue.jsonl"
    p.write_text(ligne + "\n", encoding="utf-8", newline="")
    items, digest = mod.load_queue(p)
print("chargeur du scheduler : %d/1 ligne(s) acceptee(s), sha256=%s" % (len(items), digest[:12]))
try:
    spec2 = importlib.util.spec_from_file_location("nb_coder_feeder", HARNESS / "nb_coder_feeder.py")
    fed = importlib.util.module_from_spec(spec2)
    sys.modules["nb_coder_feeder"] = fed
    spec2.loader.exec_module(fed)
    for it in items:
        print("  line_defect ->", fed.line_defect(it) or "OK")
except Exception as e:  # noqa: BLE001
    print("line_defect indisponible :", e)

# 3. anti-doublon : ni en attente, ni en cours
deja = []
if PENDING.exists():
    for l in PENDING.read_text(encoding="utf-8-sig").splitlines():
        l = l.strip()
        if l:
            d = json.loads(l)
            if d.get("issue") == 36458 and d.get("notebook") == NB:
                deja.append("pending")
state = json.loads(Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json").read_text(encoding="utf-8"))
g = state["grains"].get("#36458:" + NB) or {}
print("etat vivant du grain : status=%s retry=%s last_verdict=%s" % (g.get("status"), g.get("retry"), g.get("last_verdict")))
if g.get("status") == "running":
    deja.append("running")
if deja:
    raise SystemExit("rien depose : grain %s" % " et ".join(deja))
if "--dry" in sys.argv:
    print("DRY :", ligne)
    raise SystemExit(0)
if int(g.get("retry") or 0) >= LIGNE["retry"]:
    raise SystemExit("rien depose : retry vivant %s >= %s" % (g.get("retry"), LIGNE["retry"]))
with open(PENDING, "a", encoding="utf-8", newline="\n") as fh:
    fh.write(ligne + "\n")
print("depose dans %s a %s" % (PENDING, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
print("   ", ligne)
