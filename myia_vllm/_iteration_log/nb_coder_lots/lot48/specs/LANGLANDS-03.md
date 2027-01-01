[SPEC-DRAFT] Parité Rust : LANGLANDS-03-chaine-de-modularite-vers-fermat (courbe de Frey, invariants b, j rationnel, table a_p, descente de Ribet, lac hecke_lean)
Grain: portage-rust/Langlands -- lane myia-ai-01:vllm

Parent : #36499

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-03-chaine-de-modularite-vers-fermat-Python.ipynb` (30 cellules, 10 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-03-chaine-de-modularite-vers-fermat-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-03-chaine-de-modularite-vers-fermat-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 4 | `def plus_petit_premier_impair_divisant(n):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 7 | `from fractions import Fraction` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 9 | `j = Fraction(c4 ** 3, delta)` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 12 | `def points_affines_E11(p):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 15 | `def produit_mat(a, b):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 18 | `from pathlib import Path` | préambule | cellule citee : le jumeau Rust ne lit pas le depot, il cite les declarations de FltRoute.lean dans la note markdown qui precede la cellule et n'imprime rien |
| 21 | `def points_affines_frey_toy(p):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 24 | `def solutions_flt3(borne):` | exercice | stub compilable // TODO etudiant |
| 26 | `def discriminant_frey(a, b, n):` | exercice | stub compilable // TODO etudiant |
| 28 | `def a23_et_borne():` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : jumeaux Rust déjà dans `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/` : `LANGLANDS-01-formes-modulaires-sl2z-hecke-Rust.ipynb`, `LANGLANDS-04-umbral-moonshine-reseaux-niemeier-Rust.ipynb`, `LANGLANDS-05-szpiro-pasten-2026-Rust.ipynb`, `LANGLANDS-07-chabauty-kim-iwasawa-Rust.ipynb`, `LANGLANDS-08-bsd-rang-et-coefficient-directeur-Rust.ipynb`, `LANGLANDS-09-bsd-complete-varietes-abeliennes-Rust.ipynb` ; le jumeau en suit les conventions (en-tête, culture, formateurs, navigation).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-03-chaine-de-modularite-vers-fermat-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- Les cellules d'exercice de la source s'impriment (par exemple « Exercice 1 à compléter ») : le stub Rust imprime le meme texte, accents et ponctuation compris, et la meme valeur affichee (None ou un nombre) ; il ne propose ni solution ni indice ajoute.
- Notation scientifique : si la source formate une valeur en `{:.6e}` (ou `%.6e`), le jumeau Rust doit imprimer exactement la mise en forme Python : la mantisse, la lettre `e`, le signe de l'exposant (`+` ou `-`), l'exposant sur deux chiffres (`2.997925e+08`, `1.054572e-34`). Le `{:e}` de Rust donne `2.997925e8` : il manque la lettre `e` dans le sens Python, le signe et le zéro de_padding de l'exposant — écris UN helper de mise en forme et appelle-le partout ; compare ta sortie à la sortie stockée de la source, ligne par ligne.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Rectifications exigées (01/01 — constat du critique, 16:36:05Z)

Les indices sont ceux du carnet source, à partir de 0. La cellule est déclarée sans côté Rust dans le tableau `## Tolerances` : la porte de conformité n'exige pas son texte. Le silence est la règle, l'affichage est le refus.

1. **Cellule 18 — sortie VIDE.** La cellule 18 ne contient aucune instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni `dbg!`, ni `format!` destiné à être affiché. Sa sortie est vide — zéro caractère. Un refus du 01/01 a relevé qu'elle imprimait l'inventaire complet de `Hecke/FltRoute.lean` (son nombre de lignes, les lignes de déclarations, le compte de `sorry`, les deux conclusions) : ces lignes sont retirées et ne reviennent pas.
2. **Cellule 17 (note) — l'inventaire cité en entier.** La note markdown qui précède la cellule 18 cite, mot pour mot, les lignes que la source affiche dans cette cellule (le nombre de lignes, les déclarations avec leur fichier, le compte de `sorry`, les deux conclusions), marquées comme données citées, non relues ici.
3. **Aucune prose du carnet n'affirme une lecture du dépôt ou du lac.** Le carnet Rust ne lit ni l'un ni l'autre : il cite.

## Rectifications exigées (01/01, quatrième passage — la porte `prose-counts` du dépôt, 18:28Z)

Les indices sont ceux du carnet source, à partir de 0.

1. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule markdown.** La porte `prose-counts` du dépôt refuse cette forme et arrête le carnet avant le critique : un jumeau de la série a été arrêté pour elle le 01/01 à 18:05Z. Un compteur de la source qui a cette forme garde son nombre sous une autre écriture — le nom avant le nombre (« nombre de lignes : 5337 »), ou un autre nom (« 198 sources »).
2. **Note 17 — le compte des lignes.** La première ligne de la sortie de la cellule 18 se cite « dans `Hecke/FltRoute.lean`, nombre de lignes : 401 » ; jamais « 401 lignes ». Le reste de l'inventaire (les déclarations avec leur ligne, le compte de `sorry`, les deux conclusions) est cité mot pour mot.


## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 18 | lecture du lac hecke_lean sur le disque (inventaire des declarations de Hecke/FltRoute.lean, nombre de lignes, nombre de sorry) | cellule à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt | invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; les déclarations de Hecke/FltRoute.lean sont citées dans la note markdown qui précède la cellule |
Dépendances mesurées : fractions, math, os, pathlib

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `a4c90c124741` (arbre `origin/main` = `0102d12fc5`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
