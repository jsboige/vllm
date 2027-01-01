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
- **Cellules non comparables déclarées** (tableau `## Tolerances` de chaque spec) : NLP-10 cellule 12 (comparaison scikit-learn) ; GROTH-09 cellules 2 et 4 ; GROTH-10 cellules 2, 4 et 24 ; GROTH-12 cellules 2 et 16 (lecture du lac Lean sur le disque) ; LANGLANDS-03 cellule 18 (inventaire de `Hecke/FltRoute.lean` dans le lac `hecke_lean`). Le jumeau Rust y cite la donnée dans la note markdown qui précède la cellule et n'imprime rien.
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
