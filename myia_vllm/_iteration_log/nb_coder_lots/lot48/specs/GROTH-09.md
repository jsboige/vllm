[SPEC-DRAFT] Parité Rust : GROTH-09-Sites-Topologies (cribles couvrants, image inverse d'un crible, familles compatibles)
Grain: portage-rust/Grothendieck -- lane myia-ai-01:vllm

Parent : #36499

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-09-Sites-Topologies-Python.ipynb` (35 cellules, 16 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-09-Sites-Topologies-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-09-Sites-Topologies-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `"""Outillage commun : localiser le lac et la copie archivee du chapitre 7."""` | calcul | cellule citee : le jumeau Rust ne lit pas le depot, il cite la declaration dans la note markdown qui precede la cellule et n'imprime rien |
| 4 | `# Tete d'une declaration du lac : modificateurs optionnels, puis le mot-cle` | calcul | cellule citee : le jumeau Rust ne lit pas le depot, il cite la declaration dans la note markdown qui precede la cellule et n'imprime rien |
| 7 | `# Chaque entree est un point d'appui de la definition 00VH, sous la forme (module, nom).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 9 | `from itertools import combinations` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 11 | `def image_inverse(S: frozenset[str], g: str) -> frozenset[str]:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 13 | `# Une topologie de Grothendieck J est, ici, la donnee de J[X] : la liste des cribles couvrants` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 15 | `for module, nom in [` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 17 | `# L'espace topologique a deux points a et b, muni de la topologie discrete : quatre ouverts,` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 19 | `def raffine(U: tuple[str, ...], V: tuple[str, ...]) -> bool:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 21 | `for module, nom in [` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 23 | `# Rappel des H^0 des trois couvertures de U : ajouter l'ouvert vide a ('A', 'B') ne change` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 25 | `for module, nom in [` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 27 | `# La table des ponts du bilan, sous forme executable : chaque entree rattache une notion a sa` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 30 | `def pullback_sieve(S: frozenset[str], g: str) -> frozenset[str] \| None:` | exercice | stub compilable // TODO etudiant |
| 31 | `def est_compatible(G: Prefaisceau, couv: tuple[str, ...], fam: tuple) -> bool \| None:` | exercice | stub compilable // TODO etudiant |
| 32 | `def sections_faisceau_associe(X: str) -> int \| None:` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : jumeaux Rust déjà dans `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/` : `GROTH-03-Atelier-Rust.ipynb`, `GROTH-05b-GelfandKirillov-Rust.ipynb`, `GROTH-07-Capacity-Rust.ipynb`, `GROTH-08-Stacks-Enonce-Faux-Rust.ipynb` ; le jumeau en suit les conventions (en-tête, culture, formateurs, navigation).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-09-Sites-Topologies-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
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

- **Cellules silencieuses : 2 et 4.** Ces deux cellules lisent le lac Lean sur le disque ; le jumeau
  Rust ne le lit pas. Elles doivent produire une **sortie vide**, et les données qu'elles affichent
  (présence du lac, empreinte de l'archive, têtes de déclarations) doivent être **citées en entier**
  dans la note markdown qui précède chacune d'elles, marquées « données citées ».

## Rectifications exigées (01/01, quatrième passage — constats du critique, 18:09:32Z, et la porte `prose-counts` du dépôt)

Les indices sont ceux du carnet source, à partir de 0. Le verdict du 01/01 à 18:09:32Z (jumeau construit avec la spec d'avant 18:01Z) a de nouveau relevé deux lignes en cellule 2 et six blocs en cellule 4 : les deux sorties restent à retirer, la note qui précède cite.

1. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule markdown.** La porte `prose-counts` du dépôt refuse cette forme et arrête le carnet avant le critique : un jumeau de la série a été arrêté pour elle le 01/01 à 18:05Z. Un compteur de la source qui a cette forme garde son nombre sous une autre écriture — le nom avant le nombre (« nombre de lignes : 5337 »), ou un autre nom (« 198 sources »).
2. **Note 1 — les deux comptes.** La sortie de la cellule 2 est citée en entier, mais écrite « 198 sources `.lean` sous `grothendieck_lean` » et « nombre de lignes : 11860 » ; jamais « 198 fichiers » ni « 11860 lignes ». L'empreinte `07ae4690c2d8eb68` est citée telle quelle.


## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 2, 4 | lecture du lac Lean sur le disque (presence du lac, empreinte de l'archive, tetes de declarations citees) | cellules à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt | invariants, pas le commité : les cellules Rust gardent une sortie vide (zéro caractère) ; ces déclarations sont citées dans la note markdown qui précède la cellule |
Dépendances mesurées : __future__, hashlib, itertools, os, pathlib, re

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `62b145890d2b` (arbre `origin/main` = `0102d12fc5`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
