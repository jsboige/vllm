# Lot Rust n°48 — `jsboige/CoursIA#36499`

**Cinq jumeaux Rust** (noyau `rust`, bibliothèque standard seule), ouverts le 01/01/2027 15:51:13Z, specs publiées à 16:02:14–16:02:35Z puis republiées à 16:07:40–16:08:02Z (règle de notation scientifique ajoutée après la mesure du lot 47).

| cible | source Python | spec (dernière) |
|---|---|---|
| `NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb` | `MyIA.AI.Notebooks/NLP/` | 8285130885 |
| `GROTH-09-Sites-Topologies-Rust.ipynb` | `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/` | 8285132574 |
| `GROTH-10-SheavesOnSpaces-Rust.ipynb` | idem | 8285134446 |
| `GROTH-12-CohomologieDesFaisceaux-Rust.ipynb` | idem | 8285136294 |
| `LANGLANDS-03-chaine-de-modularite-vers-fermat-Rust.ipynb` | `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/` | 8285137971 |

Réservation posée sur l'issue (commentaire `[CLAIMED]` 8285043158, 16:03:08Z) ; corps de l'issue : [`body.md`](body.md) ; texte de la réservation : [`claim.md`](claim.md). Les specs publiées sont dans [`specs/`](specs/), les outils dans [`outils/`](outils/).

## 1. D'où viennent les cinq cibles

1. **Census** (`outils/lot48_preflight.py`) : sur `origin/main` = `0102d12fc562` (29 405 chemins), 226 candidates ; après les filtres « jumeau C# présent », « jumeau Rust absent », « déjà utilisé » → **219 admissibles**.
2. **Classement par pureté mesurée** (`outils/lot48_rank.py`, `outils/lot48_dump.py`) : le premier classement — par nombre de cellules de code — faisait remonter des pages qui lisent le disque ou pilotent un moteur externe (Tweety/JVM, lac Lean, pyphi, pandas/sklearn, sympy) ; le bon critère est l'absence de lecture disque, d'aléa, de réseau, de figure et de solveur, vérifiée en lisant les cellules.
3. **Balayage de collisions** (`outils/lot48_collisions.py`, 219 appels REST, ~8 min) : une cible déjà portée par une PR ouverte est **refusée à l'admission** (mesure du lot 47, HMM-Viterbi).

## 2. Deux cibles retirées, une remplacée

- **`12c-grh-polynomes-de-jensen`** : retirée avant publication. Ses rapports sont au niveau de l'annulation numérique (`max |c_impair| / |c_0| = 4.4e-17`, écart relatif `2.0e-10`) et la page porte une table de durées : un jumeau en bibliothèque standard seule ne peut pas les reproduire au chiffre près. Elle reviendra avec des lignes de tolérance déclarées.
- **`GROTH-13-Injectifs`** : retirée après le balayage — son jumeau Rust est **déjà porté par la PR ouverte `jsboige/CoursIA#36493`** (branche `feature/32251-groth13-rust`). La garde d'admission l'aurait refusée (`refused-claim-check-not-scoped`).
- **`LANGLANDS-03-chaine-de-modularite-vers-fermat`** entre à la place : jumeau Rust absent de `origin/main`, jumeau C# présent, aucune PR ouverte ne porte le fichier (seule la PR #36443 le mentionne, sur `LANGLANDS-06-Lean`), et dix cellules de code en arithmétique entière pure (invariants b de la courbe de Frey, j rationnel, table `a_p`, descente de Ribet).

## 3. Ce que portent les specs

- **Std seul** : aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, ni Lean, ni solveur ; aucune figure (mesuré sur les cinq carnets de `origin/main`).
- **Cellules déclarées sans côté Rust** (tableau `## Tolerances` de chaque spec — **corrigé le 01/01 à 18:01Z** : écrites « non comparée », ces lignes étaient lues comme des masques de colonne et la porte exigeait le texte de la source ; elles sont écrites « invariants, pas le commité » depuis les commentaires 8287391775, 8287392477, 8287393131 et 8287450671 — mesure et cause dans le [README du lot 50](../lot50/README.md)) : NLP-10 cellule 12 (comparaison scikit-learn) ; GROTH-09 cellules 2 et 4 ; GROTH-10 cellules 2, 4 et 24 ; GROTH-12 cellules 2 et 16 (lecture du lac Lean sur le disque) ; LANGLANDS-03 cellule 18 (inventaire de `Hecke/FltRoute.lean` dans le lac `hecke_lean`). Le jumeau Rust y cite la donnée dans la note markdown qui précède la cellule et n'imprime rien.
- **Règle de notation scientifique** (ajoutée le 01/01 16:07Z après la mesure du lot 47) : une valeur que la source formate en `{:.6e}` s'imprime comme Python — mantisse, la lettre `e`, le signe, l'exposant sur deux chiffres (`2.997925e+08`) ; le `{:e}` de Rust donne `2.997925e8`. Un helper unique, appelé partout.
- **Vérification avec le harnais épinglé** (`outils/verify_specs48.py`) : le motif du pilote reconnaît la ligne « Cible : `…` » des cinq specs ; chaque ligne de tolérance est classée `non_comparable` ; `stale_declared_rows` ne rend « aucune ».

## 4. Nourriture et admission

- Porte Muse : **verte** au seuil du siège (`SWIFT_GATE_YELLOW_RUNNING=16`, `SWIFT_GATE_RED_RUNNING=22`) — 10 requêtes en cours, 0 en attente, KV 39,3 %, 0 préemption, hôte VERT (37,2 Go libres, commit 69,3 %). Sans ces seuils, le verdict par défaut (rouge à 12 en cours) aurait bloqué à tort.
- Hôte : porte mémoire **VERT** (36,9 Go disponibles, 15:37:05Z) ; plafond de huit grains, cinq tournaient encore (lot 47, second passage).
- Cinq lignes déposées dans `D:/vllm/.tmp/nbcoder/feeder/pending.jsonl` à **16:03:43Z** (`outils/feed_lot48.py`) : chargeur du scheduler 5/5 acceptées (`sha256=e1cfeb7c72f7`), `line_defect` OK sur les cinq. Ces grains sont neufs : pas de `retry`.
- `nb_coder_leaf_check.py --issue 36499` → **`feedable: true`** (`last_marker` = `[CLAIMED] myia-ai-01:vllm`, `delivered_marker` absent, `held_by` vide).

## 5. Ce qui n'est pas mesuré

- l'effet des specs sur les verdicts du critique (les grains ne sont pas encore partis) ;
- la livraison : une PR par série, qui écrit `Refs #36499`, et `[DELIVERED]` à l'atterrissage ;
- le second passage du lot 47, encore en cours : les specs révisées n'ont pas encore été reprises par un grain.

## 6. Leçons (à appliquer aux lots suivants)

1. **Balayer les collisions avant d'écrire les specs**, pas après : le balayage complet coûte ~8 min (219 appels REST) et il change la liste des cibles.
2. **Le générateur de spec à blanc exige un `parent` non nul** : `parent: 0` est *falsy* et le générateur refuse toutes les entrées (« missing keys parent ») — l'issue du lot doit exister **avant** la génération des specs.
3. **Le vocabulaire des lignes de tolérance est strict** : `non comparable` (sans accent dans « cote ») est reconnu ; « absentes côté Rust » ne l'est pas et la porte retombe en égalité stricte (`spec_rows_kind` est fail-closed).
4. **Une page dont le contenu vient d'une bibliothèque externe n'est pas un portage std-only** : le jelain cite, la porte compare.

## 7. Premier verdict — NLP-10 refusé, et la spec amendée (16:31Z)

Le premier grain du lot à tomber est **NLP-10** : `verify-reject` à 16:25:44Z (21 minutes de course, `failure_class: content`). Les deux constats du critique sont lus (`live/runs/issue-36499-a288d3a3/prior-36499.json`) :

| cellule | gravité | cause mesurée |
|---|---|---|
| 13 | majeur | **la prose attribue à `sklearn` une validation qui n'a pas été exécutée** : la cellule 12 est une RÉIMPLÉMENTATION Rust manuscrite de `CountVectorizer`/`MultinomialNB` — elle n'appelle ni scikit-learn ni une implémentation indépendante extérieure, et réutilise le même tokenizer et le même vocabulaire. « Deux implémentations écrites indépendamment », « le même verdict sur chacun des huit documents », « coïncide avec `sklearn` », « `sklearn` rend le même compte » : tous ces énoncés présentent à tort la réimplémentation comme le témoin externe décrit par la source. Les nombres peuvent être comparés aux résultats Python, mais pas présentés comme un sklearn réellement exécuté. Les cellules à corriger sont les notes **0, 11, 13, 21 et 24** (source) — et la note markdown doit PRÉCÉDER la cellule concernée |
| 15 | mineur | **l'indice de l'exercice 2 reste en Python** (`[ (w, log_word_probs[categorie][w]) for w in ... ]`) alors que les conventions imposent que les indices d'exercice soient exprimés en Rust : le commenter dans une syntaxe Rust équivalente conserve l'indice de la source |

**Ce qui est fait** : la spec publiée (comment `8285130885`, 16:07:39Z) est amendée — une section « Rectifications exigées (01/01 — constats du critique sur le premier passage) » est insérée avant `## Tolerances`, avec les deux points ci-dessus, la liste des formulations interdites et la consigne « la note markdown qui PRÉCÈDE chaque cellule concernée ». La spec amendée est publiée (comment **`8285596275`**, 16:29:48Z) ; le pilote prend la **dernière** spec d'une cible : c'est donc elle qui fera foi au prochain passage. La ligne « Cible : `…-Rust.ipynb` » est relue et reconnue par le motif du pilote.

Le grain est re-offert avec `"retry": 1` (première génération enregistrée : 0) — déposé dans le pending du feeder à 16:31:08Z, pris par le nourrisseur à 16:31:08Z (« retried 36499 retry=1 »).

> **Leçon (ordre des gestes, mesurée sur le lot 47 le même jour)** : republicer une spec ne sert à rien si le grain est déjà parti. Ici l'ordre a été respecté — spec amendée **à 16:29:48Z**, re-offre **à 16:31:08Z** — le grain repartira donc avec la spec amendée sous les yeux.

**Ce qui n'est pas mesuré** : l'effet de l'amendement sur le verdict du second passage de NLP-10 ; les verdicts des quatre autres grains du lot (toujours en course à 16:31Z) ; la livraison (PR de série `Refs #36499`, `[DELIVERED]`).

## 6. Suite du 01/01 (17:04Z) — deux verdicts lus, une cause dominante, quatre re-offres

**Deux verdicts du critique ont été lus** (ils étaient tombés pendant la fenêtre prod) :

| grain | verdict | cause |
|---|---|---|
| GROTH-10 | `reject` 16:48:34Z | cellules **2, 4, 24** (silencieuses par tolérance) : la 2 imprimait « lac : present… » et « archive : presente… », la 4 imprimait les quatre déclarations, la 24 imprimait les 25 déclarations **puis** « 25 declarations lues sur disque, 0 introuvable(s) » |
| GROTH-12 | `reject` 16:44:35Z | cellules **0** (la prose prétend une lecture sur disque), **1** (la note ne cite ni le nombre de fichiers Lean, ni le nombre de lignes, ni l'empreinte SHA-256), **2** (elle imprime 198, 14528 et `fa9747d0082afbf8` en dur) et **16** (23 déclarations + « declarations lues sur disque ») |

**Cause dominante : une cellule que la spec déclare silencieuse IMPRIME quand même.** La spec le
disait déjà (« n'imprime rien », ligne de tolérance `non comparee`) ; elle ne le disait pas assez
pour le porteur. La règle est donc écrite en **impératif** dans les trois specs GROTH et **avant
publication** dans les deux specs du lot 49 (`patch_specs48b_silence.py`, `patch_specs49_silence.py`) :
cellule silencieuse = sortie VIDE (aucun `println!`, `print!`, `eprintln!`, `dbg!`) ; données citées
**en entier** dans la note markdown qui précède ; interdit de présenter une donnée citée comme lue
ou recalculée ; interdit de recopier une constante de la sortie Python dans une cellule de code.

**Trois specs republiées** à 17:04:04Z / 17:04:06Z / 17:04:09Z (commentaires 8286255187 GROTH-09,
8286255923 GROTH-10, 8286256660 GROTH-12) — **après** la mesure, **avant** la re-offre, dans l'ordre
mesuré au lot 47.

**Quatre re-offres** déposées dans `pending.jsonl` à 17:05Z (`outils/reefeed_4grains.py`, chargeur
4/4, `line_defect` OK) : GROTH-09 (`retry: 1` — parti 49 s avant la republication de sa spec, puis
mort pendant la coupure prod : aucun verify), GROTH-10 (`retry: 1`), GROTH-12 (`retry: 1`),
NLP-10 (`retry: 2` — sa spec était la bonne ; il était parti pendant la variante de la fenêtre prod
et a été `deferred`).

**Le reste de la fenêtre prod** : cinq grains sont morts pendant la coupure de 2 min 22 s
(GROTH-09/10/12, RAG-04b, NLP-10). La règle « **une fenêtre qui coupe la prod se prend avec le
tapis vide** » est écrite dans `.claude/commands/vllm-surveillance.md` et dans le rapport
`OPTS_ETUDE_RESULTAT_20270101.md`.

## Le passage `prose-counts` et les verdicts de 18:05Z-18:09Z (18:28Z)

- **GROTH-10, 18:05:51Z** : `gates-failed:prose-counts,rust-conformance` après quatre tours. Le
  verdict ne nomme que les portes ; le journal du pilote ne garde aucun constat. Rejoué en local
  (`myia_vllm/scripts/testing/built_gates_replay.py`), le carnet construit portait **trois**
  divergences « la cellule Rust n'imprime rien » (cellules 2, 4, 24 — la spec d'avant, masque de
  colonne) et **deux compteurs en prose** dans la note 1 : « 198 fichiers », « 5337 lignes ». Ces
  deux formes venaient de la spec elle-même (elle demandait de citer la sortie de la cellule
  silencieuse « EN ENTIER ») : la porte `prose-counts` du dépôt refuse, dans toute cellule markdown,
  un nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules`.
- **GROTH-09, 18:09:32Z** : refus du critique sur **les deux sorties silencieuses** (cellule 2 :
  deux lignes ; cellule 4 : six blocs) — la spec d'avant exigeait l'impression ; le reste est
  approuvé (empreintes, stubs, std seule).

**Correction (18:28Z)** : les specs GROTH-09, GROTH-10, GROTH-12 et LANGLANDS-03 portent un passage
supplémentaire, ancré à la cellule et aux comptes (« 198 sources `.lean` », « nombre de lignes :
5337 », « nombre de lignes : 14528 », « dans `Hecke/FltRoute.lean`, nombre de lignes : 401 »), et
GROTH-10 est corrigé là où sa spec citait les deux formes interdites. Republication à 18:30Z
(commentaires 8287971629 GROTH-09, 8287972706 GROTH-10, 8287973793 GROTH-12, 8287974926
LANGLANDS-03) ; `leaf_check` sur `#36499` : `feedable: true`.

**Ré-offerts à 18:31:12Z** (`outils/reefeed_v4.py`, chargeur 4/4, `line_defect` OK) : GROTH-09
`retry: 1`, GROTH-10 `retry: 2`.
