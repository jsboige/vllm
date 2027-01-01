"""reefeed_rowsfix.py [--dry] -- re-offre les grains ETABLIS EN ECHEC apres la correction des lignes de
tolerance (01/01, 18:00-18:01Z) et le troisieme passage de leurs specs.

Cause mesuree (replay de la porte du harnais epingle, `verify_specs_inv.py`) : une ligne « cellule non
comparable cote Rust … | non comparee : … n imprime rien » est un MASQUE DE COLONNE (meme nombre de
lignes des deux cotes, en-tete, colonne numerique -- nb_coder_integrate.py l.3823-3880) ; une cellule
Rust vide reste donc comparee strictement et la porte dit « la cellule Rust n'imprime rien ». La
reparation de la porte faisait imprimer le texte de la source ; le critique refusait l'impression
(Droit-03, tour 1 : « le constat du tour 1 qui exigeait l'impression contredisait la Tolerances »).
Les lignes sont reecrites en « invariants, pas le committe » (cote Rust declare absent par contrat,
l.5035-5036) : 20 divergences sur les cellules declarees avec les anciennes specs, 0 avec les nouvelles.
Les specs ont ete republiees AVANT cette offre (commentaires 8287387590 a 8287398282).

Garde : un `retry` pose sur un grain qui n'est pas `failed` est ABSORBE par le scheduler
(`_apply_retry`, nb_coder_scheduler.py l.1467-1475) -- il ne re-offre rien et consomme la generation.
Chaque cible est donc lue dans l'etat vivant : statut `failed` exigee, generation vivante < generation
offerte. Rien n'est depose pour un grain en vol (le harnais `NLP-03-HMM-Viterbi` est retire : sa cible
est portee par la PR d'une autre lane).

Usage : refeed_rowsfix.py [--dry]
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
M, P, G, L, S, E = (N + "SciencesCalcul/Mathematiques/", N + "SciencesCalcul/Physique/",
                    N + "SciencesCalcul/Mathematiques/Grothendieck/", N + "SciencesCalcul/Mathematiques/Langlands/",
                    N + "SciencesCalcul/Mathematiques/Serre100/", N + "SciencesCalcul/Physique/Echelles/")

# (issue, cible, source, generation offerte)
CIBLES = [
    (36458, S + "SERRE-01-corps-finis-borne-hasse-Rust.ipynb",
     S + "SERRE-01-corps-finis-borne-hasse-Python.ipynb", 2),
    (36458, E + "Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Rust.ipynb",
     E + "Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Python.ipynb", 3),
    (36458, N + "GenAI/RAG-et-Memoire-Semantique/RAG-04-Tokenisation-From-Scratch-Rust.ipynb",
     N + "GenAI/RAG-et-Memoire-Semantique/RAG-04-Tokenisation-From-Scratch-Python.ipynb", 2),
    (36499, G + "GROTH-12-CohomologieDesFaisceaux-Rust.ipynb",
     G + "GROTH-12-CohomologieDesFaisceaux-Python.ipynb", 1),
    (36499, L + "LANGLANDS-03-chaine-de-modularite-vers-fermat-Rust.ipynb",
     L + "LANGLANDS-03-chaine-de-modularite-vers-fermat-Python.ipynb", 1),
    (36513, N + "SciencesCalcul/Droit/Droit-03-Maintien-Verite-ATMS-Rust.ipynb",
     N + "SciencesCalcul/Droit/Droit-03-Maintien-Verite-ATMS-Python.ipynb", 1),
    (36513, M + "Geometry/Geometry-04-DD-AR-Rust.ipynb",
     M + "Geometry/Geometry-04-DD-AR-Python.ipynb", 1),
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
