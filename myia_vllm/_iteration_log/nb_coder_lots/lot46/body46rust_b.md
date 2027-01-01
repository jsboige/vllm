Grain: DEEP/notebook-rust — lane myia-ai-01:vllm — prev: DEEP/notebook-rust #36448

Refs #36437

## Ce que fait la PR

Les trois autres jumeaux Rust approuvés du lot Rust n°46 (`jsboige/CoursIA#36437`), livrés en série après la série 1 (`#36448`, Compression-06d et Echelles-10) :

- `PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb` : carnet neuf, 5 cellules dont 1 de code, noyau `rust` (evcxr), **une dépendance** `:dep libm = "=0.2.16"`.
- `CSP-08b-Spatial-RCC8-Rust.ipynb` : carnet neuf, 22 cellules dont 9 de code, noyau `rust` (evcxr), **crate standard seule** (aucun `:dep`).
- `Resharp-01-Introduction-Rust.ipynb` : carnet neuf, 11 cellules dont 5 de code, noyau `rust` (evcxr), **une dépendance** `:dep fancy-regex = "=0.21.0"` (la crate `regex` refuse les assertions d'anticipation de la page).

18 fichiers :

1. `MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb` — neuf (5 cellules, 1 de code)
2. `MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb` — navigation : lien « jumeau Rust » (cellule 0)
3. `MyIA.AI.Notebooks/Probas/PyMC/README.md` — ligne « jumeau Rust »
4. `MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Rust.ipynb` — neuf (22 cellules, 9 de code)
5. `MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Python.ipynb` — navigation : lien « jumeau Rust » (cellule 0)
6. `MyIA.AI.Notebooks/Search/Part2-CSP/README.md` — ligne « jumeau Rust »
7. `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb` — neuf (11 cellules, 5 de code)
8. `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Python.ipynb` — navigation : lien « jumeau Rust » (cellule 0)
9. `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/README.md` — ligne « jumeau Rust »
10. `scripts/notebook_tools/rust_conformance.d/pymc-07b-trueskill-formules-fermees.yaml` — neuf, 1 mesure (cellule 2 comparée, tolérance 0, égalité stricte du texte)
11. `scripts/notebook_tools/rust_conformance.d/csp-08b-spatial-rcc8.yaml` — neuf, 9 mesures (tolérance 0)
12. `scripts/notebook_tools/rust_conformance.d/resharp-01-introduction.yaml` — neuf, 5 mesures (tolérance 0)
13. `scripts/notebook_tools/twin_pairs.d/pymc-07b-trueskill-formules-fermees.yaml` — fiche de paire nouvelle (python + rust)
14. `scripts/notebook_tools/twin_pairs.d/pymc-07b-trueskill-formules-fermees/0001-2027-01-01-myia-ai-01-vllm.yaml` — attestation de première main de cette paire
15. `scripts/notebook_tools/twin_pairs.d/csp-08b-spatial-rcc8.yaml` — fiche de paire nouvelle (python + rust)
16. `scripts/notebook_tools/twin_pairs.d/csp-08b-spatial-rcc8/0001-2027-01-01-myia-ai-01-vllm.yaml` — attestation de première main de cette paire
17. `scripts/notebook_tools/twin_pairs.d/resharp-01-introduction.yaml` — fiche de paire nouvelle (python + rust)
18. `scripts/notebook_tools/twin_pairs.d/resharp-01-introduction/0001-2027-01-01-myia-ai-01-vllm.yaml` — attestation de première main de cette paire

## Vérifications

- **Critique indépendant** : `approve` sur les trois grains le 01/01 — CSP-08b à 09:18:59Z (aucun constat), PyMC-07b à 09:24:33Z (deux constats `minor` non bloquants : un commentaire court sur l'assertion-bord de la cellule 2, et la forme du paragraphe de fin de la cellule 0, conforme à la spec), Resharp-01 à 09:30:49Z (aucun constat, après un refus au tour 0 corrigé dans le même run : valeur neutre `Regex::new(...).ok()` + `if let Some` aux cellules 1, 3 et 5, commentaire `true` en cellule 9).
- **Sorties** : les sorties committées dans les trois jumeaux sont celles du carnet construit par le harnais nb_coder (exécution réelle sur le noyau `rust`).
- **`check_rust_notebook_contract.py --diff origin/main...HEAD`** : 6 carnets contrôlés, 0 constat, 0 erreur.
- **`check_rust_conformance.py`** : les trois jumeaux de la série sont **conformes** (PyMC-07b : 1 mesure OK ; CSP-08b : 9 OK ; Resharp-01 : 5 OK ; 0 divergence). Le lot global reste rouge pour des divergences **héritées** : 503 sur `origin/main`, 503 sur la tête (cône identique, voir ci-dessous) ; carnets conformes 42 → 45, les trois ajoutés sont conformes.
- **`check_twin_parity.py --check`**, `--verify-recorded-sha`, `--per-pair --base origin/main` : `OK=1` pour chacune des trois paires ; `check_twin_parity_changed.py --diff origin/main...HEAD` : PASS, 0 anomalie bloquante.
- **`rust_twin_registry.py check --base <merge-base> --head HEAD`** : 3 carnets Rust ajoutés, **tous trois déclarés** au registre des jumeaux.
- **Portes du dépôt** (voie rapide et gardes), vertes sur l'arbre fusionné : `check_twin_index_collisions --gate`, `check_readme_notebook_coverage`, `check_notebook_link_render`, `check_readme_series_form`, `check_cited_paths`, `check_uncommented_code`, `scan_md_hierarchy`, `check_twin_attestation_orphans`, `check_notebook_navlinks --check --diff-base` (rc 0), `check_rust_notebook_contract`.
- **Rejeu en noyau neuf** (ci-dessous) : 1/1, 9/9 et 5/5 cellules identiques, 0 erreur.

## Rejeu local (noyau `rust` evcxr neuf, 01/01)

Chaque carnet rejoué cellule par cellule dans un noyau neuf, sorties comparées aux sorties **committées** (stdout caractère par caractère, stderr, erreurs) :

- `PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb` : **1 cellule rejouée, 1 identique, 0 en écart/erreur** (7,9 s ; cellule 2 : 481 caractères égaux à l'octet).
- `CSP-08b-Spatial-RCC8-Rust.ipynb` : **9 cellules rejouées, 9 identiques, 0 en écart/erreur** (10,6 s ; 79, 53, 97, 54, 70, 70, 62, 93 et 71 caractères).
- `Resharp-01-Introduction-Rust.ipynb` : **5 cellules rejouées, 5 identiques, 0 en écart/erreur** (20,4 s ; cellules 1, 3, 5, 8, 9 : 160, 254, 226, 23 et 23 caractères).

## Les rouges hérités, prouvés sur `origin/main`

Un second worktree au même `origin/main` (`c3c7ece3af`) avec **le même cône clairsemé** (dossiers `scripts`, `Probas`, `Search/Part2-CSP`, `SymbolicAI/SMT/Resharp`, `Sudoku` — ce dernier nécessaire pour que les liens de Resharp-01 vers `Sudoku-13` résolvent : sans lui, `check_notebook_navlinks` compte 4 liens cassés imputables, tous hors cône) :

- **`check_notebook_nav_chain.py`** : 25 constats des deux côtés, **ensemble identique** (diff vide) ; ce sont des liens vers des dossiers hors cône, sur des carnets antérieurs à la série.
- **`check_notebook_navlinks.py --check --diff-base`** : **rc 0** sur la tête avec le dossier `Sudoku` dans le cône (97 liens cassés connus hors diff, non bloquants, aucun sur les carnets de la série).
- **`pytest scripts/notebook_tools/tests/test_twin_registry_integrity.py`** : `1 failed, 60 passed` — `test_registered_notebooks_exist_on_disk` échoue à l'identique sur l'arbre de base et sur la tête (carnets hors cône clairsemé, rouge connu de la voie rapide).
- **`check_rust_conformance.py`** : 503 divergences sur la base (42 conformes) et 503 sur la tête (45 conformes) — les trois carnets ajoutés sont conformes.

## Inscription des paires

Les trois paires sont **nouvelles** : aucune fiche n'existait (ni `pymc-07b-…`, ni `csp-08b-…`, ni `resharp-01-…` — la fiche `probas-7b-trueskill-formules-fermees` du registre est une autre paire, `Probas/Infer/Infer-07b`, sans rapport). Chacune a sa fiche écrite par l'organe du dépôt (`rust_twin_registry.py write --rust … --note …`, `new-pair`), puis son attestation de première main `0001` par `check_twin_parity.py --update --pair … --by myia-ai-01:vllm` **après** le commit de fusion des conditions du harnais (avant : `base=MISSING -> head=DRIFT … Pas de rust_sha enregistre`).

## Ce qui n'est pas mesuré

- La CI de cette PR et sa fusion ; le `[DELIVERED]` du lot n°46 sur `#36437` (après fusion des deux séries).
- Le rendu des nombres au-delà de l'égalité stricte du texte des sorties committées : `rust_conformance.d` compare le texte des sorties des cellules listées ; les cellules non listées ne sont pas couvertes.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
