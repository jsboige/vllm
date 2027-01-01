"""reefeed_v4.py [--dry] -- re-offre les quatre grains tombes en echec entre 18:00Z et 18:13Z, avec les
specs republiees a 18:30Z (quatrieme passage : la porte `prose-counts` et les constats du critique).

CORRIGE A 18:44Z. Telle qu'elle a tourne a 18:31:12Z, cette version portait un donneur de noyau faux
(`MyIA.AI.Notebooks/SemanticKernel/...`, chemin qui n'a JAMAIS existe sur `origin/main`) : les quatre lignes
ont ete refusees a l'etape 0 (`refused-target-unresolved`, 31 s, aucun appel modele). La constante est remise
a son chemin reel ; la garde (source et donneur presents sur `origin/main`, lue avant tout depot) est dans
`reefeed_v5.py`.

Verdicts lus (18:06:25Z RAG-04b, 18:09:32Z GROTH-09, 18:12:49Z Infer-07b) et portes rejouees
(`built_gates_replay.py`) :

* GROTH-09  : deux constats, tous deux « la cellule silencieuse a imprime » -- la spec d'avant demandait
  l'impression (masque de colonne). Avec la spec du 18:01Z (invariants) : 0 divergence de porte, 0 compteur.
  Re-offre telle quelle.
* GROTH-10  : `gates-failed:prose-counts,rust-conformance` -- 3 divergences « la cellule Rust n'imprime
  rien » (annulees par la spec du 18:04Z) et 2 compteurs en prose (« 198 fichiers », « 5337 lignes ») dans
  la note 1. Le quatrieme passage (18:30Z) interdit la forme ; les deux divergences tombaient a 0 avec la
  spec du 18:04Z.
* RAG-04b   : cinq constats de prose (notes 21 et 24 qui décrivent une cellule absente ; lecture chiffrée
  vidée de ses chiffres ; lien vers soi-même). Le quatrieme passage les reprend, cellule par cellule.
* Infer-07b : trois constats (prose de service en cellule 10 ; validateur JSON qui accepte « 1-2 » comme
  rang ; « request vaut None » en cellule 26). Le quatrieme passage les reprend.

Garde : un `retry` pose sur un grain qui n'est pas `failed` est ABSORBE par le scheduler
(`_apply_retry`, nb_coder_scheduler.py l.1467-1475). Chaque cible est lue dans l'etat vivant : statut
`failed` exige, generation vivante < generation offerte. Rien n'est depose pour un grain en vol.

Usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B refeed_v4.py [--dry]
"""
import importlib.util
import json
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
STATE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
META = "MyIA.AI.Notebooks/GenAI/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb"
N = "MyIA.AI.Notebooks/"
G = N + "SciencesCalcul/Mathematiques/Grothendieck/"
R = N + "GenAI/RAG-et-Memoire-Semantique/"
I = N + "Probas/Infer/"

# (issue, cible, source, generation offerte)
CIBLES = [
    (36499, G + "GROTH-09-Sites-Topologies-Rust.ipynb",
     G + "GROTH-09-Sites-Topologies-Python.ipynb", 1),
    (36499, G + "GROTH-10-SheavesOnSpaces-Rust.ipynb",
     G + "GROTH-10-SheavesOnSpaces-Python.ipynb", 2),
    (36458, R + "RAG-04b-Tokenisateurs-Compares-Rust.ipynb",
     R + "RAG-04b-Tokenisateurs-Compares-Python.ipynb", 3),
    (36458, I + "Infer-07b-TrueSkill-Formules-Fermees-Rust.ipynb",
     I + "Infer-07b-TrueSkill-Formules-Fermees-Python.ipynb", 3),
]


def ligne(issue, cible, source, retry):
    return json.dumps({"issue": issue, "claim": True, "max_stage": 5,
                       "hold_pr": True, "repair_rounds": 3, "timeout": 5400,
                       "claim_late": True, "notebook": cible, "source_nb": source,
                       "meta_from": META, "retry": retry}, ensure_ascii=False)


grains = json.loads(STATE.read_text(encoding="utf-8"))["grains"]
garde, ecart = [], 0
for issue, cible, source, retry in CIBLES:
    g = grains.get("#%d:%s" % (issue, cible)) or {}
    st, gen = g.get("status"), int(g.get("retry") or 0)
    ok = st == "failed" and gen < retry
    ecart += 0 if ok else 1
    garde.append(ok)
    print(("OK  " if ok else "STOP"), issue, cible.rsplit("/", 1)[1], "| vivant : status=%s retry=%s" % (st, gen),
          "| offerte : retry=%d" % retry)
retenus = [c for c, ok in zip(CIBLES, garde) if ok]
lignes = [ligne(*c) for c in retenus]

spec = importlib.util.spec_from_file_location("nb_coder_scheduler", HARNESS / "nb_coder_scheduler.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["nb_coder_scheduler"] = mod
spec.loader.exec_module(mod)
items = []
if lignes:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "queue.jsonl"
        p.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="")
        items, digest = mod.load_queue(p)
    print("chargeur du scheduler : %d/%d ligne(s) acceptee(s), sha256=%s" % (len(items), len(lignes), digest[:12]))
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
nouvelles = [c for c in retenus if (c[0], c[1]) not in deja]
print("deja en attente :", len(retenus) - len(nouvelles), "| a deposer :", len(nouvelles), "| ecarts :", ecart)
if "--dry" in sys.argv:
    for l in lignes:
        print("DRY :", l)
    raise SystemExit(1 if ecart else 0)
if not nouvelles:
    print("rien a deposer")
    raise SystemExit(1 if ecart else 0)
with PENDING.open("a", encoding="utf-8", newline="") as f:
    for c in nouvelles:
        f.write(ligne(*c) + "\n")
print("depose :", len(nouvelles), "ligne(s) dans", PENDING, "a", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
