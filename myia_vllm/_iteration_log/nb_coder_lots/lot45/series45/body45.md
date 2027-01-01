Grain: MED/notebook-dotnet — lane myia-ai-01:vllm — prev: MED/notebook-dotnet #35362

Refs #36404

## Ce que fait la PR

Les deux jumeaux C# approuvés du lot C# n°45 (issue `jsboige/CoursIA#36404`), livrés en série.

- `ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb` : carnet neuf, 27 cellules dont 8 de code.
- `Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb` : carnet neuf, 23 cellules dont 8 de code.

12 fichiers :

1. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb` — neuf (27 cellules, 8 de code)
2. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-Python.ipynb` — navigation : lien « jumeau C# » (cellules 0 et 26)
3. `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/README.md` — ligne « jumeau C# »
4. `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb` — neuf (23 cellules, 8 de code)
5. `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb` — navigation : lien « jumeau C# » (cellule 0)
6. `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/README.md` — ligne « jumeau C# »
7. `scripts/notebook_tools/twin_pairs.d/analyse-16-krzyz-coefficient-conjecture.yaml` — inscription du côté C# (chemin, moteur, entrée) et écart de livraison
8. `scripts/notebook_tools/twin_pairs.d/analyse-16-krzyz-coefficient-conjecture/0002-2027-01-01-myia-ai-01-vllm.yaml` — rescelle du harnais (lien « jumeau C# »)
9. `scripts/notebook_tools/twin_pairs.d/analyse-16-krzyz-coefficient-conjecture/0003-2027-01-01-myia-ai-01-vllm.yaml` — attestation de première main
10. `scripts/notebook_tools/twin_pairs.d/echelles-08-temperature-echelles-thermiques.yaml` — inscription du côté C# (chemin, moteur, entrée) et écart de livraison
11. `scripts/notebook_tools/twin_pairs.d/echelles-08-temperature-echelles-thermiques/0002-2027-01-01-myia-ai-01-vllm.yaml` — rescelle du harnais (lien « jumeau C# »)
12. `scripts/notebook_tools/twin_pairs.d/echelles-08-temperature-echelles-thermiques/0003-2027-01-01-myia-ai-01-vllm.yaml` — attestation de première main

## Vérifications

- **Critique indépendant** : `approve` sur les deux grains, sans constat ; pour Echelles-08, le second tour corrige les trois constats du premier (signe `+` de l'incertitude relative, contrôle « fraction < 1 » sur les 301 points, séparateurs de navigation échappés).
- **Rejeu local** dans un noyau `.net-csharp` neuf sur ce siège : 8 cellules de code par carnet, 0 erreur, **sorties identiques à celles du tapis** (0 différence, cellule par cellule).
- **Portes du harnais** jouées en local sur le jumeau rejoué : 17/17 vertes pour ANALYSE-16, 18/18 vertes pour Echelles-08 (porte `figure-lost` comprise).
- **`check_twin_parity.py --check`** sur les deux paires : `OK=1 DRIFT=0 MISSING=0 NUMBERING-DRIFT=0` pour chacune.
- **Portes du dépôt** (chaîne de navigation, liens de navigation, densité pédagogique, hiérarchie md, rendu des liens, forme des README, chemins cités, code non commenté, effondrement des sorties, perte de contenu md, orphelins d'attestation) : vertes sur l'arbre de la série.

## Ce qui n'est pas mesuré

- **La forme des nombres** : le jumeau C# imprime les formes du .NET (`5.7e-07` sans signe `+`, notation de l'exposant du noyau) ; elles ne sont pas identiques, octet pour octet, à celles du Python. L'écart est déclaré dans la fiche de paire.
- **Les tirages aléatoires** diffèrent d'un côté à l'autre : la marge `p - w` de la règle de Born vaut 0,0003 côté Rust, 0,0015 côté Python, 0,0046 côté C#, et reste strictement positive ; l'écart à la règle lui-même reste identique (1,11e-16) sur les trois côtés.
- Les trois exercices de chaque page deviennent des **stubs compilables sans solution** : c'est la spec qui l'exige, pas une économie.


## Deux gardes rouges, prouvés hérités de `main`

Sur l'arbre de la série, `check_notebook_nav_chain.py` et `check_notebook_navlinks.py` sortent en rouge. Rejoués dans un **second worktree sur `origin/main` avec le même cône clairsemé**, ils rendent des sorties **identiques octet pour octet** : les liens signalés pointent vers `SymbolicAI/Lean/…`, hors du cône de travail, et les carnets `Lean-19b/19c` sont inatteignables depuis ce cône. Les dix autres portes du dépôt sont vertes.
🤖 Generated with [Claude Code](https://claude.com/claude-code)
