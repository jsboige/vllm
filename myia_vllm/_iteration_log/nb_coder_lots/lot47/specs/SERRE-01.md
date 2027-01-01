[SPEC-DRAFT] Parité Rust : SERRE-01-corps-finis-borne-hasse (corps finis, borne de Hasse, zeta de la courbe elliptique)
Grain: portage-rust/Serre100 -- lane myia-ai-01:vllm

Parent : #36458

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-01-corps-finis-borne-hasse-Python.ipynb` (58 cellules, 20 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-01-corps-finis-borne-hasse-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-01-corps-finis-borne-hasse-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `# Dependances : stdlib (math) + matplotlib pour la figure finale.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 4 | `# L'inverse modulaire existe pour tout x != 0 : Python 3.8+ le donne nativement.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 8 | `def carres_mod(p):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 10 | `a, b = 2, 3` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 13 | `def trace_frobenius(a, b, p):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 16 | `def est_lisse(a, b, p):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 19 | `fig, ax = plt.subplots(figsize=(7, 4.5))` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 22 | `O = None  # point a l'infini, represente par None` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 24 | `# La trace determine les comptages sur les extensions :` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 27 | `# La fonction zeta de la courbe, borie depuis les comptages sur les extensions.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 30 | `# Controle negatif : la forme zeta elliptique ne se transfere pas a une courbe de genre 0.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 35 | `import itertools` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 37 | `class CorpsFini:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 39 | `def compte_predit(p: int, t: int, r: int) -> int:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 41 | `def zeta_depuis_comptes(N_comptes: dict, ordre: int) -> list:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 44 | `def N2_predit(p: int, a_p: int) -> int:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 46 | `"""Ce que Mathlib contient autour du nom « Hasse » : une mesure, pas une citation."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 51 | `# Exercice 1 : non-singularite d'une courbe elliptique sur F_p.` | exercice | stub compilable // TODO etudiant |
| 53 | `# Exercice 2 : somme des caracteres de Legendre = -trace de Frobenius.` | exercice | stub compilable // TODO etudiant |
| 55 | `# Exercice 3 : la courbe la plus proche de la borne de Hasse, par sondage determine.` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la cellule 19 trace (sortie `image/*` d'une cellule exécutée, ou `plt.` dans le code d'une cellule non exécutée) ; chaque figure est restituée en SVG écrit à la main et affiché par `println!("EVCXR_BEGIN_CONTENT image/svg+xml\n{}\nEVCXR_END_CONTENT", svg);` (un `execute_result`, jamais un SVG imprimé comme texte). evcxr émet les blocs de contenu d'une cellule en UN `execute_result` après tout son texte imprimé : la figure suit le texte de sa cellule, et un seul bloc par cellule (deux blocs fusionnent, le SVG masque l'autre au rendu) ; les valeurs qu'elle trace se lisent dans la figure (graduations chiffrées, étiquettes `<text>`) ; la cellule n'ajoute aucune ligne imprimée à celles de la source.
- Fratrie (mesuré) : jumeaux Rust déjà dans `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/` : `SERRE-01b-chevalley-warning-divisibilite-solutions-Rust.ipynb`, `SERRE-02-valeurs-zeta-multiples-finies-Rust.ipynb`, `SERRE-03-cohomologie-cech-espaces-finis-Rust.ipynb`, `SERRE-04-lemme-yoneda-categories-finies-Rust.ipynb`, `SERRE-05-table-de-caracteres-Rust.ipynb`, `SERRE-06-bulles-minkowski-Rust.ipynb`, `SERRE-07-zeros-fonctions-l-gaps-gue-Rust.ipynb`, `SERRE-09-congruences-tau-lacunarite-delta-Rust.ipynb`, `SERRE-11-corps-quadratiques-reciprocite-quadratique-Rust.ipynb`, `SERRE-12-formes-quadratiques-binaires-nombre-classes-Rust.ipynb`, `SERRE-13-jacobi-kronecker-reciprocite-II-Rust.ipynb`, `SERRE-14-formes-quadratiques-composition-gauss-Rust.ipynb`, `SERRE-15-quatre-carres-lagrange-Rust.ipynb`, `SERRE-16-fonctions-l-dirichlet-progression-premiers-Rust.ipynb`, `SERRE-17-chebotarev-frobenius-types-cycles-Rust.ipynb`, `SERRE-18-discriminant-ramification-critere-dedekind-Rust.ipynb`, `SERRE-19-arbres-ping-pong-sl2-Rust.ipynb`, `SERRE-20-sylow-p-sous-groupes-Rust.ipynb`, `SERRE-20b-groupes-abeliens-finis-Rust.ipynb`, `SERRE-20c-cohomologie-groupe-calculee-Rust.ipynb`, `SERRE-21-operateurs-hecke-formes-modulaires-Rust.ipynb`, `SERRE-22-vecteurs-witt-frobenius-Rust.ipynb`, `SERRE-23-e8-viazovska-Rust.ipynb`, `SERRE-25-groupe-galois-calcule-Rust.ipynb`, `SERRE-26-trois-carres-legendre-Rust.ipynb`, `SERRE-28-inversion-mobius-phi-euler-Rust.ipynb`, `SERRE-29-reciprocite-quadratique-legendre-Rust.ipynb`, `SERRE-30b-identites-rogers-ramanujan-Rust.ipynb`, `SERRE-31-squelette-soule-sl3-Rust.ipynb` ; le jumeau en suit les conventions (en-tête, culture, formateurs, navigation).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-01-corps-finis-borne-hasse-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.
## Rectifications exigées (01/01 — constats du critique sur le premier passage)

Les indices sont ceux du carnet source, à partir de 0. Chaque point est un refus mesuré du premier passage : le livrable qui l'ignore est refusé de nouveau.

1. **Cellule 35 — recherche des polynômes irréductibles.** Garde l'ordre d'énumération de la source : les coefficients intermédiaires varient en boucle externe, la constante en boucle interne. La sortie doit être celle du code livré, à l'identique de la source ; un code qui énumère dans l'autre ordre trouve un autre cubique pour `F_7^3` et ne passe pas.
2. **Cellule 22 — loi de groupe.** `addition` traite les deux identités AVANT de déstructurer les points (`O + Q = Q`, `P + O = P`) ; jamais l'opérateur `?` sur un point qui peut être l'infini. Sur la courbe d'exemple, ajouter O à (2, 1) rend (2, 1).
3. **Cellule 19 — figure.** La source n'imprime aucun texte : la cellule Rust n'imprime aucune ligne, elle publie seulement le SVG (graduations chiffrées, étiquettes, échantillon régulier de points et extrêmes). Un contrôle dit « seconde voie » est calculé par une fonction distincte de `trace_frobenius` (un recomptage direct des points de la courbe, par exemple) et peut échouer.
4. **Cellule 46 — relevé de Mathlib.** Le jumeau Rust ne lit aucun clone et ne mesure rien : `RELEVE` et `RELEVE_TABLEAU` sont des données citées. Toutes les lignes de la source sont imprimées à l'identique, sauf les deux lignes de la mesure, remplacées par « clone de Mathlib : releve cite, commit 0df444a360e » et « tableau cite = tableau releve : True » (une ligne à chacun des deux rangs). La note markdown qui précède la cellule (cellule 45) dit en une phrase que ce relevé est cité du jumeau Python et que le carnet Rust n'a pas lu le disque.
5. **Cellule 47 — lecture du résultat.** La note décrit le comportement réel du jumeau Rust : un relevé cité, affiché tel quel ; ni clone « présent sur la machine », ni repli.
6. **Cellule 9 — prose.** La description du balayage des carrés correspond au code livré (boucle et complexité).

## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 46 — le relevé du clone de Mathlib.** Cette cellule mesure le clone de Mathlib sur le disque (`clone de Mathlib : mesure`, `tableau mesure = tableau releve`). Le jumeau Rust ne lit pas le dépôt : il ne mesure rien. La cellule 46 est à contrat d'invariants dans le tableau `## Tolerances` (le texte de son côté Rust n'est pas comparé) ; le jumeau cite le relevé (commit `0df444a360e`, fichiers qui mentionnent Hasse : 9, dont 4 dérivées et 5 diagrammes) dans la note markdown qui précède la cellule et n'imprime rien dans la cellule. Ne réécris pas le texte de la source dans un autre vocabulaire : cite-le.

## Rectifications exigées (01/01, troisième passage — constat du critique, 16:36:57Z)

Les indices sont ceux du carnet source, à partir de 0. La cellule est déclarée sans côté Rust dans le tableau `## Tolerances` : la porte de conformité n'exige pas son texte. Le silence est la règle, l'affichage est le refus.

Ce passage REMPLACE les points 4 et 5 du premier passage : « Toutes les lignes de la source sont imprimées à l'identique » et « un relevé cité, affiché tel quel » n'ont plus cours. Tout le reste des deux passages précédents reste exigé.

1. **Cellule 46 — sortie VIDE.** La cellule 46 ne contient aucune instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni `dbg!`. Sa sortie est vide — zéro caractère. Un refus du 01/01 a relevé qu'elle imprimait le relevé en entier (vingt-quatre lignes) : ces lignes sont retirées et ne reviennent pas. Aucune constante de la sortie de la source n'entre dans une cellule de code.
2. **Cellule 45 (note) — le relevé cité en entier.** La note markdown qui précède la cellule 46 cite, mot pour mot, les lignes que la source affiche dans cette cellule (le commit `0df444a360e`, le compte des fichiers « Hasse », ceux des dérivées et des diagrammes, les deux lignes de la mesure) ; leurs nombres s'écrivent comme le quatrième passage l'exige, dites comme citées du jumeau Python et non mesurées ici.
3. **Cellule 47 (note) — lecture du résultat.** La note dit que le relevé est cité dans la note précédente et que la cellule 46 n'a pas de sortie ; elle n'affirme ni clone « présent sur la machine », ni mesure.
4. **Aucune prose du carnet n'affirme une lecture du disque.**

## Rectifications exigées (01/01, quatrième passage — la porte `prose-counts` du dépôt, 18:28Z)

Les indices sont ceux du carnet source, à partir de 0. Ce passage complète le troisième : la cellule 46 garde une sortie vide et la note 45 cite le relevé en entier.

1. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule markdown.** La porte `prose-counts` du dépôt refuse cette forme et arrête le carnet avant le critique : un jumeau de la série Grothendieck a été arrêté pour elle le 01/01 à 18:05Z, sur « 198 fichiers » et « 5337 lignes » écrits dans une note de citation. Un compteur de la source qui a cette forme garde son nombre sous une autre écriture — le nom avant le nombre (« nombre de lignes : 5337 »), ou un autre nom (« 198 sources »).
2. **Note 45 — les comptes du relevé.** Les lignes de la cellule 46 sont citées avec leurs nombres, sans la forme interdite : « fichiers qui mentionnent Hasse : 9 » (la ligne même de la source), puis « 19 sources » et « 20 sources » à la place de « 19 fichiers » et « 20 fichiers ». Partout dans le carnet, le compte des fichiers « Hasse » s'écrit « fichiers « Hasse » : 9 », jamais « 9 fichiers ».


## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 46 | releve du clone de Mathlib mesure sur le disque (nombre de fichiers « Hasse », derivees, diagrammes, commit) | cellule à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt | invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; ces données (nombres de fichiers, commit) sont citées dans la note markdown qui précède la cellule |

Dépendances mesurées : collections, decimal, fractions, itertools, math, matplotlib, matplotlib.pyplot, pathlib, re, subprocess

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `d1bbc8abdd54` (arbre `origin/main` = `c3c7ece3af`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
