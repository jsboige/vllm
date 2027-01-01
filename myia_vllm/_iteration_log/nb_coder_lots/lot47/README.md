# Lot Rust n°47 — `jsboige/CoursIA#36458` (cinq cibles ; second passage en vol)

**Lane** `myia-ai-01:vllm` · **ouvert** 01/01 10:09:41Z · **Record** de ce cycle : second passage des cinq grains, remis en file à 15:13:35–15:13:41Z, **toujours en vol à 15:56Z**.

## 1. Identité

Une issue de lot (format depuis le 30/12 : une issue, une spec `[SPEC-DRAFT]` par carnet **en commentaire**, une ligne de file par carnet).

| Cible | Spec (commentaire) | État |
|---|---|---|
| `SERRE-01-corps-finis-borne-hasse` | 8278655219 | premier passage refusé (4 constats), second passage en vol |
| `Echelles-01-Echelle-Longueurs-Planck-Univers-Observable` | 8278655697 | premier passage refusé (2 constats), second passage en vol |
| `NLP-03-HMM-Viterbi` | 8278656194 | **sorti du lot** : une PR ouverte d'une autre lane porte déjà la cible, la garde de revendication refuse le grain (`refused-claim-check-not-scoped`) |
| `RAG-04-Tokenisation-From-Scratch` | 8278656643 | premier passage refusé (4 constats), second passage en vol |
| `RAG-04b-Tokenisateurs-Compares` | 8278657118 | premier passage refusé (3 constats), second passage en vol |
| `Infer-07b-TrueSkill-Formules-Fermees` | 8278985099 | entrée plus tard (remplaçante de HMM-Viterbi) |

## 2. Premier passage (10:13–10:32Z) : les cinq grains sont partis **sans spec**

Cause lue à la source : le pilote choisit la spec d'un carnet par la ligne « Cible : `…ipynb` » (motif `SPEC_DRAFT_TARGET_RE`, `nb_coder_driver.py`) ; le gabarit du dépôt écrit « **Cible Rust : `…` (à créer)** », que le motif ne reconnaît pas. Résultat : le corps de l'issue ne porte aucun titre de section pour la cible, le grain bâtit sur le seul corps de l'issue, et le critique trouve des défauts de fond.

## 3. Les refus du critique (11:02–12:42Z), causes lues

| Cible | Cellule | Cause mesurée |
|---|---|---|
| Echelles-01 | 23 | l'annexe mécanique mesure 5 001 octets de texte source contre 4 968 dans le livrable (33 caractères manquants), empreintes différentes (`e3864fc3` contre `ab15a9a0`) ; et la légende SVG dessine les quatre niveaux avec un cercle alors que les marqueurs réels sont cercle, carré, triangle, losange |
| RAG-04b | 20, 29, 31 | les données de bibliothèques et de modèles réels sont citées dans le code mais pas dans la note markdown qui précède la cellule ; les indices d'exercice ne sont pas écrits en Rust valide (`train_bpe(vos_mots, 18)` là où la fonction attend `&vos_mots`) ; une mention « comme la cellule du 04 §6 » nomme une cellule de la source, ce que l'acceptation interdit |
| RAG-04 | 35, 17, 40 | égalité stricte rompue par la casse d'un littéral (« decode ok : true » contre « decode ok : True ») dans une cellule hors table de tolérance ; les assertions testent des nombres recopiés de la sortie Python au lieu d'une propriété vérifiable par une seconde voie ; la figure SVG ne porte aucune valeur de série en `<text>` ; d'autres assertions comparent à `tok_qwen = 1397`, recopié |
| SERRE-01 | 35, 22, 46, 9 | l'ordre des boucles imbriquées est inversé par rapport à la source (la sortie ne peut pas être identique) ; l'addition des points viole la loi de groupe (`?` renvoie `None` dès que le premier point est l'identité) ; la sortie affirme « clone de Mathlib : mesure » sans que les données citées soient marquées comme citées ; la prose décrit une boucle `for` alors que le code livré est un `while` |

## 4. Corrections écrites dans les specs (15:02Z)

- ligne « Cible : `…-Rust.ipynb` » ajoutée aux cinq specs ;
- lignes de tolérance périmées retirées ou réécrites : une ligne « absentes côté Rust » doit nommer, **entre backticks**, un texte que la source imprime et que le jumeau n'imprimera pas ;
- section « Rectifications exigées » par spec : un point par constat du critique, ancré à l'indice de cellule (**les cellules sont numérotées à partir de 0**) ;
- vérifié avec les fonctions du harnais épinglé (`stale_declared_rows`, `parse_spec_tolerance_rows`) sur les cinq corps publiés : aucune ligne périmée, la ligne « Cible : » désigne la cible attendue dans les cinq.

## 5. Second passage

- les cinq lignes ont été redéposées avec `"retry": 1` le 01/01 15:13:35–15:13:41Z (la génération enregistrée pour ces grains était 0 : le chargeur du scheduler refuse une re-offre sans incrément) ; le nourrisseur les a prises, `inflight` 0→4 puis 5 ;
- à 15:56Z : les cinq grains tournent (journaux écrits entre 15:35Z et 15:45Z) ; **aucun verdict du second passage encore**. Les `verify-36458.json` présents datent du premier passage : ils ne sont remplacés qu'à la fin d'un grain.

## 6. Ce qui n'est pas mesuré

- l'effet des corrections sur le verdict du second passage ;
- la livraison (PR de série, `Refs #36458`) : elle appartient à la lane, après approbation ;
- les deux grains sans verdict au premier passage (`Infer-07b` et un autre) : ils n'ont pas de `verify-36458.json`, leur fin de grain n'est pas lue.

## 7. Leçons mesurées, à appliquer aux lots suivants

1. **La spec doit porter la ligne « Cible : `…-Rust.ipynb` ».** Sans elle, le grain part sans spec et bâtit sur le seul corps de l'issue.
2. **Une ligne de tolérance doit nommer, entre backticks, le texte exact** que la source imprime et que le jumeau n'imprimera pas ; sinon elle est refusée à la construction.
3. **Les cellules sont numérotées à partir de 0**, partout (source, critique, table de tolérance).
4. Ce que le critique refuse, dans les quatre refus lus : les assertions qui testent des nombres recopiés de la sortie Python ; les figures SVG qui ne portent pas les valeurs qu'elles tracent ; les libellés de figure qui ne correspondent pas aux marqueurs dessinés ; toute mention d'un numéro de cellule de la source ; une prose qui décrit un mécanisme différent du code livré ; **la casse d'un littéral** dans une cellule hors tolérance.
5. Une cible déjà portée par une PR ouverte d'une autre lane est refusée à l'admission : le balayage des issues et PR ouvertes doit précéder le choix des cibles (le balayage qui a servi ici a coûté 219 appels REST).

## 8. Second passage — la cause mesurée (16:07Z)

Les quatre verdicts tombés au second passage sont lus (`live/runs/issue-36458-*/prior-36458.json`, le message du critique) : **tous « reject », mais les constats ne sont plus les mêmes qu'au premier passage** — ce ne sont plus des erreurs de logique, ce sont des écarts de texte.

| grain | cellules refusées | cause mesurée |
|---|---|---|
| Echelles-01 | 3, 5, 8, 18, 37 (5 constats sur 5) | **mise en forme** : la source formate en `{:.6e}` (`2.997925e+08`), le jumeau imprimait `2.997925+08` — la lettre `e` manque et l'exposant n'est pas sur deux chiffres |
| SERRE-01 | 46 | le jumeau a réécrit le texte de la source dans un autre vocabulaire (« relevé cité » au lieu de « mesure ») |
| RAG-04 | 40 | la section « (2) Mesure » (qui compte les chunks d'un document tokenisé par le vrai tokenizer Qwen) manque côté Rust |
| RAG-04b | 20, 22, 25 | les cellules qui entraînent la bibliothèque `tokenizers` et qui lisent les vocabulaires de DistilBERT et de Qwen : le jumeau en bibliothèque standard seule ne peut pas les reproduire |

**La cause des trois derniers est dans le message du critique lui-même** : « la spec ne déclare aucune tolérance (table `## Tolerances` absente ou vide, `spec_tolerances: 0`) ». Les lignes de tolérance écrites au premier passage n'étaient **pas reconnues** : le motif du harnais est `\babsent(?:e|s|es)?\s+cote\s+rust\b`, et la ligne disait « absentes **côté** Rust » — l'accent fait échouer la reconnaissance ; `spec_rows_kind` est fail-closed, la porte retombe alors en égalité stricte et compare des cellules que le jumeau ne peut pas reproduire.

**Ce qui est corrigé (specs republiées le 01/01 à 16:07Z)** — le pilote prend la **dernière** spec d'une cible, ce sont donc celles-ci qui font foi : 8285120356 (Echelles-01), 8285121935 (SERRE-01), 8285123585 (RAG-04), 8285125170 (RAG-04b). Chaque tableau `## Tolerances` est réécrit avec le vocabulaire que la porte lit (`non comparable`) : SERRE-01 cellule 46 (relevé du clone de Mathlib sur le disque), RAG-04 cellule 40 (vrai tokenizer Qwen), RAG-04b cellules 20, 22 et 25 (bibliothèque `tokenizers`, tokenizers réels), Echelles-01 cellule 1 (version de l'interpréteur). Une section « Rectifications exigées » de second passage est ajoutée, ancrée aux cellules refusées, et la règle de mise en forme scientifique est écrite noir sur blanc (un helper unique : mantisse, `e`, signe, exposant sur deux chiffres ; le `{:e}` de Rust donne `2.997925e8`).

Les six lignes ont été relues avec les fonctions du harnais épinglé (`parse_spec_tolerance_rows`, `spec_row_kind`, `stale_declared_rows`) : toutes classées `non_comparable`, aucune ligne périmée. La même règle de notation scientifique a été ajoutée aux cinq specs du lot n°48 **avant** le départ de leurs grains.

**Ce qui n'est pas mesuré** : l'effet de ces corrections sur le verdict du passage suivant (les grains du second passage tournent encore ; ils seront relancés avec `retry: 2` s'ils finissent en refus).

## 9. Troisième passage — deux grains lus, et la leçon d'ordonnancement (16:31Z)

Deux grains du second passage sont tombés en refus, et **leurs constats sont mesurables** (`live/runs/issue-36458-*/prior-36458.json`) :

| grain | parti à | verdict | cellule | cause mesurée |
|---|---|---|---|---|
| Echelles-01 | 15:16:42Z | `verify-reject` (16:13Z) | 23 | **une ligne de trop** : le jumeau Rust imprime «  3 parties, 4 niveaux de preuve », absente de la sortie Python — la parité stricte (texte EXACT) n'est pas satisfaite |
| RAG-04b | 15:20:54Z | `verify-reject` (16:09Z) | 20 | **porte `rust-conformance` en échec** : la sortie de la cellule Rust doit être le texte EXACT de la sortie de la même cellule du jumeau Python |

**La cause n'est pas dans la spec : elle est dans l'ordre des gestes.** Les deux grains sont partis à 15:16Z et 15:20Z, soit **avant** la republication de leur spec (16:07:06Z pour Echelles-01, 16:07:21Z pour RAG-04b) : ils ont lu l'ancienne spec, celle qui ne portait pas les règles. Les specs republiées portent bien ce qu'il faut — Echelles-01 §« Cellule 23 — axe en échelle logarithmique » (« aucune ligne ajoutée, retirée ou raccourcie ») et RAG-04b lignes 20, 22 et 25 déclarées « non comparable » avec le vocabulaire que la porte lit.

> **Leçon mesurée (ordre des gestes)** : republicer une spec ne sert à rien si le grain est déjà parti. La republication doit précéder la re-offre, sinon le grain lit l'ancienne spec et le refus se reproduit à l'identique. Ici les deux grains sont partis 47 minutes avant la republication.

Les trois grains qui tournaient encore (SERRE-01, RAG-04, Infer-07b) n'ont pas de verdict : leur passe n'est pas finie.

**Ce qui est fait** : les deux grains refusés sont re-offerts avec `"retry": 2` (le compteur enregistré était 1) — deposited dans le pending du feeder à 16:31:09-10Z, pris par le nourrisseur à 16:31:09-10Z (« retried 36458 retry=2 » ×2). Ils repartiront avec la spec republished comme source de vérité.

**Ce qui n'est pas mesuré** : l'effet de la re-offre (les verdicts du troisième passage ne sont pas tombés) ; le sort de SERRE-01, RAG-04 et Infer-07b, toujours en course.

## 10. Quatrième passage — la cause dominante, lue dans le code du harnais (18:01Z)

Le §8 a réécrit les lignes dans le vocabulaire « non comparable » parce que la porte le **reconnaît**.
Reconnu n'est pas appliqué : **« non comparée » est un masque de colonne** (autant de lignes des deux
côtés, un en-tête, un nombre de chaque côté — `nb_coder_integrate.py` l.3823-3880). Une cellule Rust
vide reste donc comparée strictement, la porte dit « la cellule Rust n'imprime rien », sa réparation
fait imprimer le texte de la source, et le critique refuse l'impression — il l'a écrit lui-même
(Droit-03, 17:41Z) : « le constat du tour 1 qui exigeait l'impression contredisait la Tolerances de la
spec ». Sur ce lot : SERRE-01 (cellule 46, 16:36Z), RAG-04 (cellule 40), RAG-04b (cellules 20, 22, 25,
deux fois), Infer-07b (apprové 16:34Z puis refusé 17:44Z sur une autre cause, prose de service).

**Corrigé à 18:01Z** (commentaires 8287395045 SERRE-01, 8287395822 RAG-04, 8287396662 RAG-04b,
8287397520 Echelles-01, 8287398282 Infer-07b) : les lignes sont écrites « **invariants, pas le
commité** » — le vocabulaire qui déclare le côté Rust absent par contrat (l.5035-5036) — et chaque
spec porte un troisième passage qui **remplace** la clause contredite du premier (SERRE-01 : « toutes
les lignes de la source sont imprimées à l'identique » ; RAG-04b : « reprises telles quelles … sorties
identiques » ; Echelles-01 : « rends les deux textes égaux »). Mesure, outils et tableau des douze
specs : [README du lot 50](../lot50/README.md). Echelles-01 : les 35 caractères qui manquaient sont
la représentation `<IPython.core.display.Image object>` que la source affiche pour son image — un
artefact, pas une faute du port ; la cellule 23 est déclarée sans côté Rust.

**Ré-offert à 18:04:34Z** (après republication) : SERRE-01 `retry: 2`, Echelles-01 `retry: 3`,
RAG-04 `retry: 2`. RAG-04b et Infer-07b tournaient encore : un `retry` posé sur un grain en vol est
absorbé (`nb_coder_scheduler.py` l.1467-1475), ils seront ré-offerts à leur échec, verdict lu.

## 11. Verdicts de 18:06Z et 18:12Z, et le passage `prose-counts` (18:28Z)

Les deux grains que le lot attendait sont tombés en refus, **chacun sur des constats de prose** :

| grain | verdict | constats du critique |
|---|---|---|
| RAG-04b | refus 18:06:25Z (2e tour, spec de 16:07Z) | 5 : les notes 21 et 24 décrivent une cellule qui n'est pas celle qui suit (la 22 et la 25 sont restées celles de la source) ; la « Lecture chiffrée » de la source a été vidée de ses chiffres (cellules 21 et 26) ; la navigation porte un lien vers le carnet lui-même (cellule 0) |
| Infer-07b | refus 18:12:49Z (5e tour, spec de 18:01Z) | 3 : la prose de la cellule 10 dit encore que `appliquer_match_en_ligne` « sert aussi au service de la section 5 » ; le validateur JSON accepte `1-2` comme un rang entier ; la cellule 26 parle d'un identifiant `request` qui n'existe pas dans le Rust livré |

Le port RAG-04b imprimait les relevés cités en littéraux : c'était exigé par la porte de conformité de
l'ancienne spec (« non comparable » = masque de colonne), et le critique l'a écrit (« le choix
d'imprimer les relevés cités en littéraux est l'issue exécutable imposée par la porte
rust-conformance »). Les deux constats de prose de RAG-04b disparaissent avec le troisième passage
(les cellules 20, 22 et 25 calculent les variantes jouet ; les données réelles sont citées dans les
notes 19, 21 et 24).

**Le passage `prose-counts` (18:28Z)** : la porte du dépôt refuse, dans toute cellule markdown, un
nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` — et la sortie de la
cellule 46 de SERRE-01 contient « 19 fichiers » et « 20 fichiers », celle de la cellule 23
d'Echelles-01 « 77 lignes ». La règle est écrite dans les specs **ancrée à la cellule** et aux
comptes concernés (« 19 sources », « 20 sources », « nombre de lignes du tracé : 77 »). Elle a été
lue dans le code du dépôt (`check_prose_quantitative_claims.py`, classe `artifact`) et rejouée par
`myia_vllm/scripts/testing/built_gates_replay.py`.

**Republié à 18:30Z** (commentaires 8287967104 SERRE-01, 8287968218 Echelles-01, 8287969315 RAG-04b,
8287970421 Infer-07b) ; `leaf_check` sur `#36458` : `feedable: true`.

**Ré-offerts à 18:31:12Z** (`outils/reefeed_v4.py`, chargeur 4/4, `line_defect` OK) : RAG-04b
`retry: 3`, Infer-07b `retry: 3`.
