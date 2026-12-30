"""mk_lot40.py : writes specs40.json (the generator's entries) and lot40.json (the pubx config of the lot).
The page was read twice on 30/12 between 06:40Z and 06:50Z (by the lane and by a reading sub-agent); the `objet` text
quotes what the page prints, never what its title suggests.

State as published (30/12 06:50Z) : ONE page, SERRE-23. The lot was first written for two ; the second, Lean-19, was
refused by pubx.py at its leaf (`target named elsewhere`) : its Rust twin is already in this lane's open PR #35599 and its
target is one of the 40 paths of another lane's lot (#35257, `myia-po-2025:roo-extensions`). A twin that is not on
`origin/main` is not a twin that is free : the search that counts is the one on bodies AND comments of open issues and PRs.

Pages read twice on 30/12 and dropped, one measured reason each :
- ANALYSE-20-Novikov-Conjecture : reads a PDF kept on the seat's disk (the printed SHA-256 needs that file) ;
- Video-02-8-Modele-du-Monde-GLP : reads a tool of the repository, prints the interpreter's version, and is being
  renamed by another lane (#35327) ;
- Search-09b-SpuriousMinima : every value comes from a conic solver (CLARABEL) ;
- PhysiqueML-00-Revue-Mathematique : torch.autograd, LAPACK (SVD, lstsq), FFT ;
- Lean-19d-Inference-Bayesian-Beta-Binomial : scipy.stats.beta, and numpy's binomial, which myia_nb does not carry ;
- ML-07-Recommendation : sklearn's NMF, pandas tables ;
- Drake-01-Propagation-Incertitude : scipy.stats (loguniform, norm.ppf, poisson) and scipy.signal.fftconvolve ;
- QCResearch-05-Fifty-Two-Week-High : yfinance, a network download, no local data ;
- TV-00a-RoPE-from-scratch : torch (tensors, Adam, autograd) for its whole training section.
The static pre-flight (`nb_coder_preflight.py`, reading of the import lines) had passed six of them : their dependency
comes through a helper module or an indented import. The pre-flight has holes ; the reading decides."""
import json, pathlib, re, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot40_3012")
(ROOT / "draft").mkdir(exist_ok=True)
NB = "MyIA.AI.Notebooks/"
PARENT = 99999            # replaced by the lot issue at publication (pubx.py)
PAGES = [
    dict(file="serre23", base="SciencesCalcul/Mathematiques/Serre100/SERRE-23-e8-viazovska",
         short="SERRE-23 E8 et la borne de Viazovska", folder="SciencesCalcul/Mathematiques/Serre100",
         no_csharp=True,
         objet="Jumeau Rust du carnet SERRE-23 (la borne de Viazovska pour E8) : l'enumeration des points de "
               "E8 dans la boite [-3,3]^8 et le compte des 240 racines (112 dans D8, 128 dans le coset), la norme "
               "carree minimale, la sonde du rayon de couverture sur 20 000 points tires, la chaine des covolumes "
               "(Z8, D8, E8) et la densite comparee a pi^4/384, la serie theta de E8 mise en regard des coefficients "
               "de E4 (240 sigma_3(n)), et la reenumeration de la section 2. Le carnet tire au hasard une seule "
               "fois (cellule 8) ; il ne trace aucune figure et ne lit aucun fichier."),
]
specs = []
for p in PAGES:
    src = NB + p["base"] + "-Python.ipynb"
    tgt = NB + p["base"] + "-Rust.ipynb"
    notes = [
        "Jumeau C# absent de `origin/main` pour cette page : le refus du generateur est leve par "
        "`allow_no_csharp` (le carnet n'a jamais eu de jumeau C# ; il n'y a donc pas de reference "
        "d'idiomes a reprendre, la prose et les sorties viennent de la source seule).",
        "Registre des jumeaux Rust (regle du coordinateur du 30/12) : la PR de livraison cree la fiche de paire "
        "qui declare ce carnet par la cle `rust:` -- `python scripts/notebook_tools/rust_twin_registry.py write "
        "--rust <chemin du carnet> --note \"<phrase mesuree>\"` ; la phrase `known_differences` est mesuree dans "
        "les deux carnets, jamais un gabarit. Sans fiche, la garde est rouge.",
    ]
    specs.append({
        "file": p["file"],
        "title": f"Spec portage Rust -- {p['short']} (lot Rust vllm n°40)",
        "grain": f"portage-rust/{p['folder']} -- lane myia-ai-01:vllm",
        "parent": PARENT,
        "source": src,
        "target": tgt,
        "lang": "rust",
        "objet": p["objet"],
        "allow_no_csharp": bool(p.get("no_csharp")),
        "notes": notes,
    })
(ROOT / "specs40.json").write_text(json.dumps(specs, ensure_ascii=False, indent=1), encoding="utf-8")

# ---- the lot issue -------------------------------------------------------------
LEAVES = [
    ("SciencesCalcul/Mathematiques/Serre100/SERRE-23-e8-viazovska", "serre23",
     "SERRE-23 — la borne de Viazovska pour E8 (11 cellules de code)", 11, 1861),
]
title = ("[Rust] Lot « Rust · vllm n°40 » — une page relue deux fois (SERRE-23), "
         "approvisionnement de la lane vllm ; neuf pages écartées après lecture")
rows = "\n".join(f"| `{p}-Python.ipynb` | {code} | {out} |" for p, _k, _s, code, out in LEAVES)
body = f"""Parent: #26510

**Lot :** « Rust · vllm n°40 » — portage Rust d'un carnet Python relu deux fois le 30/12, préparé pour le tapis nb_coder. Suite des lots Rust n°38 et n°39 de la lane. **Un carnet, pas cinq** : dix pages ont été lues deux fois sur ce créneau et neuf ont été écartées, pour une raison mesurée chacune (liste ci-dessous).

| Carnet source | Cellules de code | Caractères imprimés (sorties enregistrées) |
|---|---:|---:|
{rows}

@@LEAVES@@

**Une page sans jumeau C# : `allow_no_csharp`.** Le générateur de specs refuse un portage Rust dont la source n'a pas de jumeau C#. SERRE-23 n'en a jamais eu : sa feuille lève le refus par `allow_no_csharp`, avec cette raison.

**Le point de départ, mesuré.** Sur `origin/main` du 30/12 06:45Z (tête `fbaf8df53a`), la page existe, elle n'a ni jumeau Rust ni jumeau C#, et aucune issue ou PR ouverte du dépôt ne nomme sa cible dans un corps ni un commentaire (recherche `in:body,comments` au moment de la publication, par `pubx.py`).

**La page a été lue deux fois** (par la lane et par un sous-agent de lecture), le 30/12 entre 06h40Z et 06h50Z. Ce qu'elle fait : elle énumère les points de E8 dans la boite [-3,3]^8 (5 764 801 candidats, bornes incluses), compte les 240 racines, sonde le rayon de couverture sur 20 000 points tirés par un `numpy.random.default_rng(42)` unique (160 000 doubles, `uniform(-1.5, 1.5)`), puis calcule les covolumes et les densités par des formes closes et compare la série theta de E8 aux coefficients de E4.

**Ce que la feuille déclare.** (1) Les 160 000 doubles sont rejoués **tirage pour tirage** par la crate locale `myia_nb` (`nprandom::default_rng(42)`, la lignée PCG64 de NumPy), déclarée par `:dep myia_nb = {{ path = "../../../Config/rust/myia_nb" }}` — un `../` par dossier entre le carnet et `MyIA.AI.Notebooks/` (mesuré sur les six jumeaux de cette profondeur déjà sur `main`). (2) L'énumération est une arithmétique entière : ses compteurs sont exacts, sans tolérance. (3) Seule la distance maximale mesurée (cellule 8) admet un écart d'un jeton numérique. (4) Les trois cellules d'exercice restent des gabarits et n'impriment rien.

**Les neuf pages écartées après lecture.** ANALYSE-20 lit un PDF présent sur le disque du poste ; Video-02-8 lit un outil du dépôt et est en cours de renommage par une autre lane (#35327) ; Search-09b tire ses valeurs d'un solveur conique ; PhysiqueML-00 appelle `torch.autograd` et LAPACK ; Lean-19d appelle `scipy.stats.beta` et le `binomial` de NumPy, que la crate locale ne porte pas ; ML-07-Recommendation appelle la NMF de scikit-learn ; Drake-01 appelle `scipy.stats` et `fftconvolve` ; QCResearch-05 télécharge ses cours par `yfinance` ; TV-00a s'entraîne sous torch. Une dixième, **Lean-19, a été lue et sa fiche écrite, puis refusée à la publication** : son jumeau Rust est déjà dans la PR #35599 de cette lane (ouverte) et sa cible est l'un des 40 chemins du lot #35257 d'une autre lane — elle n'est pas libre. **Le pré-vol statique n'avait vu aucune de ces dépendances** : elles arrivent par un module d'aide ou une importation indentée, et un jumeau non fusionné n'est pas sur `origin/main`. Le pré-vol a des trous ; la lecture tranche, et la recherche de cible porte sur les corps et les commentaires.
"""
cfg = {"title": title, "body": body,
       "leaves": [{"target": NB + p + "-Rust.ipynb", "short": s} for p, _k, s, _c, _o in LEAVES],
       # (the leaf rows of the lot body are written by pubx.py from the state file)
       "seen": []}
assert not re.search(r"(?i)d:[/\\]|\.tmp", body), "local path in the lot body"
(ROOT / "lot40.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
print("specs40.json: entries", len(specs), "| lot40.json: title", len(title), "body", len(body.encode()), "leaves", len(cfg["leaves"]))
