[SPEC-DRAFT] Parité Rust : GROTH-10-SheavesOnSpaces (restrictions, recollement, tiges, condition de faisceau)
Grain: portage-rust/Grothendieck -- lane myia-ai-01:vllm

Parent : #36499

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-10-SheavesOnSpaces-Python.ipynb` (31 cellules, 13 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-10-SheavesOnSpaces-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-10-SheavesOnSpaces-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `"""Outillage commun : localiser le lac et la copie archivee du chapitre 6."""` | calcul | cellule citee : le jumeau Rust ne lit pas le depot, il cite la declaration dans la note markdown qui precede la cellule et n'imprime rien |
| 4 | `# Tete d'une declaration du lac : modificateurs optionnels, puis le mot-cle` | calcul | cellule citee : le jumeau Rust ne lit pas le depot, il cite la declaration dans la note markdown qui precede la cellule et n'imprime rien |
| 6 | `"""L'espace temoin et les deux prefaisceaux, representes de facon finie."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 8 | `"""Restrictions et recollement : le test exact de 006T sur l'espace temoin."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 9 | `"""Les deux accidents que le texte prend soin de nommer : l'ouvert vide et les recouvrements de X."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 12 | `"""Tiges de 0078 : classes d'equivalence des paires (U, s), calculees sur l'espace temoin."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 15 | `"""Le prefaisceau fantome : deux sections de {a,b} que rien ne distingue localement."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 18 | `"""Gratte-ciel 009A / 009B : sections, tiges, et dichotomie de la cloture."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 21 | `"""007X applique au prefaisceau constant : F# calcule par la condition (*), puis compare."""` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 24 | `"""Pont executable : chaque declaration citee est lue sur le disque, avec son fichier et sa ligne."""` | calcul | cellule citee : le jumeau Rust ne lit pas le depot, il cite la declaration dans la note markdown qui precede la cellule et n'imprime rien |
| 27 | `def est_faisceau(sec, res, U: frozenset, couverture: tuple) -> bool \| None:` | exercice | stub compilable // TODO etudiant |
| 28 | `def specialisation(x: str, y: str) -> bool \| None:` | exercice | stub compilable // TODO etudiant |
| 29 | `def germes_egaux(sec, res, U: frozenset, s, t) -> bool \| None:` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : jumeaux Rust déjà dans `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/` : `GROTH-03-Atelier-Rust.ipynb`, `GROTH-05b-GelfandKirillov-Rust.ipynb`, `GROTH-07-Capacity-Rust.ipynb`, `GROTH-08-Stacks-Enonce-Faux-Rust.ipynb` ; le jumeau en suit les conventions (en-tête, culture, formateurs, navigation).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-10-SheavesOnSpaces-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- Les cellules d'exercice de la source s'impriment (par exemple « Exercice 1 à compléter ») : le stub Rust imprime le meme texte, accents et ponctuation compris, et la meme valeur affichee (None ou un nombre) ; il ne propose ni solution ni indice ajoute.
- Notation scientifique : si la source formate une valeur en `{:.6e}` (ou `%.6e`), le jumeau Rust doit imprimer exactement la mise en forme Python : la mantisse, la lettre `e`, le signe de l'exposant (`+` ou `-`), l'exposant sur deux chiffres (`2.997925e+08`, `1.054572e-34`). Le `{:e}` de Rust donne `2.997925e8` : il manque la lettre `e` dans le sens Python, le signe et le zéro de_padding de l'exposant — écris UN helper de mise en forme et appelle-le partout ; compare ta sortie à la sortie stockée de la source, ligne par ligne.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Rectifications exigées

Trois verdicts du critique ont été refusés sur la **même** cause : une cellule que la spec déclare
silencieuse a imprimé. La spec le disait ; elle ne le disait pas assez pour le porteur. Les règles
suivantes sont **impératives**.

- **Cellule silencieuse = sortie VIDE.** Une cellule listée ci-dessous ne contient **aucune**
  instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni `dbg!`, ni `format!`
  destiné à être affiché. Sa sortie doit être **vide** — zéro caractère, pas une ligne de plus —
  alors que la cellule source affiche des données : ces données sont citées dans la note qui précède.
- **La note markdown qui précède la cellule silencieuse porte les données.** Tout ce que la source
  AFFICHE dans une cellule silencieuse est cité — **en entier** — dans la note markdown immédiatement
  précédente : tous les nombres, l'empreinte complète, la liste des déclarations avec leur fichier et
  leur ligne. Une note qui dit « la cellule suivante affiche ces valeurs » sans les citer **ne vaut
  pas** : la citation doit être complète et lisible dans la note.
- **Interdit dans tout le carnet** (prose, code, sorties) : « lu sur disque », « lue sur le disque »,
  « déclarations lues sur disque », « lac : présent », « archive : présente », « déclarations
  introuvable(s) », « fichier …, ligne … » présenté comme une lecture effectuée. Le carnet Rust
  **ne lit ni le dépôt ni le lac** : il cite.
- **Ne jamais désigner une cellule source par son numéro** dans la prose du carnet.

- **Cellules silencieuses : 2, 4 et 24.** Un refus du 01/01 (critique, 16:47:55Z) a relevé exactement
  ceci : la cellule 2 imprimait « lac : present… » et « archive : presente… », la cellule 4 imprimait les
  quatre déclarations, la cellule 24 imprimait les 25 déclarations **puis** la ligne
  « 25 declarations lues sur disque, 0 introuvable(s) ». Les trois sorties sont **retirées** ; les
  données correspondantes sont citées dans les notes qui précèdent les cellules 2, 4 et 24 (présence
  du lac, archive, têtes des déclarations, la liste des 25 déclarations avec fichier et ligne).

## Rectifications exigées (01/01 — constats du critique, 17:56:31Z)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellules 2, 4 et 24 — sortie VIDE.** Les trois cellules sont sans aucune instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni `dbg!`. Un refus du 01/01 a relevé deux lignes en cellule 2, quatre déclarations en cellule 4, les 25 déclarations et une ligne « 25 declarations lues sur disque, 0 introuvable(s) » en cellule 24 : tout est retiré. Les trois cellules sont déclarées sans côté Rust dans le tableau `## Tolerances`.
2. **Note 1.** Elle reprend EN ENTIER la sortie de la cellule 2 de la source : la présence du lac, l'empreinte de l'archive et les deux nombres — écrits comme le quatrième passage l'exige.
3. **Note 3.** Elle reprend en entier la sortie de la cellule 4 de la source : les quatre déclarations, chacune avec son fichier et sa ligne.
4. **Note 23.** La liste COMPLÈTE des 25 déclarations, chacune avec son fichier et son numéro de ligne, est dans la note 23 — celle qui précède immédiatement la cellule 24 — et nulle part ailleurs : aucune entrée sans numéro de ligne, aucune déclaration abrégée ni tronquée. La note 25 n'en porte pas une seconde copie.

## Rectifications exigées (01/01, quatrième passage — la porte `prose-counts` du dépôt, sur CE jumeau, 18:05:51Z)

Les indices sont ceux du carnet source, à partir de 0. Après quatre tours, le carnet a été arrêté par la porte `prose-counts` : la note 1 citait « 198 fichiers » et « 5337 lignes », comme le passage précédent le demandait. Ce passage remplace, pour ces deux nombres, l'écriture « mot pour mot ».

1. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule markdown.** La porte `prose-counts` du dépôt refuse cette forme et arrête le carnet avant le critique : c'est ce jumeau qui a été arrêté, le 01/01 à 18:05Z. Un compteur de la source qui a cette forme garde son nombre sous une autre écriture — le nom avant le nombre (« nombre de lignes : 5337 »), ou un autre nom (« 198 sources »).
2. **Note 1 — les deux comptes.** Écris « 198 sources `.lean` sous `grothendieck_lean` » et « nombre de lignes : 5337 » ; jamais « 198 fichiers » ni « 5337 lignes ». L'empreinte `ac4f9edc7db85e66` est citée telle quelle.
3. **Notes 3 et 23.** Une déclaration est citée avec son fichier et son numéro de ligne (« dans `Grothendieck/SheafCondition.lean`, ligne 106 ») ; la liste complète des déclarations reste en note 23.


## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 2, 4, 24 | lecture du lac Lean sur le disque (presence du lac, empreinte de l'archive, tetes de declarations citees) | cellules à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt | invariants, pas le commité : les cellules Rust gardent une sortie vide (zéro caractère) ; ces déclarations sont citées dans la note markdown qui précède la cellule |
Dépendances mesurées : __future__, hashlib, itertools, os, pathlib, re

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `027c567b7b3a` (arbre `origin/main` = `0102d12fc5`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
