Lot « C# · vllm n°42 » — cinq jumeaux C# (noyau `.net-csharp`, **bibliothèque standard .NET seule**) : des carnets Python qui ont un jumeau Rust sur `origin/main` et **aucun** jumeau C#.

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire 8271581812 — ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean — Schwarz en dimension 3 : une positivité formalisée, quatre étapes à corriger

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-Python.ipynb`

- spec en commentaire 8271582929 — Argumentation-06g-Evidences-Residuelles — Évidences résiduelles : présence, identification et révision sous hypothèses

  Cible : `MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/Argumentation-06g-Evidences-Residuelles-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/Argumentation-06g-Evidences-Residuelles-Python.ipynb`

- spec en commentaire 8271583986 — Lean-47-Ultrafiltres-Tao-Sheydvasser — Ultrafiltres : de Tao à Sheydvasser, et ce que Lean en porte déjà

  Cible : `MyIA.AI.Notebooks/SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser-Python.ipynb`

- spec en commentaire 8271584990 — GOL-10-Fractran — FRACTRAN : calculer avec des fractions

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-10-Fractran-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-10-Fractran-Python.ipynb`

- spec en commentaire 8271627269 — LANGLANDS-07-chabauty-kim-iwasawa — Chabauty–Kim : l'inégalité dimensionnelle par Iwasawa non commutative

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-07-chabauty-kim-iwasawa-Python.ipynb`

**Choix, mesuré le 01/01 sur `origin/main` (clone en lecture seule `D:/Production/nbcoder/coursia-tapis`, HEAD `16f908959`)**

- Départ : les pages qui portent un jumeau `-Rust.ipynb` et **aucun** jumeau `-CSharp.ipynb` sous le même nom de base (présence/absence vérifiées par l'API `contents` sur `main`, pas par un census réutilisé). **Douze candidates examinées une à une** : **3 déjà revendiquées** par d'autres lanes, **4 libres écartées** pour une raison mesurée chacune, **5 retenues**.
- **Balayage de revendication** (outil porté `nb_coder_claim_scan.py`, PR jsboige/jsboige-mcp-servers#2585 : nom exact du fichier cible, **corps et commentaires** des issues et PR ouvertes) : `InformationTheory-04-Codes-Correcteurs-Modernes` est **prise** par `myia-po-2028:claudish`, `Echelles-09-Horizons-Cosmologiques` et `Complexity-03q-Strassen-Dualite-Conique-Tripode` sont **prises** par `myia-po-2025:roo-extensions` — aucun des trois n'est visible dans les titres ou les corps seuls. Les cinq retenues sont **libres** (`free`).
- **Écartées, chacune pour une raison mesurée** : `Audio-06-3-Diffusion-Comparison-A-vs-B` (sa seule cellule de code affiche un dictionnaire de mesures recopiées à la main d'autres carnets — rien à calculer, une spec n'aurait rien à exiger) ; `NOMBRES-01` (alarme réseau au relevé automatique) ; `QC-Py-Cloud-04-MeanReversion` et `QC-Py-Cloud-14-DualMomentum` (alarme aléa au relevé automatique).
- Profils mesurés : `ANALYSE-18` 29 cellules, 8 de code (17 lignes de sortie commitées, 3 exercices) ; `Argumentation-06g` 28 cellules, 9 de code (33 lignes de sortie, 3 exercices) ; `Lean-47` 33 cellules, 9 de code (74 lignes de sortie, 3 exercices) ; `GOL-10` 36 cellules, 13 de code (56 lignes de sortie, 3 exercices) ; `LANGLANDS-07` 34 cellules, 16 de code (147 lignes de sortie, 4 exercices). **Aucune alarme** au relevé automatique (figure, aléa, disque, réseau, horloge) sur les cinq — chaque spec le **revérifie cellule par cellule** avant d'écrire « sans objet » ; sans alarme, **aucune ligne de tolérance** n'est nécessaire. `GOL-10` compte des **pas** (cellules 28 et 30 : `263/10000`, `9953/10000`, `10000/10000` — dénombrements exacts, pas des durées).

**Ce que portent les cinq specs**

- Amorce du spécifieur **exécutée avant l'envoi au codeur** sur le siège ai-01 (SDK .NET 10.0.116, `dotnet-interactive` 1.0.712001, runtime .NET 10.0.16, culture invariante) : les sorties annoncées sont **observées**, pas recopiées.
- Bibliothèque standard .NET seule : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucun Lean, aucune lecture de fichier, aucun tirage, aucune figure.
- **Formes imprimées (règle du coordinateur, 31/12)** : les **nombres et les verdicts sont ceux du Python, la mise en page est celle de C#**. Un `true` C#, un `record` ou un rendu propre à .NET s'affiche tel quel : le jumeau **n'imprime pas** les formes Python, aucune classe utilitaire ne sert à les imiter. Une valeur attendue vient d'une **seconde route calculée** ou d'une propriété mathématique, jamais d'une constante recopiée d'une sortie Python. La fonction reste dans la cellule dont le texte l'explique.
- Les cellules d'exercice de la source deviennent des **stubs compilables** portant `// TODO etudiant` et rendant `null` (jamais `0`, jamais une solution) ; les consignes nomment des **objets C#**, jamais une API Python ; aucun littéral Python ne subsiste dans un commentaire C#.
- Culture invariante explicite à chaque formatage ; les identifiants de la source qui sont des identifiants C# valides sont conservés ; les liens entrants reprennent la forme du lien `[jumeau Rust]` de la même barre ; la parité vit **hors** du carnet (attestation de paire), jamais en assertions contre la sortie Python.
- Si la source utilise `fractions.Fraction` : un type `Fraction` **nouveau** (`BigInteger` + PGCD retiré à la construction, dénominateur positif), conversion vers `double` **écrite à la main** (arrondi correct au plus proche comme `float(Fraction)`, jamais `(double)num / (double)den` naïf).

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
