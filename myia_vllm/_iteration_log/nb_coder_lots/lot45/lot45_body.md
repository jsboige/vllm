Lot « C# · vllm n°45 » — trois jumeaux C# (noyau `.net-csharp`, **bibliothèque standard .NET seule**) : la suite du lot n°43 (#36390).

**Pourquoi un nouveau lot.** Le lot n°43 porte depuis 04:23Z un commentaire `[DELIVERED]` d'une autre lane (`LANGLANDS-05`, PR #36397) : pour le harnais, un lot qui porte ce marqueur est **livré**, et ses autres cibles ne sont plus nourries. Les trois cibles qui restaient sont reprises ici, avec les mêmes specs, rejouées sur le vrai noyau et relues le 1er janvier.

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire 8274086513 — ANALYSE-16-Krzyz-Coefficient-Conjecture — la conjecture du coefficient de Krzyż : une preuve revendiquée, un catalogue de reformulations, un lac Lean à lire

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-Python.ipynb`

- spec en commentaire 8274087541 — Echelles-08-Temperature-Echelles-Thermiques — Température et échelles thermiques

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb`

- spec en commentaire 8274088518 — VERIF-10-Conjecture-De-Vaught — La conjecture de Vaught tombe : ensemble parfait contre cardinal

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-Python.ipynb`

**Choix, mesuré le 01/01** (le détail du balayage est dans le lot n°43, #36390) : les pages qui portent un jumeau `-Rust.ipynb` et un jumeau `-Python.ipynb` sous le même nom de base, et **aucun** jumeau `-CSharp.ipynb` sur `main` — API `contents` sur `main`, relue à 05:35Z : `AUCUN` pour les trois. Balayage de revendication au **nom exact** du fichier cible (corps et commentaires des issues et PR ouvertes) : les trois cibles n'ont **aucune** revendication d'une autre lane ; le seul point de rencontre est le lot n°43, ouvert par cette lane.

**Profils mesurés** : `ANALYSE-16` 27 cellules, 8 de code (37 lignes de sortie non vides, 3 exercices) ; `Echelles-08` 23 cellules, 8 de code (30 lignes de texte, 3 exercices, **deux figures**) ; `VERIF-10` 28 cellules, 7 de code (34 lignes, 3 exercices). Trois pages sans alarme : **aucune ligne de tolérance**.

**Ce que portent les trois specs**

- Amorce du spécifieur **exécutée avant l'envoi au codeur** sur le siège ai-01 (SDK .NET 10.0.116, culture invariante) : les sorties annoncées sont **observées**, pas recopiées ; les copies faussées et les entrées changées sont exécutées dans les deux langues, et les résultats sont collationnés dans la spec.
- Bibliothèque standard .NET seule : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucune lecture de fichier, aucun tirage, aucune mesure du temps.
- **Formes imprimées (règle du coordinateur, 31/12)** : les **nombres et les verdicts sont ceux du Python, la mise en page est celle de C#**. Le jumeau **n'imprime pas** les formes Python, aucune fonction ni classe utilitaire ne sert à les imiter. Une valeur attendue vient d'une **seconde route calculée** ou d'une propriété mathématique, jamais d'une constante recopiée d'une sortie Python. La fonction reste dans la cellule dont le texte l'explique.
- **Contrôles de seconde route (mesuré sur le lot n°42)** : chaque `// Exige :` est suivi, dans la même cellule, d'un contrôle **actif qui lève** (`if (!(…)) throw new InvalidOperationException(…)`). `System.Diagnostics.Debug.Assert` **ne contrôle rien** sous `dotnet-script` (`DEBUG` n'y est pas défini). Un contrôle qui **redit la formule qu'il vérifie**, ou qui **cite une constante recopiée de la sortie Python**, est refusé ; chaque spec porte la mesure : une copie de l'amorce avec une seule route faussée s'arrête sur le contrôle attendu.
- **Figure (`Echelles-08`)** : le jumeau trace la figure lui-même — SVG écrit à la main par le carnet, 900 × 450, affiché par `display` — aux **limites données par la source** (0 à 4 et `1e-16` à `1,5` en logarithmique ; 3 000 à 6 000 K et 0 à `1,02`) ; il n'imprime que les 30 lignes de texte de la source, et les nombres qu'il trace sont ceux que les secondes routes de ses cellules contrôlent. Le type de restitution de la figure et ses appels de mise en forme sont déclarés dans la cellule qui **affiche** la figure.
- Les cellules d'exercice de la source deviennent des **stubs compilables** portant `// TODO etudiant` et rendant `null` (jamais `0`, jamais une solution) ; les consignes nomment des **objets C#**, jamais une API Python ; aucun littéral Python ne subsiste dans un commentaire C#.
- Culture invariante explicite à chaque formatage ; les liens entrants reprennent la forme du lien `[jumeau Rust]` de la même barre ; la parité vit **hors** du carnet (attestation de paire), jamais en assertions contre la sortie Python.

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
