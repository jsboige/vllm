[SPEC-DRAFT] VERIF-10-Conjecture-De-Vaught : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-CSharp.ipynb`

Spec portage C# -- VERIF-10-Conjecture-De-Vaught — La conjecture de Vaught tombe : ensemble parfait contre cardinal (lot C# · vllm n°45)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36404

## Objet

Jumeau C# du carnet VERIF-10 : deux formulations de la conjecture de Vaught, le jouet combinatoire d'arbres binaires, le contrôle textuel de la déclaration de provenance Hexagon et la restitution des mesures citées sur les deux dépôts Lean. La source contient 28 cellules, dont 4 cellules de démonstration exécutées (3, 6, 9, 12) et 3 exercices (20, 22, 24), mesurés dans le JSON du carnet. Sa seule racine d'import est `itertools` (`product`, cellule 6) ; elle n'appelle pas de réseau et ne lit pas de fichier. Aucun tirage aléatoire, aucune figure ni mesure du temps n'apparaît dans les cellules de code lues.

La difficulté propre est de conserver la distinction entre **données citées** (les chaînes de cardinaux, les marqueurs de la déclaration et les mesures intégrées au carnet) et les valeurs calculées (verdicts, hauteurs, positions, longueur, différences et totaux). Les sorties C# de l'amorce sont identiques ligne par ligne aux sorties enregistrées dans la source, y compris les verdicts rendus par .NET (`False`/`REFUTEE`) et les alignements calculés en culture invariante.

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-Python.ipynb` (28 cellules : 21 markdown et 7 de code, mesurées dans le JSON).
- Jumeau Rust, modèle de portage lu cellule par cellule et présent à HEAD `dbaee2537d7416d753c74e4edf5d6aac8af37ae8` du clone lu (blob `6ab58d6686f60be9d0d1d22dace6b27343666dbf`) : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-Rust.ipynb`.
- Cible C# à créer : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-CSharp.ipynb`.
- Noyau attendu : `.net-csharp` ; garder 28 cellules, les mêmes indices et types que la source.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 0 | `# VERIF-10 — La conjecture de Vaught tombe : ensemble parfait contre cardinal` | titre / navigation | Reprendre la cellule source entière ; dans sa barre de navigation, insérer immédiatement après le lien `[jumeau Rust](VERIF-10-Conjecture-De-Vaught-Rust.ipynb)` le séparateur « espace, barre verticale, espace » puis le lien `[jumeau C#](VERIF-10-Conjecture-De-Vaught-CSharp.ipynb)` ; rien d'autre ne change dans cette cellule. |
| 3 | `# Comptabilite symbolique des deux formulations de la conjecture de Vaught.` | démonstration | Constantes `ALEPH_0`, `ALEPH_1`, `ALEPH_2`, fonctions `cardinale_est_refutee` et `parfaite_est_refutee`, les deux régimes et leurs deux verdicts ; conserver la mise en colonnes. |
| 6 | `from itertools import product` | démonstration / arbre fini | `arbre_binaire_complet`, `arbre_peigne` et `hauteur_parfaite` avec des collections BCL ; énumérer les deux enfants et calculer la hauteur depuis les feuilles. |
| 9 | `# Declaration de provenance de la note Hexagon, reconstituee depuis le PDF archive` | démonstration / contrôle textuel | Chaîne `DECLARATION`, liste `MARQUEURS`, positions, nombre de caractères, comparaison PDF/page HTML et détail des différences ; compter les points de code Unicode. |
| 12 | `# Mesures des deux depots Lean : releve du dossier (avant re-mesure) et re-mesure` | démonstration / tableau de données | Les deux lignes de mesures et leurs totaux ; le relevé manquant reste une valeur nullable, affichée `non relevé`. |
| 20 | `# TODO etudiant (exercice 1) : completer \`verdicts\`.` | exercice | Squelette compilable `verdicts` à retour nullable, `// TODO etudiant`, puis `null` et la ligne de sortie d'exercice. |
| 22 | `# TODO etudiant (exercice 2) : ecrire la fonction recursive.` | exercice | Squelette compilable `contient_sous_arbre_parfait`, `// TODO etudiant`, puis `null` et la ligne de sortie d'exercice. |
| 24 | `# TODO etudiant (exercice 3) : remplir le dictionnaire \`statuts\`.` | exercice | `maillons` conservé, dictionnaire nullable `statuts` non rempli, `// TODO etudiant`, puis `null` représenté par la branche de sortie d'exercice. |

Les 21 cellules markdown restantes sont reprises sans modification de structure. Dans les consignes des exercices, remplacer les constructions Python par les objets C# présents (`List`, tuples, `HashSet<string>`, `Dictionary`, `null`) ; conserver les noms valides `verdicts`, `cardinale_est_refutee`, `parfaite_est_refutee`, `hauteur_parfaite`, `contient_sous_arbre_parfait`, `maillons` et `statuts`. Le jumeau Rust a été lu : son code confirme les mêmes trois exercices et quatre démonstrations. Sa cellule 0, mesurée, garde la ligne de navigation du Python en **remplaçant** le lien `[jumeau Rust](VERIF-10-Conjecture-De-Vaught-Rust.ipynb)` par `[Python — source du portage](VERIF-10-Conjecture-De-Vaught-Python.ipynb)`, sans ligne de provenance séparée, et sa ligne `**Kernel**` dit « Rust (`rust`, evcxr) — bibliothèque standard seule ». Dans le futur jumeau C#, faire de même : la barre de navigation du Python (cellule 0) avec `[Python — source du portage](VERIF-10-Conjecture-De-Vaught-Python.ipynb)` à la place du lien Rust, et une ligne `**Kernel**` disant « C# (`.net-csharp`) — bibliothèque standard seule ; ce carnet ne compile rien en Lean ; il lit, distingue et commente des sources publiées ». Ne pas modifier le jumeau Rust. Le README mesuré porte la page en ligne 18 ; après livraison, ajouter à cette ligne ` · [jumeau C#](VERIF-10-Conjecture-De-Vaught-CSharp.ipynb)` après le lien Rust, sans déplacer ni ajouter de ligne.

## Amorce du spécifieur

Amorce exécutée par `dotnet-script`, SDK .NET 10.0.116, culture invariante. Elle utilise seulement la BCL ; les noms de haut niveau restent dans les cellules qui les expliquent. Le rendu des chaînes formatées passe explicitement par `CultureInfo.InvariantCulture`. Pas de type `Fraction` nécessaire : cette page manipule des étiquettes et des nombres entiers ordinaires, pas des fractions rationnelles.

### Sortie observée

```text
Exemple : spectre = ℵ₁, ensemble parfait = False
hypothese sur le continu | formulation cardinale     | formulation parfaite
----------------------------------------------------------------------------------
CH  : 2^ℵ₀ = ℵ₁          | non refutee par cet exemple | REFUTEE
¬CH : 2^ℵ₀ = ℵ₂          | REFUTEE                   | REFUTEE
arbre                            | noeuds | hauteur parfaite
--------------------------------------------------------------
binaire complet, profondeur 3    |     15 |                3
peigne, profondeur 7             |     15 |                1
peigne, profondeur 15            |     31 |                1
position    90 : December 11th
position   108 : December 13th
position   404 : primarily generated by ChatGPT
position   448 : most significant involvement
position  1243 : produced by ChatGPT with only slight edits
position  1508 : cameronfreer/vaught-conjecture-counterexample
position  1614 : MatthewHT/Vaughts-conjecture
longueur de la declaration citee : 1644 caracteres
ecarts PDF -> page HTML : 1
  position 453 : PDF 's' contre page HTML ' '
cameronfreer/vaught-conjecture-counterexample
  relevé du dossier : 891 fichiers .lean, 972 entrées d'arbre, 2 étoiles
  re-mesuré 14/12   : 903 fichiers .lean, 982 entrées d'arbre, 3 étoiles
  tête f5e0bb9d poussée 2026-12-14T17:12:58Z ; Lean v4.36.0-rc1
  licence : Apache-2.0 (LICENSE a la racine)
MatthewHT/Vaughts-conjecture
  relevé du dossier : 229 fichiers .lean, non relevé entrées d'arbre, 0 étoiles
  re-mesuré 14/12   : 229 fichiers .lean, 266 entrées d'arbre, 3 étoiles
  tête b8573d41 poussée 2026-12-14T03:25:36Z ; Lean 4.36.0
  licence : GitHub: null ; lean/README.md: Apache-2.0 code seul
total des fichiers .lean : dossier = 1120, re-mesure = 1132
Exercice a completer
Exercice a completer
Exercice a completer
```

**Entrée changée (mesuré)** : `spectre = ALEPH_2` à la place de `ALEPH_1` en cellule 3 — trois lignes bougent (la ligne d'exemple et les deux lignes de régime) et les contrôles tiennent encore (code de retour 0, rien sur stderr) ; les 31 autres lignes ne bougent pas.

## Acceptation

- **Équivalence mesurée** : extraction des sorties JSON source, cellule par cellule, comparée à l'exécution de l'amorce ; cellules 3, 6, 9, 12, 20, 22 et 24 : toutes leurs lignes sont identiques, 34/34 au total.
- **Seconde route** : les quatre cellules de démonstration portent chacune un commentaire `// Exige :` immédiatement suivi d'un `if` actif qui lève `InvalidOperationException` (`System.Diagnostics.Debug.Assert` ne contrôle rien sous `dotnet-script`). Aucune ne redit la formule qu'elle vérifie, aucune ne compare à une constante recopiée de la sortie Python. Cellule 3 : propriétés des deux formulations sur les trois spectres de la page et dans chaque régime (un contre-exemple qui réfute cardinalement réfute aussi par la formulation parfaite s'il n'a pas d'ensemble parfait ; un ensemble parfait présent ou un spectre dénombrable ne réfute jamais ; l'exemple affiché réfute cardinalement autant de régimes que de continus différents de son spectre). Cellule 6 : nombre de mots des arbres par la somme des niveaux, et hauteur par la programmation dynamique comparée à un parcours récursif indépendant. Cellule 9 : positions et longueur recomptées en points de code Unicode (texte ASCII pur), ordre des dates, et différences PDF/page HTML recoupées par segments (hors de la phrase remplacée les deux textes sont identiques ; chaque écart rapporté tombe dans la phrase, sur un caractère qui diffère). Cellule 12 : l'écart des deux totaux égale la somme des écarts par dépôt ; la colonne formatée des entrées d'arbre du dossier a toutes ses valeurs distinctes et contient la valeur absente.
- **Contrôle actif** (mesuré le 1er janvier) : quatre copies de l'amorce, chacune avec une seule entrée faussée, s'arrêtent sur le contrôle de leur cellule — cellule 3 (l'implication des deux formulations inversée) : `System.InvalidOperationException: Contrôle des deux formulations échoué`, après 3 lignes imprimées ; cellule 6 (un peigne de profondeur 8 à la place de 7) : `Contrôle des arbres binaires échoué`, après 7 lignes ; cellule 9 (la phrase de la page HTML rendue identique à celle du PDF) : `Contrôle textuel de provenance échoué`, après 10 lignes ; cellule 12 (la somme des écarts privée du retrait des relevés) : `Contrôle des mesures de dépôts échoué`, après 20 lignes. L'amorce intacte s'exécute sans erreur (code de retour 0, rien sur stderr) et imprime ses 34 lignes.
- **Sorties et idiomes** : garder les verdicts et nombres de la source ; les booléens et autres formes composées suivent .NET, sans classe ou fonction qui imite la représentation Python. Aucun nombre de sortie n'est fixé comme valeur attendue dans un contrôle.
- **Exercices** : les cellules 20 et 22 gardent les fonctions nommées par la source et retournent `null`; cellule 24 garde le dictionnaire de l'exercice non rempli. Le fichier d'amorce contient six `// TODO etudiant`, soit deux par exercice, et les trois sorties `Exercice a completer`. Aucun indice ni solution ne doit être ajouté.
- **Structure** : 28 cellules, 7 cellules de code, mêmes indices et types ; fonctions dans leur cellule explicative ; pas d'ajout ou retrait de cellule. Aucun commentaire C# ne conserve un littéral de langage Python.
- **Nullable** : les annotations de références nullables sont dans les cellules d'exercice précédées de `#nullable enable` ; aucune sortie `CS8632`.
- **Culture** : poser `DefaultThreadCurrentCulture` et `DefaultThreadCurrentUICulture` sur `InvariantCulture` au début ; formatages explicites en culture invariante.
- **Périmètre et alarme** : pas de figure, hasard, lecture de fichier, réseau appelé ni mesure du temps dans le code source observé ; règles d'échelle et de tolérance sans objet. Les appels GitHub décrits par les commentaires de cellule 12 sont des données de sortie codées dans la cellule, pas un appel réseau exécuté.
- **Fiche de paire** : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, engines Python « bibliothèque standard seule » et C# « bibliothèque standard .NET seule », `implementation_independence: independent-rewrite`. Dans `known_differences`, nommer les formes .NET et le remplacement des collections de mots par des collections BCL.
- **Empreintes mesurées** : blob source `4cf24679cdbedf329774d78d6938a1127e887a69` ; commit d'introduction `e5aa5b456834048c3ad115860405acf34201846d` ; arbre de ce commit `b6856f08365da33f5b66caa561e226931791fe5a`.

---

*Inventaire et sorties établis à partir du JSON du carnet source et du jumeau Rust lus cellule par cellule ; valeurs d'identification mesurées par Git en lecture seule. La spec n'affirme pas que le jumeau C# a été créé ni que les liens entrants ont déjà été modifiés.*