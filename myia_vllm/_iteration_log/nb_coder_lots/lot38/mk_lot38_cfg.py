"""mk_lot38_cfg.py : writes lot38.json (the pubx config of Rust lot n°38) from measured facts. No network."""
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot38_3012"); ROOT.mkdir(exist_ok=True); (ROOT / "draft").mkdir(exist_ok=True)
NB = "MyIA.AI.Notebooks/SciencesCalcul/"
LEAVES = [
    ("Informatique/Complexity/Complexity-03q-Strassen-Dualite-Conique-Tripode", "complexity03q", "Complexity-03q — Strassen, dualité conique et trépied (10 cellules de code)", 10, 2337),
    ("Informatique/InformationTheory/InformationTheory-04-Codes-Correcteurs-Modernes", "informationtheory04", "InformationTheory-04 — codes correcteurs modernes (8 cellules de code)", 8, 1394),
    ("Informatique/Automata/GOL-08-Loi-II-Translateur-Life", "gol08", "GOL-08 — loi II, traducteur Life (10 cellules de code)", 10, 2351),
    ("Mathematiques/Serre100/SERRE-05-table-de-caracteres", "serre05", "SERRE-05 — table de caractères (16 cellules de code, une figure)", 16, 4218),
    ("Physique/Echelles/Echelles-09-Horizons-Cosmologiques", "echelles09", "Echelles-09 — horizons cosmologiques (8 cellules de code)", 8, 705),
]
title = ("[Rust std] Lot « Rust std · vllm n°38 » — cinq pages sans jumeau Rust ni C# (Complexity-03q, "
         "InformationTheory-04, GOL-08, SERRE-05, Echelles-09), auto-approvisionnement de la lane vllm")
rows = "\n".join(f"| `{p}-Python.ipynb` | {code} | {out} |" for p, _k, _s, code, out in LEAVES)
body = f"""Parent: #26510

**Lot :** « Rust std · vllm n°38 » — portage Rust **sans crate** de cinq carnets Python sans jumeau Rust, préparés pour le tapis nb_coder. Suite des lots Rust std n°14 à n°31. Numéroté **n°38** : les n°32 à 37 sont les lots C# de la lane (les deux derniers : #35740 et #35751).

**Le point de départ, mesuré.** Pré-vol de portabilité du 30/12 (`nb_coder_preflight.py`, lecture statique de la page, zéro jeton de modèle) : sur `origin/main`, **1 083** carnets `-Python.ipynb` sans jumeau Rust et inconnus du tapis ; **16** passent (SAFE), **1 067** portent au moins un drapeau de risque (tirages aléatoires, horloge, disque, bibliothèque sans équivalent std, moteur externe). **Aucun des 16 n'a de jumeau C# sur `main`** ; les **167** candidats qui en ont un portent tous un drapeau dur. Les cinq pages retenues sont celles des 16 dont les seuls drapeaux sont neutres (numpy pour le calcul, matplotlib pour une figure) :

| Carnet source | Cellules de code | Caractères imprimés (sorties enregistrées) |
|---|---:|---:|
{rows}

@@LEAVES@@

**Cinq pages sans jumeau C# : `allow_no_csharp`.** Le générateur de specs refuse un portage Rust dont la source n'a pas de jumeau C# — le premier portage a fait le travail d'adaptation. Ces cinq pages n'en ont jamais eu : chaque feuille lève le refus par `allow_no_csharp`, avec cette raison. Conséquence pour le porteur : pas de référence d'idiomes ; la prose, les noms et les sorties viennent de la source seule.

**Chaque page a été lue avant d'être nourrie** (règle mesurée le 30/12 : dix grains nourris d'un lot de station sans spec par page ont donné 1 réussi pour 8 échoués, tous sur la porte `rust-conformance`). Les cinq pages ont été lues une par une : une lecture rend un verdict par page (tirages, horloge, disque, moteur, figures, exercices, valeurs dépendantes de la plateforme) et les lignes de tolérance que porte sa feuille.

**Aucune collision.** Aucune issue ouverte du dépôt ne nomme l'une des cinq cibles (recherche par nom de fichier, 30/12 05:27Z : zéro résultat pour les cinq).
"""
cfg = {"title": title, "body": body, "leaves": [{"target": NB + p + "-Rust.ipynb", "short": s} for p, _k, s, _c, _o in LEAVES], "seen": []}
import re
assert not re.search(r"(?i)d:[/\\]|\.tmp", body), "local path in the lot body"
(ROOT / "lot38.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
print("lot38.json: title", len(title), "body", len(body.encode()), "leaves", len(cfg["leaves"]))
