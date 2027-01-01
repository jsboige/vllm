[SPEC-DRAFT] Lean-47-Ultrafiltres-Tao-Sheydvasser : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser-CSharp.ipynb`

Spec portage C# -- Lean-47-Ultrafiltres-Tao-Sheydvasser — Ultrafiltres : de Tao à Sheydvasser, et ce que Lean en porte déjà (lot C# · vllm n°42)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36382

## Objet

Jumeau C# de `Lean-47-Ultrafiltres-Tao-Sheydvasser` : énumération exhaustive de filtres sur deux posets finis, filtres de voisinages 2-adiques, filtres cofinis sur des ensembles périodiques, limites de suites alternées comme vote, dictatures sur un électorat fini et index des déclarations Mathlib. La source contient 33 cellules, dont 9 cellules de code (3, 6, 8, 11, 13, 16, 18, 21, 25). Le jumeau Rust mesuré a la même structure. Le portage garde ces cellules et indices, la bibliothèque standard .NET seule, et les mêmes calculs et verdicts. Les exercices restent des stubs compilables qui rendent `null`.

La source importe `itertools.combinations` (cellule 3), `math.factorial` (11), `math.gcd` (13) et `itertools.product` (21). Les cellules de démonstration utilisent des algorithmes finis, sans dépendance externe. Dans les commentaires C#, réécrire les références Python (`None`, `frozenset`, `range`, `dict`, `print`, `def`) en termes d'objets C# ; les commentaires doivent parler de `null`, `HashSet<T>`, boucles et méthodes C#.

La cellule de navigation du carnet Python est la cellule 0, non la cellule 1. Sa ligne exacte mesurée est `**Navigation** : [Index](README.md) | [<< VERIF-10 — La conjecture de Vaught tombe : ensemble parfait contre cardinal](../../SciencesCalcul/Informatique/Verification/VERIF-10-Conjecture-De-Vaught-Python.ipynb) | [jumeau Rust](Lean-47-Ultrafiltres-Tao-Sheydvasser-Rust.ipynb)`. Y ajouter à la suite ` | [jumeau C#](Lean-47-Ultrafiltres-Tao-Sheydvasser-CSharp.ipynb)`. La cellule 0 du jumeau C# reprend le titre et la ligne de navigation du Python, puis les lignes de provenance mesurées sur le jumeau Rust : `**Python — source du portage** : [Lean-47-Ultrafiltres-Tao-Sheydvasser-Python.ipynb](Lean-47-Ultrafiltres-Tao-Sheydvasser-Python.ipynb)`. Ne pas modifier le jumeau Rust. Ajouter au README la mention ` · [jumeau C#](Lean-47-Ultrafiltres-Tao-Sheydvasser-CSharp.ipynb)` à la suite du lien Rust de la ligne existante, sans déplacer ni ajouter de ligne.

## Cellules à porter

| Index source | Première ligne verbatim | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 3 | `# Filtres sur un poset fini : enumeration exhaustive (Sheydvasser 2026, sections 1-2).` | démonstration + énumération | `HashSet<T>`, énumération exhaustive des sous-ensembles, test de filtre, recherche de générateur et d'ultrafiltres ; 13 lignes de résultat non vides, calculées |
| 6 | `def filtre_engendre(elements, leq, B):` | exercice | stub `HashSet<int>? filtre_engendre(...)`, `// TODO etudiant`, retourne `null` ; les deux lignes de test sont conservées |
| 8 | `# Sheydvasser 2026 : le filtre de voisinages de 0 pour la topologie 2-adique` | démonstration | emboîtement des multiples, rangs de divisibilité et rangs `4j+1` ; 10 lignes de sortie, booléens et collections rendus selon l'idiome .NET |
| 11 | `from math import factorial` | exercice + démonstration | stub `rangs_2adiques` nullable, quatre jeux de données dont factorielle calculée ; les quatre sorties restent « Exercice a completer » |
| 13 | `# Ensembles periodiques d'entiers : {n : n mod m appartient a residus}.` | modèle + démonstration | `record Periodique` et `record Filtre`, PGCD, différence, complément et inclusion ; états des cinq ensembles, deux inclusions et ensembles indécis calculés |
| 16 | `enonces = [` | exercice | quatre énoncés source conservés ; statuts laissés `null`, aucune solution ni indice ajouté, cinq lignes imprimées |
| 18 | `ALTERNEE = {"pair": 1, "impair": -1}` | démonstration | fonction de limite pour les classes paire/impaire, filtres q0/q1/q2 et contrôle des lois somme/produit ; six lignes calculées, `None` devient `null` |
| 21 | `from itertools import product` | démonstration + énumération | profils binaires dans l'ordre produit de la source, trois dictatures, majorité, générateurs déjà calculés et recherche des solutions ; six lignes de sortie |
| 25 | `# Index des declarations de Mathlib citees en section 7 (releve lu dans la` | inventaire | tableau calculé des 17 déclarations, ordre source et alignement de la colonne par formatage .NET ; 18 lignes imprimées |

Toutes les autres cellules markdown sont reprises à l'identique, sauf les ajustements de prose nécessaires pour remplacer des noms d'API Python dans les consignes des exercices par `HashSet<T>`, `List<T>`, `null` et les identifiants effectivement exposés en C#. Conserver les liens et contenus documentaires. Les cellules 0 et les cellules de code gardent leur type et leur indice. Types, `using` et culture sont déclarés dans la première cellule de code, sans sortie propre. Identifiants C# valides conservés : `filtre_engendre`, `rangs_2adiques`, `ultrafiltres_finis`, `vote_ultrafiltre`, `q_limite`, `parite`, `DECLARATIONS_CITEES`; les autres noms suivent la casse idiomatique C# seulement si cela ne rompt pas les références entre cellules.

## Amorce du spécifieur

Amorce exécutée sous `dotnet-script`, .NET 10.0.116, culture invariante ; capture dans `D:/vllm/.tmp/cyc1345/lot42/Lean-47_amorce.out`. Aucune directive `#r`, aucun paquet, aucun pont Python.NET, aucun accès réseau/fichier, aucun hasard, aucune figure ni mesure temporelle. La source n'emploie ni fraction exacte, ni compteur, ni exposant scientifique : aucun type `Fraction` et aucun traitement d'arrondi fractionnaire ne s'appliquent.

**Sortie observée** (copie verbatim de l'exécution réelle ; les collections sont affichées avec `string.Join` et les dictionnaires avec un affichage de paires .NET, plutôt que de reconstruire les formes Python) :

```text
Diviseurs de 60 : 12 elements
Filtres enumeres : 12
Tous principaux : True
Generateurs distincts : 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60
Ultrafiltres propres : 3
Generateurs des ultrafiltres : 2, 3, 5
Filtre au-dessus de 6 : 6, 12, 30, 60
Filtre au-dessus de 3 : 3, 6, 12, 15, 30, 60

P({1,2,3}) : 8 elements
Filtres enumeres : 8 | tous principaux : True
Filtres propres : 7 | ultrafiltres propres : 3
Generateurs des ultrafiltres : (1,), (2,), (3,)
B = {6} : Exercice a completer
B = {2, 3} : Exercice a completer
2^a Z inter 2^b Z = 2^max(a,b) Z (sur 0..127) : True
k=1 : 2^k divise 2^n pour n >= 1 ; echecs : n in 0
k=2 : 2^k divise 2^n pour n >= 2 ; echecs : n in 0, 1
k=3 : 2^k divise 2^n pour n >= 3 ; echecs : n in 0, 1, 2
k=4 : 2^k divise 2^n pour n >= 4 ; echecs : n in 0, 1, 2, 3
k=5 : 2^k divise 2^n pour n >= 5 ; echecs : n in 0, 1, 2, 3, 4
k=6 : 2^k divise 2^n pour n >= 6 ; echecs : n in 0, 1, 2, 3, 4, 5
n = 3 : 4 divise 3 ? False
n = 4 : 4 divise 4 ? True
Rangs 4j + 1, j = 0..5 : 1, 5, 9, 13, 17, 21 | aucun divisible par 4 : True
factorielle -> Exercice a completer
puissances de 2 -> Exercice a completer
puissances de 3 -> Exercice a completer
1, 1, ..., 1, 256 -> Exercice a completer
q0 (cofinis) -> {pairs=hors, impairs=hors, multiples de 4=hors, multiples de 8=hors, Z tout entier=DANS}
q1 (cofinis sur les pairs) -> {pairs=DANS, impairs=hors, multiples de 4=hors, multiples de 8=hors, Z tout entier=DANS}
q2 (cofinis sur les multiples de 4) -> {pairs=DANS, impairs=hors, multiples de 4=DANS, multiples de 8=hors, Z tout entier=DANS}

q0 strictement inclus dans q1 : True | pas l'inverse : True
q1 strictement inclus dans q2 : True | pas l'inverse : True

q0 (cofinis) | ensembles non decides : pairs, impairs, multiples de 4, multiples de 8
q1 (cofinis sur les pairs) | ensembles non decides : multiples de 4, multiples de 8
q2 (cofinis sur les multiples de 4) | ensembles non decides : multiples de 8
Exercice a completer : 4 enonces a etiqueter
[...] Sur un ensemble fini, tout ultrafiltre est principal.
[...] Tout filtre propre s'etend en un ultrafiltre.
[...] Tous les ultrafiltres sont principaux.
[...] Il existe un ultrafiltre non principal sur N.
q0 (cofinis)          : null
q1 (cofinis sur pairs): 1
q2 (cofinis sur 4Z)   : 1
q_imp (choix inverse) : -1
q1-lim(suite decalee) : -1
q1-lim(a) = 1, q1-lim(b) = 2 ; somme = 3 (3) ; produit = 2 (2)
dictateur 0 : 8 profils binaires -> 0, 0, 0, 0, 1, 1, 1, 1
dictateur 1 : 8 profils binaires -> 0, 0, 1, 1, 0, 0, 1, 1
dictateur 2 : 8 profils binaires -> 0, 1, 0, 1, 0, 1, 0, 1
Ultrafiltres enumeres sur P({1,2,3}) en section 2 : 3 | generateurs : 1, 2, 3
Majorite -> 0, 0, 0, 1, 0, 1, 1, 1
Solutions de x = 1 - x dans {0,1} : []
17 declarations citees en section 7 :
  structure   Ultrafilter
  theoreme    Ultrafilter.exists_le
  definition  Ultrafilter.of
  theoreme    Ultrafilter.of_le
  theoreme    Ultrafilter.compl_notMem_iff
  theoreme    Ultrafilter.compl_mem_iff_notMem
  theoreme    Ultrafilter.union_mem_iff
  theoreme    Ultrafilter.em
  theoreme    Ultrafilter.eventually_or
  theoreme    Ultrafilter.eventually_not
  theoreme    Ultrafilter.eventually_imp
  definition  Filter.cofinite
  theoreme    Filter.mem_cofinite
  theoreme    Nat.cofinite_eq_atTop
  theoreme    Ultrafilter.mem_pure
  instance    FirstOrder.Language.Ultraproduct.structure
  theoreme    FirstOrder.Language.Ultraproduct.sentence_realize
```

Les exercices sont sans résultat calculé ; leurs sorties d'amorce sont les quatre lignes de l'exercice 1, les quatre lignes de l'exercice 2 et les cinq lignes de l'exercice 3, soit exactement les sorties source de ces cellules. Les lignes numériques et les verdicts de démonstration sont calculés, jamais recopiés en constantes de sortie. Chaque cellule de démonstration porte un contrôle `// Exige :` indépendant : cellule 3, le nombre calculé de filtres est comparé à un recomptage des diviseurs par essai direct ; cellule 8, l'intersection énumérée est comparée à un test direct de divisibilité ; cellule 13, une seconde énumération des résidus modulo le PPCM contrôle les décisions ; cellule 18, les limites des sommes et produits sont comparées aux opérations sur les limites calculées séparément ; cellule 21, les colonnes dictatrices sont comparées aux projections des profils énumérés ; cellule 25, les noms de déclarations sont tous distincts (`Distinct().Count() == decls.Length`), propriété qui peut échouer et n'est pas le total partitionné par genre. Aucun contrôle ne compare à une sortie Python ni ne bloque un paramètre d'apprenant. Les collections et booléens apparaissent selon leur forme .NET (`True`/`False`, agrégats de chaînes lisibles), pas via un formateur qui imite `repr` Python.

## Acceptation

- Structure : 33 cellules, mêmes indices et types que la source ; aucune cellule ajoutée ou supprimée. Toute fonction reste dans la cellule dont le texte l'explique.
- Culture : définir `DefaultThreadCurrentCulture` et `DefaultThreadCurrentUICulture` sur `InvariantCulture` dans la première cellule ; chaque formatage explicite utilise `CultureInfo.InvariantCulture`.
- Démonstrations : toutes les valeurs sont calculées ; fournir des contrôles `// Exige :` par seconde route, sans valeurs Python recopiées ni tests de parité embarqués.
- Exercices : cellules 6, 11 et 16 compilables, commentaires `// TODO etudiant`, aucune réponse ni indice inventé ; retour `null`, pas `0`. Chaque cellule de squelette qui annote un type référence avec `?` commence par `#nullable enable` ; aucune sortie `CS8632`.
- Identifiants : conserver les noms C# valides de la source ; les noms non valides sont traduits et documentés. Les commentaires et les consignes ne contiennent aucun littéral ou idiome de code Python.
- Formes : nombres et verdicts identiques à la source ; rendu de booléens, tuples, records, listes et dictionnaires selon .NET, sans fonction/classe auxiliaire visant à reproduire Python. Les alignements numériques utiles sont conservés avec un formatage invariant.
- Alarmes vérifiées cellule par cellule dans les neuf cellules exécutables : aucune figure, aucun hasard, aucune lecture de fichier, aucun accès réseau, aucune mesure du temps. Règles d'échelle et de tolérance sans objet.
- Entrées : ajouter le lien C# à la fin de la barre Python mesurée ; reprendre au jumeau C# la forme de navigation et de source Python mesurée dans le jumeau Rust ; ne pas modifier Rust ; ajouter le lien C# sur la ligne README existante, après Rust.
- Fiche de paire : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, `engines:` renseigné par côté (C# : « bibliothèque standard .NET seule »), `implementation_independence: independent-rewrite`; `known_differences` nomme les formes propres à .NET.
- Provenance mesurée sur le checkout en lecture seule : blob source `506b4184a6d0f01f072be44e8eb0ae4e202b9a4f`, commit d'introduction `e8d7787e0a2d865e524de98594a5e34630f41aeb`, arbre de ce commit `43d69039aa2685dfd2e1e13d51bc8f3f4285dc70`.

---

*Inventaire des cellules extrait des carnets Python et Rust lus cellule par cellule ; le pied consigne la base mesurée de la source et l'arbre de référence Rust. Aucun dépôt n'a été modifié.*
