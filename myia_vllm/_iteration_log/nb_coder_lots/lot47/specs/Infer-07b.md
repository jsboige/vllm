[SPEC-DRAFT] Parité Rust : Infer-07b-TrueSkill-Formules-Fermees (formules fermées de TrueSkill, mise à jour EP, match nul, service web)
Grain: portage-rust/Infer -- lane myia-ai-01:vllm

Parent : #36458

## Objet

- Source Python : `MyIA.AI.Notebooks/Probas/Infer/Infer-07b-TrueSkill-Formules-Fermees-Python.ipynb` (31 cellules, 12 code)
- Cible Rust : `MyIA.AI.Notebooks/Probas/Infer/Infer-07b-TrueSkill-Formules-Fermees-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/Probas/Infer/Infer-07b-TrueSkill-Formules-Fermees-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 1 | `# Imports` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 3 | `# Parametres TrueSkill par defaut (identiques a Infer-07 / Infer-07b-CSharp).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 6 | `RACINE_2 = math.sqrt(2.0)` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 8 | `# Controle negatif : la forme directe phi/Phi face a la forme stable.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 11 | `def appliquer_match_en_ligne(ratings, equipe_w, equipe_l, beta, nul=False, marge=0.0):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 14 | `def integrale_bande(a: float, w: float, e: float) -> float:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 16 | `def ppf(p: float) -> float:` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 19 | `# EXERCICE 1 : free-for-all A > B > C.` | exercice | stub compilable // TODO etudiant |
| 21 | `# EXERCICE 2 : 50 victoires consecutives de A sur B.` | exercice | stub compilable // TODO etudiant |
| 23 | `# EXERCICE 3 : verification contre la bibliotheque trueskill.` | exercice | stub compilable // TODO etudiant |
| 25 | `def appliquer_partie(ratings, equipes, rangs, beta, draw_probability=0.0):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 28 | `# POST /probas/trueskill` | calcul | mêmes entrées, mêmes calculs, sorties affichées |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : premier Rust de sa série dans `MyIA.AI.Notebooks/Probas/Infer/` ; aucun jumeau Rust voisin dont suivre les conventions, les conventions générales s'appliquent.
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/Probas/Infer/Infer-07b-TrueSkill-Formules-Fermees-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.
## Rectifications exigées (01/01 — avant premier passage)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 28 — cœur du service.** Hors Kernel Gateway, la source ne reçoit aucune requête : elle traite la partie de démonstration et imprime deux lignes. Le jumeau Rust fait de même, sans service : même fonction, même corps de démonstration, puis les deux lignes à l'identique de la sortie stockée de la source — la ligne JSON avec les séparateurs de `json.dumps` (`, ` entre éléments, `: ` entre clé et valeur) et ses flottants, puis la ligne « Verification locale : … ». Mêmes décimales que la source, ni plus ni moins. Cette cellule est comparée à égalité stricte : aucune ligne de tolérance.

## Rectifications exigées (01/01 — constats du critique, 17:44:48Z et 17:55:16Z)

Les indices sont ceux du carnet source, à partir de 0.

1. **Aucune prose de service.** Le carnet Rust n'offre ni service web, ni point d'accès REST, ni lanceur Jupyter Kernel Gateway, ni mécanisme de requête : il n'en parle pas comme d'une capacité. Dans les cellules 0, 24, 26, 27, 29 et 30, toute phrase qui promet un service, un point d'accès, un port servi ou un lancement est réécrite. Le titre de la cellule 0 promet le traitement local de requêtes JSON, sans service web. Là où la source décrit un port local servi par un Kernel Gateway, le jumeau dit qu'il appelle la même fonction directement, sans service.
2. **Cellule 6 — `erf` juste sur tout le domaine où le carnet l'emploie.** Une série de Taylor arrêtée à 100 termes est fausse à partir de 1,5 environ (les termes cessent de décroître avant d'être négligeables). Écris une approximation dont l'erreur est inférieure à 1e-12 sur `[0, 6]` (par exemple : série pour `x < 1`, fraction continue pour `erfc` au-delà) et contrôle-la par une propriété vraie, jamais par une valeur recopiée : `erf(x) + erfc(x) = 1` à 1e-12 près sur un balayage régulier, et croissance de `erf`.
3. **Cellule 25 — des rangs vraiment non bornés.** La source accepte des rangs entiers de taille arbitraire. `i128` borne à 2^127 − 1, et un rang plus grand se perd aujourd'hui en flottant puis est rejeté. Conserve le rang exact sous une forme non bornée en bibliothèque standard seule (une chaîne de chiffres, comparée sans perte), et convertis-le en flottant au moment du calcul, comme le fait la source ; l'annonce « quelle que soit leur grandeur » doit être vraie.

## Rectifications exigées (01/01, quatrième passage — constats du critique, 18:12:49Z)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 10.** La phrase qui présente `appliquer_match_en_ligne` dit ce qu'elle fait dans ce carnet : elle sert aussi au traitement local des parties de la section 5, et son paramètre booléen de match nul traite le nul. Elle ne dit pas qu'elle « sert aussi au service de la section 5 » : il n'y a pas de service.
2. **Cellule 25 — un rang est un entier JSON.** La grammaire JSON s'applique avant toute comparaison : `-` facultatif, puis des chiffres, sans zéro de tête (sauf `0`), sans fraction ni exposant. `1-2`, `+1` et `01` ne sont pas des nombres JSON : le texte est refusé comme JSON invalide. `1.5` et `1e2` sont des nombres JSON qui ne sont pas des entiers : le statut rendu est `invalid`, avec le motif de la source (« rang entier >= 1 »). La source obtenait ce résultat en deux temps (`json.loads`, puis `isinstance(rk, int)`). Un `assert!` silencieux le contrôle ; la cellule garde sa seule ligne de sortie.
3. **Cellule 26.** Aucun identifiant `request` n'existe dans le carnet Rust. La cellule dit qu'aucune requête externe n'est reçue et que la partie de démonstration est traitée ici ; elle ne dit pas « `request` vaut `None` ».
4. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule markdown** (porte `prose-counts` du dépôt, qui a arrêté un jumeau de la série Grothendieck le 01/01 à 18:05Z).

## Rectifications exigées (01/01, cinquième passage — constats du critique, 19:33:35Z)

Les indices sont ceux du carnet source, à partir de 0. Les deux premiers constats sont `major` : chacun suffit à refuser le jumeau.

1. **Cellule 16 — sous evcxr, la liaison est précoce.** Une fonction compilée dans une cellule appelle pour toujours la version de la fonction qu'elle nomme telle qu'elle existait **au moment de sa compilation**. `appliquer_match_en_ligne` (cellule 11) continuera donc d'appeler le `match_update_draw` PROVISOIRE défini dans cette même cellule, même après que la cellule 16 a redéfini `match_update_draw`. Dans le jumeau refusé, la machinerie stable de la section 4 (`moments_bande`, `integrale_bande`, `moments_nul`, `v_draw`, `w_draw` et le `match_update_draw` stable) n'était **jamais exécutée** : le chemin câblé du match nul prenait la forme directe. **Ce qui est exigé** : dans la cellule 16, après le `match_update_draw` stable, **redéfinir `appliquer_match_en_ligne` à corps identique** — elle masque la première, et tout ce qui suit (la démonstration de la cellule 16, le traitement des parties de la cellule 25) passe par la forme stable. **Et le prouver sans rien imprimer** : un `assert!` silencieux dans la cellule 16 contrôle que le chemin du match nul exécute la forme stable — sur deux joueurs très éloignés dont l'écart type est très faible (là où la forme directe produit des moments non finis), les moments rendus par la forme stable sont finis. Les sorties des cellules 16 et 25 restent à l'identique de la source. Règle générale pour ce carnet : une fonction qui en appelle une autre ne la voit changer que si l'appelante est redéfinie **après** l'appelée, dans la même cellule ou dans une cellule postérieure.
2. **Cellule 25 — les assertions, écrites une par une.** Le quatrième passage exigeait un `assert!` silencieux ; le jumeau refusé n'en contenait **aucun**. La cellule 25 contient, dans cet ordre, des `assert!` silencieux qui contrôlent que :
   - le lecteur JSON de la cellule **échoue** sur `1-2`, sur `+1` et sur `01` ;
   - le traitement d'une partie aux rangs `1.5`, puis aux rangs `1e2`, rend le statut `invalid`, avec le motif de la source (« rang entier >= 1 »).
   La cellule n'imprime toujours que sa ligne de la source.
3. **Cellule 24 — prose.** « Hors démonstration, elle fait une démonstration locale » se contredit, et « Elle répond en JSON » ne répond à rien. Écrire : « Sans requête externe, elle fait une démonstration locale et la compare au calcul de la section 2. »


## Rectifications exigées (01/01, sixième passage — constats du critique, 21:54:15Z)

Les règles ci-dessous sont **impératives** ; elles reprennent, une par une, les constatations du critique sur le
carnet livré. Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 16 — la preuve du « chemin stable » passe par l'entrée publique.** L'assertion **n'appelle pas
   directement** la forme stable : elle appelle `appliquer_match_en_ligne` sur un cas de **match nul** et compare le
   résultat **obtenu par l'entrée publique** à la valeur attendue (celle de la forme stable). Une telle assertion
   **échoue** si `appliquer_match_en_ligne` continuait à appeler la forme provisoire compilée en cellule 11 : elle
   est donc **sensible à la liaison précoce**, ce qui est l'objet de la preuve. La forme stable et la forme
   provisoire restent, dans le carnet, **deux fonctions distinctes et nommées**.
2. **Cellule 25 — le rang est converti au moment du calcul, et la conversion sert.** La décision « match nul »
   (`nul`) est prise sur les rangs **convertis en `f64`** (comparaison des valeurs converties), et non sur les chaînes.
   La conversion est **effectivement utilisée** par la décision : elle n'est pas une variable morte ni un calcul
   cosmétique. Le cas de test exercé — deux équipes de même rang écrites de deux façons différentes — le prouve.
3. **Cellule 25 — le contrat accepte ce que `float()` de Python accepte.** Python applique `float()` aux chaînes :
   `"2"` est accepté pour `beta`, et `{"mu": "25"}` est accepté pour `initial`. Le jumeau accepte de même une
   chaîne JSON contenant un nombre (analysée, puis validée par `is_finite`), et **rejette** une chaîne non numérique
   avec **le même message** que la source. Les cas `beta: "2"` et `initial: {"mu": "25"}` sont **exercés** dans le
   carnet (valeur obtenue et statut), et les cas invalides (`"abc"`, `sigma <= 0`, `NaN`) rendent `invalid` comme
   la source. Aucune de ces entrées n'est **rejetée** par un typage plus strict que celui de la source.

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|

Aucune ligne : chaque cellule de code est comparée à la sortie stockée de la source, caractère par caractère.

Dépendances mesurées : json, math, typing

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `95eece3251af` (arbre `origin/main` = `c3c7ece3af`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
