"""mk_lot39_cfg.py : writes lot39.json (the pubx config of Rust lot n°39) from measured facts. No network."""
import json, pathlib, re, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot39_3012"); ROOT.mkdir(exist_ok=True); (ROOT / "draft").mkdir(exist_ok=True)
NB = "MyIA.AI.Notebooks/"
LEAVES = [
    ("GenAI/SemanticKernel/SemanticKernel-00-Environnement", "semantickernel00",
     "SemanticKernel-00 — environnement et contrat de clés (2 cellules de code)", 2, 193),
    ("GameTheory/GameTheory-11g-Microstructure-Ordres-Informes", "gametheory11g",
     "GameTheory-11g — microstructure : ordres informés (7 cellules de code)", 7, 1525),
    ("SciencesCalcul/Mathematiques/Langlands/LANGLANDS-09-bsd-complete-varietes-abeliennes", "langlands09",
     "LANGLANDS-09 — BSD complète et variétés abéliennes (4 cellules de code)", 4, 2761),
    ("SciencesCalcul/Informatique/Automata/GOL-11-Vie-dans-la-vie", "gol11",
     "GOL-11 — vie dans la vie (7 cellules de code, deux figures)", 7, 712),
    ("SciencesCalcul/Mathematiques/Serre100/SERRE-06-bulles-minkowski", "serre06",
     "SERRE-06 — bulles diaboliques de Minkowski (10 cellules de code, deux figures)", 10, 1613),
]
title = ("[Rust] Lot « Rust · vllm n°39 » — cinq pages sans jumeau Rust ni C# (SemanticKernel-00, "
         "GameTheory-11g, LANGLANDS-09, GOL-11, SERRE-06), auto-approvisionnement de la lane vllm")
rows = "\n".join(f"| `{p}-Python.ipynb` | {code} | {out} |" for p, _k, _s, code, out in LEAVES)
body = f"""Parent: #26510

**Lot :** « Rust · vllm n°39 » — portage Rust de cinq carnets Python sans jumeau Rust, préparés pour le tapis nb_coder. Suite des lots Rust n°31 et n°38 de la lane. Deux de ces pages rejouent des tirages par la crate locale `myia_nb` (`pyrandom`, `nprandom`) ; les trois autres sont entièrement déterministes et n'acceptent que la bibliothèque standard.

**Le point de départ, mesuré.** Sur `origin/main` du 30/12 06:15Z, les cinq pages existent, aucune n'a de jumeau Rust ni de jumeau C# (28 303 fichiers de l'arbre lus), et aucune issue ouverte du dépôt ne nomme l'une des cinq cibles (recherche par nom de fichier : deux issues seulement, #32767 et #35109, toutes deux fermées, et ce sont les pages sources elles-mêmes). Elles viennent du pré-vol de portabilité du 30/12 (`nb_coder_preflight.py`, lecture statique, zéro jeton de modèle) : sur 1 083 carnets `-Python.ipynb` sans jumeau Rust, 16 passent et 1 067 portent un drapeau de risque. Dix des seize pages sûres sont dans les lots n°38 et n°39 ; les six autres sont écartées pour une raison mesurée (gabarit vide, lecture de carnets frères à l'exécution, rendu d'image trop lourd, lot déjà pris par une autre lane).

| Carnet source | Cellules de code | Caractères imprimés (sorties enregistrées) |
|---|---:|---:|
{rows}

@@LEAVES@@

**Cinq pages sans jumeau C# : `allow_no_csharp`.** Le générateur de specs refuse un portage Rust dont la source n'a pas de jumeau C#. Ces cinq pages n'en ont jamais eu : chaque feuille lève le refus par `allow_no_csharp`, avec cette raison. Conséquence pour le porteur : pas de référence d'idiomes ; la prose, les noms et les sorties viennent de la source seule.

**Chaque page a été lue avant d'être nourrie** (règle mesurée le 30/12 : dix grains nourris d'un lot de station sans spec par page ont donné 1 réussi pour 8 échoués, tous sur la porte `rust-conformance`). Les cinq pages ont été lues deux fois (par la lane et par un sous-agent de lecture) : chaque lecture a rendu un verdict par page (tirages, horloge, disque, moteur externe, figures, exercices, valeurs dépendantes de la plateforme) et les lignes de tolérance que porte sa feuille. Les cinq pages ont été relues le 30/12 entre 06h10Z et 06h20Z ; les faits mesurés sont dans le README du lot.

**Trois pièges que la lecture a mesurés, et que les feuilles déclarent.** (1) Le noyau de la source est Python 3.13 : `sum()` sur des flottants y est **compensé** (Neumaier) ; un jumeau Rust qui somme naïvement ne reproduit pas les derniers chiffres de LANGLANDS-09. (2) La ligne `imports OK` de SERRE-06 est interdite côté Rust (« jamais `Imports OK` ») : la cellule 2 est déclarée par invariants, le carnet Rust annonce son propre environnement. (3) Les deux pages qui tirent au hasard rejouent **tirage pour tirage** (`pyrandom::PyRandom` pour la lignée CPython de GameTheory-11g, `nprandom::default_rng` pour la lignée NumPy de GOL-11) : une valeur différente est un défaut du rejeu, jamais une tolérance.
"""
cfg = {"title": title, "body": body,
       "leaves": [{"target": NB + p + "-Rust.ipynb", "short": s} for p, _k, s, _c, _o in LEAVES],
       "seen": []}
assert not re.search(r"(?i)d:[/\\]|\.tmp", body), "local path in the lot body"
(ROOT / "lot39.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
print("lot39.json: title", len(title), "body", len(body.encode()), "leaves", len(cfg["leaves"]))
