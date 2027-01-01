[SPEC-DRAFT] Parité Rust : Echelles-01-Echelle-Longueurs-Planck-Univers-Observable (longueurs de Planck, rayon de Schwarzschild, deux méthodes d'Ératosthène)
Grain: portage-rust/Echelles -- lane myia-ai-01:vllm

Parent : #36458

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Python.ipynb` (40 cellules, 16 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 1 | `import importlib.util` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 3 | `# --- Constantes : nom, valeur, unite, source -------------------------------` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 5 | `def planck_length(hbar: float = HBAR_EXACT, g: float = G_NEWTON,` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 8 | `# Intègre 1/E(z) par trapèzes pour comparer séparément rayon et diamètre.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 11 | `# --- Exercice 1 ------------------------------------------------------------` | exercice | stub compilable // TODO etudiant |
| 13 | `# Compare les deux méthodes d'Ératosthène à la référence moderne de l'IAU.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 16 | `# --- Exercice 2 ------------------------------------------------------------` | exercice | stub compilable // TODO etudiant |
| 18 | `diametre_proton_site = 1.7e-15   # m, valeur affichee par le site` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 21 | `# (libelle francais, position log10 m, niveau de preuve, partie, hors longueur, objections)` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 23 | `# --- Rendu textuel : une ligne par decade, calculee a partir des positions ---` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 26 | `# --- Exercice 3 ------------------------------------------------------------` | exercice | stub compilable // TODO etudiant |
| 28 | `# Le seuil distingue les fiches au-dessus et les répartit par partie.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 31 | `# Les catégories sont celles du site; le PDG apporte un contre-témoin indépendant.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 33 | `RELAIS_EVIDENCE = [` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 35 | `# Sépare les fiches à taille physique de celles purement positionnelles.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 37 | `# Recalcul des vitesses de recession a distance fixee, en fraction de c.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la cellule 23 trace (sortie `image/*` d'une cellule exécutée, ou `plt.` dans le code d'une cellule non exécutée) ; chaque figure est restituée en SVG écrit à la main et affiché par `println!("EVCXR_BEGIN_CONTENT image/svg+xml\n{}\nEVCXR_END_CONTENT", svg);` (un `execute_result`, jamais un SVG imprimé comme texte). evcxr émet les blocs de contenu d'une cellule en UN `execute_result` après tout son texte imprimé : la figure suit le texte de sa cellule, et un seul bloc par cellule (deux blocs fusionnent, le SVG masque l'autre au rendu) ; les valeurs qu'elle trace se lisent dans la figure (graduations chiffrées, étiquettes `<text>`) ; la cellule n'ajoute aucune ligne imprimée à celles de la source.
- Fratrie (mesuré) : jumeaux Rust déjà dans `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/` : `Echelles-02-Echelles-Temps-Physique-Rust.ipynb`, `Echelles-03-Masses-Energies-Proton-Astrophysiques-Rust.ipynb`, `Echelles-04-Unites-Naturelles-Constantes-Fondamentales-Rust.ipynb`, `Echelles-05-Nombres-Sans-Dimension-Rust.ipynb`, `Echelles-06-Analyse-Dimensionnelle-Rust.ipynb`, `Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb`, `Echelles-09-Horizons-Cosmologiques-Rust.ipynb` ; le jumeau en suit les conventions (en-tête, culture, formateurs, navigation).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.
## Rectifications exigées (01/01 — constats du critique sur le premier passage)

Les indices sont ceux du carnet source, à partir de 0. Chaque point est un refus mesuré du premier passage : le livrable qui l'ignore est refusé de nouveau.

1. **Cellule 23 — axe en échelle logarithmique.** La source imprime son texte (en-tête, légende, une ligne par décade), puis une figure. Le jumeau Rust imprime ce texte à l'identique, caractère par caractère — aucune ligne ajoutée, retirée ou raccourcie, y compris la dernière ligne « Figure produite : … » — puis publie le SVG de l'axe (un seul bloc `EVCXR_BEGIN_CONTENT image/svg+xml`). Au premier passage il manquait 33 caractères : avant de livrer, compare ta sortie à la sortie stockée de la source, ligne par ligne, et rends les deux textes égaux. Les positions sont calculées, jamais recopiées.

## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellules 3, 5, 8, 18 et 37 — la notation scientifique.** La source imprime ses valeurs avec la mise en forme Python `{:.6e}` : la lettre `e`, le signe de l'exposant, l'exposant sur deux chiffres (`2.997925e+08`, `1.054572e-34`, `6.740000e+01`). Au second passage, le jumeau Rust imprimait `2.997925+08` : la lettre `e` manquait, et la porte `rust-conformance` compare le texte caractère par caractère. Écris UN helper de mise en forme qui reproduit celle de Python (mantisse, `e`, `+` ou `-`, exposant sur deux chiffres) et appelle-le partout où la source formate une valeur ; compare ensuite ta sortie à la sortie stockée, ligne par ligne. Une valeur reformattée ne passe pas.
2. **Cellule 1 — la version de l'interpréteur.** Elle est déclarée non comparable dans le tableau `## Tolerances` : le jumeau Rust n'annonce pas une version de Python.

## Rectifications exigées (01/01, troisième passage — constat du critique, 17:50:26Z)

Les indices sont ceux du carnet source, à partir de 0. Ce passage REMPLACE le point 1 du premier passage (« rends les deux textes égaux ») : les deux textes ne peuvent pas être égaux, pour une raison mesurée.

1. **Cellule 23 — l'écart qui reste n'est pas une faute du port.** La source affiche son image avec `display(Image(...))` : sa sortie TEXTE contient donc la représentation `<IPython.core.display.Image object>` (35 caractères), collée sans saut de ligne devant la dernière ligne « Figure produite : … ». Le jumeau Rust publie un SVG, pas une image PNG : cette représentation n'existe pas dans son carnet. Ne l'imprime jamais.
2. **Cellule 23 — tout le reste est identique, au caractère près.** L'en-tête, la légende, une ligne par décade, l'indentation des lignes de continuation (la largeur de l'en-tête de colonne de la source, jamais un caractère de moins) et la dernière ligne « Figure produite : 64 fiches, 18 positions symboliques. » suivie de son saut de ligne, sans ligne ajoutée. Compare ta sortie à la sortie stockée de la source : le seul écart est la représentation de 35 caractères. Puis un seul bloc `EVCXR_BEGIN_CONTENT image/svg+xml` publie le SVG de l'axe. Les positions sont calculées, jamais recopiées.

## Rectifications exigées (01/01, quatrième passage — la porte `prose-counts` du dépôt, 18:28Z)

Les indices sont ceux du carnet source, à partir de 0.

1. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule markdown.** La porte `prose-counts` du dépôt refuse cette forme et arrête le carnet avant le critique : un jumeau de la série Grothendieck a été arrêté pour elle le 01/01 à 18:05Z. Un compteur de la source qui a cette forme garde son nombre sous une autre écriture — le nom avant le nombre (« nombre de lignes : 5337 »), ou un autre nom (« 198 sources »).
2. **Cellule 23 — la ligne « etendue : 76 decades, soit 77 lignes ».** Elle est une SORTIE de la cellule Rust (le texte de la source, moins la représentation de l'image) : elle reste telle quelle. Aucune cellule markdown ne l'écrit : dans la prose, le compte du tracé se dit « nombre de lignes du tracé : 77 ».


## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 1 | version de l'inter interpreteur annoncee par la source | cellule à contrat d'invariants côté Rust : le jumeau Rust n'annonce pas une version de Python | invariants, pas le commité : le jumeau Rust imprime sa propre ligne d'environnement (toolchain Rust) ; aucun numéro de version n'est recopié |
| 23 | texte de la cellule de l'axe (figure) : la source affiche une image, dont la représentation `<IPython.core.display.Image object>` précède la dernière ligne | cellule à contrat d'invariants côté Rust : le jumeau Rust publie un SVG, pas une image | invariants, pas le commité : la sortie texte du jumeau Rust est celle de la source MOINS la représentation de l'image (35 caractères) ; toutes les autres lignes sont identiques, au caractère près |

Dépendances mesurées : IPython.display, importlib.util, io, math, matplotlib, matplotlib.pyplot, sys

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `18f6f4106722` (arbre `origin/main` = `c3c7ece3af`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
