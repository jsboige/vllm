[SPEC-DRAFT] VERIF-10-Conjecture-De-Vaught : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-CSharp.ipynb`

Spec portage C# -- VERIF-10-Conjecture-De-Vaught — La conjecture de Vaught tombe : ensemble parfait contre cardinal (lot C# · vllm n°42)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36382

## Objet

Jumeau C# du carnet VERIF-10 : deux formulations de la conjecture de Vaught, le jouet combinatoire d'arbres binaires, le contrôle textuel de la déclaration de provenance Hexagon et la restitution des mesures citées sur les deux dépôts Lean. La source contient 30 cellules, dont 4 cellules de démonstration exécutées (3, 6, 9, 12) et 3 exercices (20, 22, 24), mesurés dans le JSON du carnet. Sa seule racine d'import est `itertools` (`product`, cellule 6) ; elle n'appelle pas de réseau et ne lit pas de fichier. Aucun tirage aléatoire, aucune figure ni mesure du temps n'apparaît dans les cellules de code lues.

La difficulté propre est de conserver la distinction entre **données citées** (les chaînes de cardinaux, les marqueurs de la déclaration et les mesures intégrées au carnet) et les valeurs calculées (verdicts, hauteurs, positions, longueur, différences et totaux). Les sorties C# de l'amorce sont identiques ligne par ligne aux sorties enregistrées dans la source, y compris les verdicts rendus par .NET (`False`/`REFUTEE`) et les alignements calculés en culture invariante.

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-Python.ipynb` (30 cellules ; 7 cellules de code, mesurées dans le JSON).
- Jumeau Rust, modèle de portage lu cellule par cellule et présent à HEAD : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-Rust.ipynb`.
- Cible C# à créer : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-CSharp.ipynb`.
- Noyau attendu : `.net-csharp` ; garder 30 cellules, les mêmes indices et types que la source.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 0 | `# VERIF-10 — La conjecture de Vaught tombe : ensemble parfait contre cardinal` | titre / navigation | Reprendre la cellule source entière ; dans sa barre de navigation, ajouter ` | [jumeau C#](VERIF-10-Conjecture-De-Vaught-CSharp.ipynb)` immédiatement après le lien `[jumeau Rust](VERIF-10-Conjecture-De-Vaught-Rust.ipynb)`. |
| 3 | `# Comptabilite symbolique des deux formulations de la conjecture de Vaught.` | démonstration | Constantes `ALEPH_0`, `ALEPH_1`, `ALEPH_2`, fonctions `cardinale_est_refutee` et `parfaite_est_refutee`, les deux régimes et leurs deux verdicts ; conserver la mise en colonnes. |
| 6 | `from itertools import product` | démonstration / arbre fini | `arbre_binaire_complet`, `arbre_peigne` et `hauteur_parfaite` avec des collections BCL ; énumérer les deux enfants et calculer la hauteur depuis les feuilles. |
| 9 | `# Declaration de provenance de la note Hexagon, reconstituee depuis le PDF archive` | démonstration / contrôle textuel | Chaîne `DECLARATION`, liste `MARQUEURS`, positions, nombre de caractères, comparaison PDF/page HTML et détail des différences ; compter les points de code Unicode. |
| 12 | `# Mesures des deux depots Lean : releve du dossier (avant re-mesure) et re-mesure` | démonstration / tableau de données | Les deux lignes de mesures et leurs totaux ; le relevé manquant reste une valeur nullable, affichée `non relevé`. |
| 20 | `# TODO etudiant (exercice 1) : completer \`verdicts\`.` | exercice | Squelette compilable `verdicts` à retour nullable, `// TODO etudiant`, puis `null` et la ligne de sortie d'exercice. |
| 22 | `# TODO etudiant (exercice 2) : ecrire la fonction recursive.` | exercice | Squelette compilable `contient_sous_arbre_parfait`, `// TODO etudiant`, puis `null` et la ligne de sortie d'exercice. |
| 24 | `# TODO etudiant (exercice 3) : remplir le dictionnaire \`statuts\`.` | exercice | `maillons` conservé, dictionnaire nullable `statuts` non rempli, `// TODO etudiant`, puis `null` représenté par la branche de sortie d'exercice. |

Les 23 cellules markdown restantes sont reprises sans modification de structure. Dans les consignes des exercices, remplacer les constructions Python par les objets C# présents (`List`, tuples, `HashSet<string>`, `Dictionary`, `null`) ; conserver les noms valides `verdicts`, `cardinale_est_refutee`, `parfaite_est_refutee`, `hauteur_parfaite`, `contient_sous_arbre_parfait`, `maillons` et `statuts`. Le jumeau Rust a été lu : sa cellule 0 fournit la forme de retour Python et son code confirme les mêmes trois exercices et quatre démonstrations. Dans le futur jumeau C#, reprendre la ligne de navigation du Rust de cette page, plus la ligne séparée `**Python — source du portage** : [VERIF-10-Conjecture-De-Vaught-Python](VERIF-10-Conjecture-De-Vaught-Python.ipynb)`. Ne pas modifier le jumeau Rust. Le README mesuré porte la page en ligne 18 ; après livraison, ajouter à cette ligne ` · [jumeau C#](VERIF-10-Conjecture-De-Vaught-CSharp.ipynb)` après le lien Rust, sans déplacer ni ajouter de ligne.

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

## Acceptation

- **Équivalence mesurée** : extraction des sorties JSON source, cellule par cellule, comparée à l'exécution de l'amorce ; cellules 3, 6, 9, 12, 20, 22 et 24 : toutes leurs lignes sont identiques, 34/34 au total.
- **Seconde route** : les quatre cellules de démonstration portent chacune un commentaire `// Exige :` immédiatement suivi d'un `if` actif qui lève `InvalidOperationException`. Cellule 3 : formule logique alternative et verdict parfait ; cellule 6 : compte des niveaux et hauteur dynamique comparée à un parcours récursif indépendant ; cellule 9 : indices recomptés en points de code, ordre des dates, longueur et différence croisés par une deuxième route ; cellule 12 : sommes des deux colonnes recomptées par boucle indépendante et valeur absente préservée.
- **Contrôle actif** : copie séparée `VERIF-10_amorce_broken.csx`, une entrée de la route cardinale volontairement inversée ; son exécution s'arrête sur `System.InvalidOperationException: Contrôle des deux formulations échoué`. L'amorce intacte reste inchangée.
- **Sorties et idiomes** : garder les verdicts et nombres de la source ; les booléens et autres formes composées suivent .NET, sans classe ou fonction qui imite la représentation Python. Aucun nombre de sortie n'est fixé comme valeur attendue dans un contrôle.
- **Exercices** : les cellules 20 et 22 gardent les fonctions nommées par la source et retournent `null`; cellule 24 garde le dictionnaire de l'exercice non rempli. Le fichier d'amorce contient six `// TODO etudiant`, soit deux par exercice, et les trois sorties `Exercice a completer`. Aucun indice ni solution ne doit être ajouté.
- **Structure** : 30 cellules, 7 cellules de code, mêmes indices et types ; fonctions dans leur cellule explicative ; pas d'ajout ou retrait de cellule. Aucun commentaire C# ne conserve un littéral de langage Python.
- **Nullable** : les annotations de références nullables sont dans les cellules d'exercice précédées de `#nullable enable` ; aucune sortie `CS8632`.
- **Culture** : poser `DefaultThreadCurrentCulture` et `DefaultThreadCurrentUICulture` sur `InvariantCulture` au début ; formatages explicites en culture invariante.
- **Empreintes mesurées** : blob source `4cf24679cdbedf329774d78d6938a1127e887a69` ; commit d'introduction `e5aa5b456834048c3ad115860405acf34201846d` ; arbre de ce commit `b6856f08365da33f5b66caa561e226931791fe5a`. Le jumeau Rust existe dans le clone lu à HEAD `16f9089590802ea3b10a4b0bdf8e415a290d4bec`.
- **Périmètre et alarme** : pas de figure, hasard, lecture de fichier, réseau appelé ni mesure du temps dans le code source observé ; règles d'échelle et de tolérance sans objet. Les appels GitHub décrits par les commentaires de cellule 12 sont des données de sortie codées dans la cellule, pas un appel réseau exécuté.
- **Fiche de paire** : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, engines Python « bibliothèque standard seule » et C# « bibliothèque standard .NET seule », `implementation_independence: independent-rewrite`. Dans `known_differences`, nommer les formes .NET et le remplacement des collections de mots par des collections BCL.

---

*Inventaire et sorties établis à partir du JSON du carnet source et du jumeau Rust lus cellule par cellule ; valeurs d'identification mesurées par Git en lecture seule. La spec n'affirme pas que le jumeau C# a été créé ni que les liens entrants ont déjà été modifiés.*