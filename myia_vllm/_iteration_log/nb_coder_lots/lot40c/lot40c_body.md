Lot « C# · vllm n°40 » — trois jumeaux C# (noyau `.net-csharp`, bibliothèque standard .NET seule) pour la route de parité C# : des carnets Python qui ont un jumeau Rust sur `origin/main` et aucun jumeau C#.

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire 8243105311 — Humor-01 — Détection d'humour : le problème, binaire contre typologie mécanique

  Cible : `MyIA.AI.Notebooks/GenAI/HumorDetection/Humor-01-humor-intro-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/GenAI/HumorDetection/Humor-01-humor-intro-Python.ipynb`

- spec en commentaire 8243107795 — VERIF-05 — Cohérence et témoin : de Finetti construit le livre qui paie, vNM légitime l'affine

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-05-Coherence-et-Temoin-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-05-Coherence-et-Temoin-Python.ipynb`

- spec en commentaire 8243110000 — AIEngine-03b — Auditer un formulaire conditionnel : l'état que vous ne voyez pas

  Cible : `MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/03-Functional/03-2-Forms/AIEngine-03b-Auditer-un-formulaire-conditionnel-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/03-Functional/03-2-Forms/AIEngine-03b-Auditer-un-formulaire-conditionnel-Python.ipynb`

**Choix, mesuré le 31/12 sur `origin/main` (arbre `0d502c30deae`)**

- Départ : les pages qui portent un jumeau `-Rust.ipynb` et aucun `-CSharp.ipynb` sous le même nom de base.
- Trois prises : `Humor-01` (20 cellules, 7 de code, `collections` seule), `VERIF-05` (23 cellules, 8 de code, `fractions` et `itertools`), `AIEngine-03b` (36 cellules, 9 de code, `collections` et `math`). Chacune a son jumeau Rust sur `origin/main` et aucun jumeau C# (mesuré) ; aucune ne trace de figure, ne tire au hasard, ne lit de fichier, n'appelle le réseau (mesuré, cellule par cellule).
- Recherche de revendication relue à 03:26:47Z : les trois noms `-CSharp` sont libres (aucune issue ni PR ouverte ne les cite).

**Ce que portent les trois specs**

- Amorce du spécifieur EXÉCUTÉE avant l'envoi au codeur, sous `.net-csharp` sur le siège ai-01, le 31/12 : SDK .NET 10.0.116, dotnet-interactive 1.0.712001, runtime .NET 10.0.16, culture forcée à invariante.
- Bibliothèque standard .NET seule : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucun Lean, aucune lecture de fichier, aucun tirage, aucune figure.
- `Humor-01` : le compte par forme (`collections.Counter`) devient un comptage manuel en BCL qui conserve l'ordre d'apparition ; les formes imprimées sont celles de la source (`True`/`False`, `{'pun': 2, 'sociale': 3, 'topical': 2}`, `(True, 'pun')`, `Exercice a completer` sans accent).
- `VERIF-05` : la source calcule en arithmétique exacte (`fractions.Fraction`) → un type `Fraction` nouveau (`BigInteger` + PGCD) et deux fonctions de forme (`Str()`, `Repr()`) ; le balayage de 390 625 combinaisons est énuméré par le jumeau et le compte « 390,625 » est formaté, jamais recopié.
- `AIEngine-03b` : les `repr` de Python (`('true',)`, `('in', 'genre', ('prose', 'essai'))`, un dictionnaire) sont reconstruits par un formateur `Py` et par le `ToString()` du `record Condition` ; les trois fonctions du moteur gardent le nom de la source (`condition_satisfaite`, `enumerer_chemins`, `cout_llm`).

**Règles que les trois specs répètent** : culture invariante explicite à chaque formatage ; un stub d'exercice compile, s'exécute, porte `// TODO etudiant` et rend `null` ; aucune constante recopiée d'une sortie Python ; les formes imprimées sont celles de la source ; le lien entrant reprend la forme du lien `[jumeau Rust]` de la même barre (pour `AIEngine-03b`, dont la barre porte `**Jumeau Rust** : [jumeau Rust](…)`, le lien C# prend cette forme à la suite).

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. La réservation est posée une fois, sur cette issue, et nomme chaque cible ; `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
