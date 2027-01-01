[Origami Rust] Lot « Rust · vllm n°50 » — un jumeau Rust (noyau `rust`)

**Cible** (une spec, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file) :

- spec en commentaire 8286691674 — Geometry-03 — La méthode de Wu : pseudo-division, variable principale, ensemble caractéristique, test de Wu, initiales et non-dégénérescences

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-03-Wu-Method-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-03-Wu-Method-Python.ipynb`

**Ce que porte la spec**

- Le contrat de texte de la porte `rust-conformance` : la sortie de chaque cellule Rust est comparée à la sortie stockée de la cellule Python de même rang, caractère par caractère ; le tableau `Tolerances` de la spec déclare les seules cellules qui en sont exemptées, avec la grandeur comparée et la raison.
- Bibliothèque standard seule (aucune crate, aucune cellule `:dep`, aucun pont Python) ; aucun appel réseau, aucun calcul formel ; aucune figure (mesuré sur le carnet de `origin/main`) ; aucun aléa (mesuré).
- **Le moteur de Wu est réécrit en Rust** : polynômes à plusieurs variables à coefficients entiers exacts, pseudo-reste, variable principale, rang, sélection gloutonne, itération de Chou, pseudo-reste successif, initiales. Les valeurs rationnelles (`14/23`, `(26/29, 18/29)`, `-357/580`) se calculent par résolution exacte et se contrôlent par une seconde voie.
- **Cellules non comparables déclarées** : 3 (bannière de version de la bibliothèque symbolique), 9 (comparaison au moteur de référence `sympy.prem` — le jumeau vérifie l'identité de définition du pseudo-reste et imprime sa propre ligne), 20 et 27 (bases de Gröbner : le jumeau Rust n'en calcule pas ; il cite les verdicts dans la note markdown et **n'imprime rien**).
- **Durées en présence seule** (cellules 15 et 24) : les décimales des durées entre crochets ne sont pas comparées ; le format l'est.
- **Règle de silence, en impératif** (cause dominante mesurée sur le lot 48 le 01/01 : une cellule que la spec déclare silencieuse imprimait quand même) : cellule silencieuse = sortie vide, verdicts cités en entier dans la note markdown qui précède, interdiction d'écrire que « deux moteurs indépendants concluent » alors qu'un seul tourne dans ce carnet.
- **Une ligne citée dans le contre-exemple** : la ligne du moteur de Gröbner (cellule 29) est écrite comme une chaîne littérale déclarée citée ; le reste, le verdict et le témoin se calculent.

**D'où vient la cible — et pourquoi ce lot n'en a qu'une.** Dix candidates sans figure et sans plus d'une bibliothèque tierce ont été **mesurées** une par une sur leur source (`outils/lot49_dump.py`), puis balayées contre les PR et issues ouvertes (218 appels REST) :

| candidate | collision | verdict mesuré |
|---|---|---|
| **Geometry-03-Wu-Method** | libre | **retenue** : arithmétique exacte, aucun aléa, aucun disque |
| Geometry-03b-Ritt-Decomposition | libre | écartée : factorisation et résolution symboliques, un tirage aléatoire, un artefact flottant (`+1.48e-126`) |
| Mathematiques-02-Ramanujan-Series-Pi | libre | écartée : 60 chiffres décimaux (`mpmath`), non reproductible en bibliothèque standard |
| Fallacy-01-taxonomy-intro | libre | écartée : une seule cellule calculée, le reste lit un CSV du dépôt |
| PyDS-05-Exploration_Nettoyage_Donnees_Reelles | libre | écartée : `pandas`, lecture d'un CSV du dépôt |
| InfoQuant-02-Trois-Copies-Werner-Distillabilite | libre | écartée : tirages aléatoires, chronométrage |
| Security-04-Oversight-Scaling-Laws-Wargames | libre | écartée : simulation aléatoire (500 épisodes par point) |
| Jauge-05-Twisteurs-Euclidiens-Modele-Standard | issues #35257, #34654 | en collision |
| Constructeur-05-Exclusion-Etats-PBR | PR #36416 | en collision (déjà portée par une PR ouverte) |
| RL-20-Capstone-PostTraining | issue #35258 | en collision |

**Conclusion mesurée** : le vivier « strict » (déterministe, sans bibliothèque tierce, sans figure, sans lecture de disque, jumeau C# présent) est **épuisé après cette cible**. Les lots suivants reviendront à la recette des lots 36 à 46 — crates autorisées (`plotters` pour les figures), lignes de tolérance déclarées pour les écarts numériques — qui couvre environ 200 pages restantes sans jumeau Rust.

**Déroulé** : le tapis nb_coder construit et vérifie le carnet depuis cette issue de lot, puis le jumeau approuvé est livré dans une PR de série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. La réservation est posée une fois, sur cette issue, et nomme la cible ; `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
