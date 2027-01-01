Grain: MED/notebook-dotnet — lane myia-ai-01:vllm — prev: MED/notebook-dotnet #36417

Refs #36382

## Ce que fait la PR

Les cinq jumeaux C# approuvés du lot C# n°42 (issue `jsboige/CoursIA#36382`), livrés en série. Les cinq pages avaient un jumeau Rust sur `main` et aucun jumeau C#.

- `ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb` : carnet neuf, 29 cellules dont 8 de code.
- `Argumentation-06g-Evidences-Residuelles-CSharp.ipynb` : carnet neuf, 28 cellules dont 9 de code.
- `Lean-47-Ultrafiltres-Tao-Sheydvasser-CSharp.ipynb` : carnet neuf, 33 cellules dont 9 de code.
- `GOL-10-Fractran-CSharp.ipynb` : carnet neuf, 36 cellules dont 13 de code.
- `LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb` : carnet neuf, 34 cellules dont 16 de code.

26 fichiers :

1. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb` — neuf (29 cellules, 8 de code)
2. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-Python.ipynb` — navigation : lien « jumeau C# » (cellule 0)
3. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/README.md` — ligne « jumeau C# »
4. `MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/Argumentation-06g-Evidences-Residuelles-CSharp.ipynb` — neuf (28 cellules, 9 de code)
5. `MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/Argumentation-06g-Evidences-Residuelles-Python.ipynb` — navigation : lien « jumeau C# » (cellule 0)
6. `MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/README.md` — ligne « jumeau C# »
7. `MyIA.AI.Notebooks/SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser-CSharp.ipynb` — neuf (33 cellules, 9 de code)
8. `MyIA.AI.Notebooks/SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser-Python.ipynb` — navigation : lien « jumeau C# » (cellule 0)
9. `MyIA.AI.Notebooks/SymbolicAI/Lean/README.md` — ligne « jumeau C# »
10. `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-10-Fractran-CSharp.ipynb` — neuf (36 cellules, 13 de code)
11. `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-10-Fractran-Python.ipynb` — navigation : lien « jumeau C# » (cellule 0)
12. `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/README.md` — ligne « jumeau C# »
13. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb` — neuf (34 cellules, 16 de code)
14. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-07-chabauty-kim-iwasawa-Python.ipynb` — navigation : lien « jumeau C# » (cellules 1 et 33)
15. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/README.md` — ligne « jumeau C# »
16. `scripts/notebook_tools/twin_pairs.d/analyse-18-paperlib-schwarz-domain-decomposition-lean.yaml` — inscription du côté C# (chemin, moteur, entrée) et écart de livraison
17. `scripts/notebook_tools/twin_pairs.d/analyse-18-paperlib-schwarz-domain-decomposition-lean/0002-2027-01-01-myia-ai-01-vllm.yaml` — rescelle du harnais (lien « jumeau C# »)
18. `scripts/notebook_tools/twin_pairs.d/analyse-18-paperlib-schwarz-domain-decomposition-lean/0003-2027-01-01-myia-ai-01-vllm.yaml` — attestation de première main
19. `scripts/notebook_tools/twin_pairs.d/argumentation-06g-evidences-residuelles-c.yaml` — fiche de paire (python + csharp)
20. `scripts/notebook_tools/twin_pairs.d/argumentation-06g-evidences-residuelles-c/0001-2027-01-01-myia-ai-01-vllm.yaml` — attestation de livraison
21. `scripts/notebook_tools/twin_pairs.d/gol-10-fractran-c.yaml` — fiche de paire (python + csharp)
22. `scripts/notebook_tools/twin_pairs.d/gol-10-fractran-c/0001-2027-01-01-myia-ai-01-vllm.yaml` — attestation de livraison
23. `scripts/notebook_tools/twin_pairs.d/langlands-07-chabauty-kim-iwasawa-c.yaml` — fiche de paire (python + csharp)
24. `scripts/notebook_tools/twin_pairs.d/langlands-07-chabauty-kim-iwasawa-c/0001-2027-01-01-myia-ai-01-vllm.yaml` — attestation de livraison
25. `scripts/notebook_tools/twin_pairs.d/lean-47-ultrafiltres-tao-sheydvasser-c.yaml` — fiche de paire (python + csharp)
26. `scripts/notebook_tools/twin_pairs.d/lean-47-ultrafiltres-tao-sheydvasser-c/0001-2027-01-01-myia-ai-01-vllm.yaml` — attestation de livraison

## Vérifications

- **Critique indépendant** : `approve` sur les cinq grains (verdicts lus dans le `verify-36382.json` de chaque dossier de run).
- **Sorties du tapis** : les sorties committées dans les cinq jumeaux C# sont celles du carnet construit par le harnais (0 différence, cellule par cellule, sur les cinq).
- **Rejeu local** dans un noyau `.net-csharp` neuf sur ce siège : 8, 9, 9, 13 et 16 cellules de code selon la page, 0 erreur, **sorties identiques à celles du tapis** (0 différence, cellule par cellule, sur les cinq).
- **Portes du harnais** jouées en local sur chaque jumeau rejoué : 17/17 vertes sur les cinq.
- **`check_twin_parity.py --check`** sur les cinq paires : `OK=1 DRIFT=0 MISSING=0 NUMBERING-DRIFT=0` pour chacune.
- **Portes du dépôt** : voir la section « Gardes du dépôt ».

## Inscription des paires, deux cas

- **ANALYSE-18** avait déjà une fiche (python + rust, inscrite le 30/12). Le grain de livraison n'y inscrit pas le côté C# et son attestation 0002 est un rescelle mesuré du lien de navigation, sans empreinte C#. Le côté C# est donc déclaré ici (chemin, moteur, entrée, écart de livraison) et attesté de première main (0003, `audit_kind: manual`) : c'est la voie mesurée sur le lot n°45 (#36417).
- **Les quatre autres pages** n'avaient aucune fiche : la fiche naît dans la branche de grain, avec python + csharp et l'attestation mesurée de livraison (empreintes C# comprises). Le jumeau Rust de ces quatre pages n'est **pas** inscrit au registre : il est sur `main` sans fiche, avant cette PR, et cette PR ne le modifie pas.

## Ce qui n'est pas mesuré

- **La forme des nombres** : le jumeau C# imprime les formes du .NET (trois chiffres à l'exposant, séparateurs de la culture du noyau) ; elles ne sont pas comparées ici, octet pour octet, à celles du Python. Le rejeu compare le C# rejoué aux sorties C# du tapis.
- **Les exercices deviennent des stubs compilables sans solution** : c'est ce que les specs du lot exigent.

## Deux gardes rouges, lues sur deux arbres

Sur l'arbre de la série, `check_notebook_nav_chain.py` et `check_notebook_navlinks.py` sortent en rouge. Elles ont été rejouées dans un **second worktree posé sur `origin/main` avec le même cône clairsemé** (six dossiers, lus et comparés) :

- **`check_notebook_navlinks.py`** : sorties identiques octet pour octet sur les deux arbres.
- **`check_notebook_nav_chain.py`** : rouge sur les deux arbres, **82 constats communs** ; la série en ajoute **un**. Le jumeau C# de Lean-47 porte, comme ses jumeaux Python et Rust, un lien vers `SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-Python.ipynb` ; les deux jumeaux déjà sur `main` sont signalés au même endroit pour la même cible. La cible **existe sur `origin/main`** (lue par `git ls-tree`) ; le lien lit « 404 » parce que son dossier est hors du cône de travail.

Les autres portes du dépôt sont vertes sur l'arbre de la série : densité pédagogique, hiérarchie md, rendu des liens, forme des README, chemins cités, code non commenté, effondrement des sorties, perte de contenu md sur les cinq jumeaux Python, orphelins d'attestation (6 attestations lues, 0 orpheline).
🤖 Generated with [Claude Code](https://claude.com/claude-code)
