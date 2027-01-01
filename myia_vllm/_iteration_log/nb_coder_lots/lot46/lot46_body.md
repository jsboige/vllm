Lot « Rust · vllm n°46 » — cinq jumeaux Rust (noyau `rust`) : le carnet de la mise à jour TrueSkill en forme fermée (une seule cellule de code, une seule crate : `libm`), le carnet de raisonnement spatial qualitatif avec RCC8 (table de composition de 64 entrées, fermeture par chemins, crate standard seule), le carnet de prédiction en trois sens sur une classe finie de programmes périodiques (une seule crate : `num-rational`), le carnet du flot de renormalisation sur un modèle jouet (crate standard seule) et le carnet d'accueil de l'arc RE-sharp (lire un motif comme une conjonction : longueur et alphabet, présence par assertions d'anticipation, ordre par assertion enchaînée ; une seule crate : `fancy-regex`).

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire 8276860631 — PyMC-07b — TrueSkill : la mise à jour en forme fermée, V(t) et W(t), les quatre mises à jour de moyenne et d'incertitude

  Cible : `MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb`

- spec en commentaire 8276861128 — CSP-08b — Raisonnement spatial qualitatif avec RCC8 : huit relations et leur converse, la table de composition, la fermeture par chemins et le témoin à quatre régions

  Cible : `MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Python.ipynb`

- spec en commentaire 8277043601 — Compression-06d — Prédire en trois sens : le prochain signe, le prochain état de soi, sa propre histoire, sur une classe finie de programmes périodiques

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Python.ipynb`

- spec en commentaire 8277044766 — Echelles-10 — Flot de renormalisation et changement d'échelle sur un modèle jouet : la fonction bêta, ses points fixes, le flot et la forme fermée

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Python.ipynb`

- spec en commentaire 8277607406 — Resharp-01 — Introduction : lire un motif comme une conjonction, sur les six lignes de Sudoku (longueur et alphabet, présence par assertions d'anticipation, ordre par assertion enchaînée)

  Cible : `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Python.ipynb`

**Ce que portent les cinq specs**

- **Amorce du spécifieur EXÉCUTÉE** avant l'envoi au codeur, le 01/01 sur le siège ai-01, noyau `rust` (evcxr) : PyMC-07b, **1 cellule de code identique à l'octet** aux sorties commitées de la source (481 caractères, 7 lignes, 7,4 s) ; CSP-08b, **9 cellules de code identiques à l'octet** (649 caractères, 10,1 s) ; Compression-06d, **7 cellules de code identiques à l'octet** (2 652 caractères, 16,4 s) ; Echelles-10, **9 cellules de code identiques à l'octet** (2 254 caractères, 8,7 s). Resharp-01, **5 cellules de code identiques à l'octet** (686 caractères au total : 160, 254, 226, 23 et 23 ; 22,2 s, dont 17,8 s de compilation de la crate au premier appel). Les amorces et les contrôles de Compression-06d et d'Echelles-10 ont été **rejoués par la lane, indépendamment de l'agent qui les avait produits** (08:15-08:16Z).
- **Contrôle du coordinateur EXÉCUTÉ des deux côtés**, le 01/01 : PyMC-07b, la moyenne du gagnant `mu_w` passe de `25.0` à `30.0` — la cellule bouge des deux côtés et la sortie changée est identique à l'octet (481 / 481 caractères, sept lignes) ; CSP-08b, le domaine de la paire `("3", "4")` du témoin — les deux côtés calculent 32 affectations examinées et 1 compatible au lieu de 0, et **la dernière assertion de la cellule 16 échoue des deux côtés**, parce que cette page épingle par une assertion chacune de ses valeurs imprimées ; la spec l'explique et donne un second contrôle, sur la table (mesuré le 01/01 à 08:16Z) ; Compression-06d, la borne `L` passe de `(4, 5, 8)` à `(4, 5, 6)` — la cellule 10 bouge des deux côtés (657 / 657 caractères identiques) et les six autres cellules ne bougent pas ; Echelles-10, `C = 0.04` devient `C = 0.05` — **six cellules bougent des deux côtés**, leurs sorties changées sont identiques à l'octet, et les trois cellules d'exercice ne bougent pas. Resharp-01, la ligne candidate `"12345678"` (trop courte) devient `"123456789"` — les cellules 1, 3 et 5 bougent des deux côtés, leurs sorties changées sont identiques à l'octet (159, 253 et 225 caractères), les cellules d'exercice ne bougent pas.
- **Aléa, disque, réseau, horloge** : aucune des quatre pages n'en a (mesuré). CSP-08b n'a ni solveur ni figure (l'énumération des 32 affectations est faite à la main) ; PyMC-07b n'a aucun exercice ; Compression-06d et Echelles-10 ont chacun leurs cellules d'exercice, reprises telles quelles, sans squelette inventé.
- **Dépendances** : une seule crate par carnet — `libm = "=0.2.16"` pour PyMC-07b (la crate standard n'a ni `erf` ni `erfc`), `num-rational = "0.4"` pour Compression-06d (la crate standard n'a pas de type rationnel exact ; `Ratio<i64>` suffit), **aucune** pour CSP-08b et pour Echelles-10 (la crate standard seule) ; `fancy-regex = "=0.21.0"` pour Resharp-01 (la crate `regex` refuse les assertions d'anticipation `(?=…)` : « look-around … is not supported », mesuré sur le jumeau Rust de Sudoku-13 ; la page est toute entière une leçon sur elles). Aucun pont Python, aucun réseau, aucune clé, aucune horloge, aucun accès disque, aucun solveur, aucune figure.
- **Les données recopiées se vérifient par script** : sur CSP-08b, deux erreurs de transcription à l'œil ont été arrêtées par les assertions de la page ; la règle du lot est que les données recopiées sont **comparées à la source exécutée par un script** avant la livraison (mesuré : 64 entrées de table et 12 contraintes, aucun écart ; 32 relevés d'énumération identiques des deux côtés, le 01/01 à 08:14Z ; Compression-06d, 137 valeurs, aucun écart ; Echelles-10, 86 valeurs, aucun écart, et 1 060 valeurs du flot comparées au bit).

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. La réservation est posée une fois, sur cette issue, et nomme chaque cible ; `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
