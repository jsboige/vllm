# Lot Rust n°50 — `jsboige/CoursIA#36514`

**Un jumeau Rust** (noyau `rust`, bibliothèque standard seule) : `Geometry-03-Wu-Method-Rust.ipynb`
(méthode de Wu : pseudo-division, variable principale, ensemble de base de Gröbner, conditions
initiales). Issue ouverte le 01/01/2027 17:25:40Z, spec publiée à 17:26:08Z (commentaire **8286691674**),
réservation `[CLAIMED]` à 17:26:30Z (commentaire **8286700273**), ligne de file déposée à 17:27:29Z
(chargée par le scheduler vivant, sha `6e70cfe07605`), `leaf_check` : `feedable: true` avant et après
publication. Corpus : [`title.txt`](title.txt) · [`body.md`](body.md) · [`claim.md`](claim.md) ·
spec : [`specs/Geometry-03.md`](specs/Geometry-03.md).

## 1. Ce que le cycle du 01/01 a mesuré (cause dominante du tapis)

Neuf carnets refusés entre 15:43Z et 18:00Z l'ont été, en tout ou en partie, sur la **même** cause :
la porte `rust-conformance` demandait l'impression d'une cellule que la spec déclarait silencieuse,
le porteur obéissait, le critique refusait l'impression — SERRE-01, LANGLANDS-03, GROTH-09, GROTH-10,
GROTH-12, Droit-03, Geometry-04, RAG-04 (cellule 40), RAG-04b (cellules 20, 22, 25). Les autres
constats (largeur de champ, indices écrits en syntaxe Python, seconde voie circulaire, prose de
service, `erf` fausse hors des points de contrôle) sont rentrés dans les troisièmes passages.

La cause est dans le **vocabulaire** de la table `## Tolerances`, pas dans la spec :

| formulation | famille lue par la porte | effet mesuré |
|---|---|---|
| « cellule non comparable côté Rust … \| non comparée : … n'imprime rien » | `non_comparable` = **masque de colonne** (`nb_coder_integrate.py` l.3823-3880 : autant de lignes des deux côtés, un en-tête, un nombre de chaque côté) | une cellule Rust vide reste comparée strictement → la porte dit « la cellule Rust n'imprime rien » → la réparation de la porte fait imprimer le texte de la source → le critique refuse l'impression |
| « cellule à contrat d'invariants côté Rust … \| invariants, pas le commité : … » | `invariants` (l.3693-3719) | le côté Rust est **déclaré absent par contrat** (l.5035-5036) : plus aucune divergence, quoi qu'il imprime |

Le critique l'a écrit lui-même (Droit-03, 2e tour, 17:41:33Z) : « *le constat du tour 1 qui exigeait
l'impression contredisait la Tolerances de la spec (cellule 3 exemptée de rust-conformance) — ne pas
réintroduire les println!* ». Sur Geometry-04, le porteur avait même **écrit une base de Gröbner en Rust**
pour satisfaire la porte.

**Mesure** (rejeu de la vraie porte sur un jumeau synthétique, `outils/verify_specs_inv.py`) :
**20 divergences** sur les cellules déclarées avec les specs d'avant, **0** avec les specs corrigées.

## 2. La correction (12 specs, lots 47 à 50)

Les lignes « non comparée » des cellules silencieuses ou à sortie propre sont réécrites en
« invariants, pas le commité », avec le contrat exact en clair (cellule vide / sortie propre). Chaque
spec reçoit en outre un **troisième passage de rectifications** qui remplace explicitement la clause
contradictoire du passage précédent (les specs portaient deux contrats pour la même cellule) et
reprend les constats du critique, cellule par cellule. Les specs ont été **republiées avant** toute
ré-offre (commentaires 8287387590 à 8287398282, 18:00:50Z-18:01:23Z ; + Geometry-04 8287449852 et
GROTH-10 8287450671 à 18:04Z).

| lot | specs corrigées | cellules déclarées |
|---|---|---|
| 47 (`#36458`) | SERRE-01, RAG-04, RAG-04b, Echelles-01, Infer-07b | 46 · 40 · 20, 22, 25 · 1, 23 |
| 48 (`#36499`) | GROTH-09, GROTH-10, GROTH-12, LANGLANDS-03 | 2, 4 · 2, 4, 24 · 2, 16 · 18 |
| 49 (`#36513`) | Droit-03, Geometry-04 | 3 · 15, 17, 20 |
| 50 (`#36514`) | Geometry-03 | 3, 9, 20, 27 |

Versions d'avant conservées : `.tmp/cyc0730/specs_before_rowfix_20270101T175313Z/` et
`.tmp/cyc0730/specs_before_v3_*/`.

## 3. L'outil qui manque (durable)

`myia_vllm/scripts/testing/spec_declared_cells_check.py` — **avant** de publier une spec, il mesure ce
que la porte fera de ses lignes : (1) une ligne de la famille « masque » ou « stricte » qui déclare un
côté Rust sans sortie ou à sortie propre est **refusée** avec le vocabulaire à employer ; (2) un
**jumeau synthétique** (la source à `origin/main`, cellules déclarées vidées ou à sortie propre) passe
dans la vraie `conformance_divergences` : une divergence sur une cellule déclarée est un refus ;
(3) `stale_declared_rows` est rejoué. Sortie : `aucun refus` sur les 12 specs corrigées, refus motivé
sur les versions d'avant (contrôle négatif). Test : `myia_vllm/tests/test_spec_declared_cells_check.py`.

Interpréteur (le harnais s'importe) : `D:/cycle-sc21/venv-py/Scripts/python.exe -I -B`.

## 4. Ce qui reste

- Le grain Geometry-03 est **parti à 17:46:01Z avec l'ancienne spec** : il lira la correction au
  tour suivant, pas avant (le pilote lit la spec au démarrage, `nb_coder_driver.py` l.14843).
- Série du lot 48 : le portage de NLP-10 est tenu par la branche
  `nbcoder/auto-36499-nlp-10-classement-texte-naivebayes-froms-a288d3` (approuvé 17:27:22Z, poussée
  sur `origin` à `ce2d630ffb89dd7db102a30ac02ccddfbaabbcaf`, scellée, `hold_pr`) ; la PR de série
  s'ouvre quand 3 à 5 jumeaux du lot sont approuvés (règle du coordinateur, 22/12) — outil
  `grpheld.py` du kit opérateur, qui exige `HEAD == origin/main` du moment.
- Sept grains en échec ont été **ré-offerts** avec la génération suivante (18:04:34Z,
  `outils/reefeed_rowsfix.py`) : SERRE-01, Echelles-01, RAG-04, GROTH-12, LANGLANDS-03, Droit-03,
  Geometry-04. Un `retry` posé sur un grain qui n'est pas `failed` est **absorbé** par le scheduler
  (`nb_coder_scheduler.py` l.1467-1475) : il ne ré-offre rien et consomme la génération.

## 5. La seconde cause, mesurée à 18:05Z : la porte `prose-counts`

Le grain GROTH-10 a été arrêté après quatre tours par `gates-failed:prose-counts,rust-conformance`.
Le verdict ne nomme que les portes ; le journal du pilote ne garde aucun constat. Rejoué en local
(`myia_vllm/scripts/testing/built_gates_replay.py` — les trois portes : `rust-conformance`,
`prose-counts`, `prose-anchor`), le carnet construit dit tout :

| porte | ce qu'elle a trouvé | où |
|---|---|---|
| `rust-conformance` | 3 divergences « la cellule Rust n'imprime rien » (cellules 2, 4, 24) — **annulées** par la spec du 18:04Z (0 avec elle) | tableau `## Tolerances` |
| `prose-counts` | **2 compteurs** : « 198 fichiers », « 5337 lignes », dans la note 1 | porte du dépôt `check_prose_quantitative_claims.py` |
| `prose-anchor` | 0 | — |

La seconde est **auto-infligée** : la spec de 17:56:31Z demandait de citer la sortie de la cellule
silencieuse « EN ENTIER », et la sortie de la source contient précisément ces deux formes. La porte
`prose-counts` refuse, dans toute cellule markdown, un nombre immédiatement suivi de `lignes`,
`fichiers`, `cellules`, `notebooks` ou `modules`.

**Six specs portaient le même piège** (lu par `spec_declared_cells_check.py`, note ajoutée : la sortie
source d'une cellule déclarée) : SERRE-01 (46 : « 19 fichiers », « 20 fichiers »), Echelles-01 (23 :
« 77 lignes », en sortie propre), GROTH-09 (2 : « 198 fichiers », « 11860 lignes »), GROTH-10 (2),
GROTH-12 (2 : « 14528 lignes »), LANGLANDS-03 (18 : « 401 lignes »).

**Quatrième passage (18:28Z)** : dans ces huit specs, la règle est ancrée à la cellule et aux comptes
concernés (« 198 sources `.lean` », « nombre de lignes : 5337 »), et les constats du critique tombés
entre 18:00Z et 18:13Z sont repris cellule par cellule — RAG-04b (18:06:25Z) : notes 21 et 24, lecture
chiffrée vidée de ses chiffres, lien vers soi-même ; Infer-07b (18:12:49Z) : prose de service en
cellule 10, grammaire JSON des entiers en cellule 25, « `request` vaut `None` » en cellule 26 ;
GROTH-09 (18:09:32Z) : les deux sorties silencieuses. Republication à 18:30:15Z-18:30:39Z
(commentaires 8287967104 à 8287974926) ; `leaf_check` : les deux lots restent `feedable: true`.

**Quatre grains ré-offerts** à 18:31:12Z (`outils/reefeed_v4.py`) : GROTH-09 (retry 1), GROTH-10
(retry 2), RAG-04b (retry 3), Infer-07b (retry 3) — chacun relu dans l'état vivant avant l'offre
(statut `failed` exigé, génération vivante < génération offerte). **Cette offre-là a été refusée quatre
fois, faute de la lane et non de la spec** : le script portait un donneur de noyau faux (§ 7).

## 6. Ce qui reste (18:32Z)

- Les cinq grains en vol (SERRE-01, Echelles-01, RAG-04 depuis 18:06Z-18:10Z, GROTH-12 depuis
  18:13Z, Geometry-03 depuis 17:46:01Z) ont lu la spec de 18:00Z-18:01Z : le quatrième passage ne
  les atteint pas (le pilote lit la spec au démarrage) ; la porte `prose-counts` leur coûtera au pire
  un tour de réparation, la porte étant routée dans la boucle constructive.
- Le **quatrième passage** n'a été publié que pour huit specs ; les specs du lot 49 et du lot 50
  (Droit-03, Geometry-04, Geometry-03) n'ont pas de compteur dans la sortie de leurs cellules
  déclarées : aucune règle à y ajouter.
- La série du lot 48 attend toujours 3 à 5 jumeaux approuvés ; seul NLP-10 l'est.

## 7. Troisième cause, mesurée à 18:38Z : une ligne de file refusée avant tout travail (`refused-target-unresolved`)

**Ce qui s'est passé.** Les quatre lignes déposées à 18:31:12Z ont été refusées une par une, 31 s chacune,
sans appel de modèle : RAG-04b (18:32:18Z → 18:32:49Z), Infer-07b (18:34:23Z → 18:34:55Z), GROTH-09
(18:36:30Z → 18:37:02Z), GROTH-10 (18:42:35Z → 18:43:06Z). Verdict : `refused-target-unresolved`.

**La cause, lue dans le journal du pilote** (`live/runs/issue-36458-837be247/driver.log`) :
`--meta-from MyIA.AI.Notebooks/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb is absent from
origin/main (c0172cf91e)`. Les deux copies de `reefeed_v4.py` (celle de `.tmp/cyc0730/` et celle de
`outils/`, empreinte commune `78fb862f9e1d`) portaient cette constante. **Ce chemin n'a jamais existé sur
`origin/main`** (historique de toutes les refs lu à 18:40Z) ; le donneur vit sous `GenAI/` depuis sa
création le 30/12 (`432a620a6f3`, #36092) : `MyIA.AI.Notebooks/GenAI/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb`
(kernelspec `rust`, 7 cellules, lu à 18:40Z). Les quinze autres scripts portant un donneur (lots 46 à 50 et
copie de travail, `grep ^META`) portaient l'un ou l'autre des deux chemins vérifiés présents sur
`origin/main`. **La constante a été tapée de mémoire au lieu d'être recopiée** d'un script qui marchait.

**Ce que le refus n'a pas coûté, et ce qu'il a coûté.** Aucun jeton, aucun carnet, aucune branche ; quatre
lancements de 31 s, chacun compté `failed`, chacun tenant un créneau de lancement (300 s entre deux départs
sur le siège).

**Pourquoi rien ne l'avait dit avant.** Le `load_queue` du scheduler valide la forme d'un chemin
(`_check_repo_rel_nb`), pas sa présence sur l'arbre : à 18:46Z, il accepte encore la ligne fausse (1/1,
`sha256=a6bba1f6af97`). Seul le pilote lit l'arbre, à l'étape 0 (`_launch_target_gap`, l.15760-15800).

**L'outil durable** : [`queue_line_check.py`](../../../scripts/testing/queue_line_check.py) pose au dépôt
les quatre questions que le pilote pose au lancement, dans son ordre (`target-already-exists`,
`meta-from-not-found`, `source-nb-absent`, cible absente d'une correction), sur un clone en lecture seule
(`git ls-tree`, sans `fetch`), et ne refuse rien quand git ne répond pas. Sur la ligne fausse de 18:31Z :
`REFUS … meta-from-not-found`, exit 1. Huit tests (`tests/test_queue_line_check.py`).

**La correction.** Constante remise à son chemin réel dans les deux copies de `reefeed_v4.py` (18:44Z) ;
[`outils/reefeed_v5.py`](outils/reefeed_v5.py) ajoute la garde au script de ré-offre lui-même (aucune ligne
déposée si le donneur, une source ou — pour une création — la cible n'est pas dans l'état attendu sur
`origin/main`). **Offre de 18:42:25Z** : RAG-04b (retry 4), Infer-07b (retry 4), GROTH-09 (retry 2),
Geometry-03 (retry 1) ; **offre de 18:47:05Z** : GROTH-10 (retry 3). **RAG-04b a passé l'étape 0 à
18:44:41Z** : en vol.

**Geometry-03 (lot 50), verdict de 18:21:36Z** : `gates-failed:rust-conformance`. Le grain lancé à
17:46:01Z avait lu la spec de 17:26:08Z. Sur le carnet réellement construit
(`live/runs/issue-36514-322288cb/nb_36514_built.ipynb`), `built_gates_replay.py` donne, avec la spec de
17:26Z, 2 divergences (cellule 9 : ligne de tolérance « non comparable » non applicable, « aucune valeur
lue dans la colonne `sympy.prem` », la cellule reste donc comparée strictement ; cellule 20 : « la cellule
Rust n'imprime rien »), et avec la spec republiée à 18:00:50Z (commentaire 8287387590) : **0 divergence,
0 compteur, aucun chiffre sans sortie**. D'où la ré-offre.

**Règle (ajoutée aux deux du § 1 et du § 5)** : *une constante de chemin ne se tape pas, elle se recopie
d'une ligne qui a déjà passé l'étape 0 ; et aucune ligne ne se dépose sans avoir été lue par
`queue_line_check.py`.*

**Ce qui reste (18:47Z)** : 8 en vol (SERRE-01, Echelles-01, RAG-04, RAG-04b, GROTH-12, LANGLANDS-03,
Droit-03, Geometry-04), 4 en attente (GROTH-09, GROTH-10, Infer-07b, Geometry-03). Non mesuré : les
verdicts des huit ; une ligne refusée pour `target-already-exists` ou `source-nb-absent` (l'outil les lit
sur le même code, mais aucun cas réel ne les a encore exercés).

## 8. Sécurité (trouvée en route, 18:58Z) : des adresses du siège dans le dépôt public

En relisant les journaux de rejeu du lot 45 pour répondre à une revue, la lane a lu la bannière de l'écouteur
du noyau .NET : **sept journaux suivis** (`lot45/series45/replay_*.out`, `lot42/series42/replay_*.out`) portent
quatre adresses IPv6 globales du siège, une adresse IPv4 privée et les sous-réseaux WSL et Hyper-V — dans un
dépôt public, depuis les commits `16b25bf860` (06:51:08Z) et `ff90eb1dac` (07:11:51Z). Le README du lot 45
les déclarait « non versionnés ». **Cause** : les journaux ont été recopiés dans le dépôt sans être lus.

**Geste (19:05Z)** : `outils/scrub_replay_logs.py` retire de chacun les 30 lignes de bannière et garde les
lignes de preuve (une par cellule, « cells with output differences: 0 ») — 210 lignes retirées, 7 fichiers.

**Le même regard, plus large** (`git grep`) : neuf adresses publiques de l'ancienne « carte connue » d'octobre
(le site, un poste, deux machines, deux visiteurs) étaient encore dans onze fichiers suivis. Les cinq documents
de la lane ont été nettoyés à 19:05Z — 240 remplacements, chaque adresse par son empreinte `<ip sha256[:12]>`,
la même adresse gardant la même empreinte d'un fichier à l'autre (`ROUND2_20261221.md`,
`nbcoder_wave12_rust_supply/NOTES.md`, `v0320_fstier/NOTES.md`, `current-state-history.md`, la spec archivée du
15/12). Les deux scripts de ce passage (`scrub_public_ips.py`, `leak_census.py`) **ne sont pas versionnés** :
ils portent les adresses en clair. **Six fichiers restent**, et n'ont pas été touchés : le registre de
surveillance et son code (`traffic_identity_registry.json`, `leaked_key_monitor.py`), leur test, un jeu
d'unités, deux documents de sièges d'autres lanes — le code en dépend, c'est une tâche dédiée. **Non mesuré** :
les autres adresses publiques (visiteurs quelconques) que les notes de trafic peuvent encore contenir.

**Garde durable** : [`tests/test_public_repo_addresses.py`](../../../tests/test_public_repo_addresses.py) lit
ce que git suit — bannière d'écouteur et IPv6 globale, lien-local ou ULA : nulle part ; les neuf adresses
connues (par empreinte, jamais en clair dans le test) et les IPv4 privées : aucun **nouveau** fichier (deux
listes de départ figées : 6 et 50 fichiers). Quatre tests, 4 s.

**Ce que ce geste ne fait pas** : les adresses restent dans l'historique git du dépôt public. Le réécrire
n'est pas un geste de la lane (branche partagée, neuf PR ouvertes d'autres lanes) : question au registre.

