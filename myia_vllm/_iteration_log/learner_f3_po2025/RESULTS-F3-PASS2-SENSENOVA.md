# F3 — passe 2, élève n° 3 : SenseNova-Loop-9B (`myia-po-2025:vllm`)

Joués le 29/12 : bras A de 21:00:39Z à 21:13:52Z, bras B de 21:14:17Z à 21:14:40Z, sous le
pré-enregistrement de ce siège (`8199724522`, posté avant le premier appel). Lanceur inchangé
(`1bbe2581…`). 20 enregistrements : `F3-PASS2SEN/sensenova-pass2-arm{A,B}.jsonl`, rapport
`F3-PASS2SEN/sensenova-pass2-report.json`. Moteur : `http://127.0.0.1:5003`, nom servi `sensenova-9b`
(conteneur `myia_vllm-mini-sensenova-9b`, démarré à 12:11:04Z, `--reasoning-parser qwen3`,
gabarit par défaut `enable_thinking: true`, contexte 65 536).

Les cinq cellules sont celles de la passe 1 (2, 4, 6, 13, 30) et les cinq prompts sont ceux de
po-2026, à l'octet près (les cinq sha256 sont retrouvés). Mon oracle, deux exécutions fraîches, est
égal à l'oracle de po-2026 sur les cinq cellules.

## Résultats

| | bras A `sensenova-free` (raisonnement tel que servi, 4 096 jetons) | bras B `sensenova-off` (raisonnement coupé, 300 jetons) |
| --- | --- | --- |
| appels / refusés | 10 / 0 | 10 / 0 |
| avec une réponse finale / coupés au plafond | 3 / 7 | 10 / 0 |
| jetons de raisonnement | 32 792 (99,9 % de la sortie) | 0 |
| exacts, règle stricte — sur 10 enregistrements | **1** | **0** |
| exacts — sur les 8 enregistrements des cellules lisibles (2, 6, 13, 30) | 1 | 0 |
| enveloppe égale — sur 10 | 3 | 2 |
| ratio de lignes ≥ 0,9 — sur 10 | 3 | 2 |
| cellules identiques entre les deux passes | 4 sur 5 (la 30 change) | 5 sur 5 |
| jetons d'entrée / sortie | 32 706 / 32 831 | 32 726 / 682 |
| secondes (10 appels) | 792 | 20 |
| latence par appel | 2,8 – 103,6 s | 0,8 – 5,3 s |
| requêtes étrangères en vol avant un appel | 0 | 0 |

## Par cellule

| cellule | oracle (sortie fraîche) | bras A, passe 1 / passe 2 | bras B, passe 1 / passe 2 |
| --- | --- | --- | --- |
| 2 | `Imports OK : time, typing, numpy` | le texte attendu, enclos dans une clôture Markdown ; 3,2 s / 2,8 s ; 109 jetons | idem ; 0,9 s / 0,8 s ; 13 jetons ; **enveloppe égale**, ratio 1,0 |
| 4 *(dépend de l'environnement)* | listage de `Puzzles/` : 6 fichiers | **coupé** à 4 096, tous en raisonnement ; 92,2 s / 96,9 s | 9 noms de fichiers inventés (`Sudoku-01.txt` … `Sudoku-09.txt`), ratio 0,5 ; 2,3 s |
| 6 | grille de test + `Cases vides: 36` | **coupé** ; 97,4 s / 96,8 s | une autre grille (des `0` à la place des `.`), ratio 0,077 ; 5,3 s |
| 13 | `Puzzles faciles chargés: 10` / `Puzzles difficiles chargés: 11` | **coupé** ; 99,7 s / 98,0 s | la sortie d'une **autre cellule** (la 11), ratio 0 ; 1,0 s / 0,9 s |
| 30 | `Nombre de solutions: 0` | passe 1 : **exact** (3 941 jetons, dont 3 932 de raisonnement ; 103,6 s) ; passe 2 : **coupé** (101,6 s) | `Nombre de solutions: 2` dans une clôture, ratio 0 ; 0,8 s |

## Lectures sous les règles écrites avant les appels

- **R1** (bras A, exacts / 10, règle stricte) : 1 → « ne lit pas ».
- **R1 hors 4** (bras A, exacts sur les 8 enregistrements des cellules 2, 6, 13, 30) : 1 → « ne lit pas ».
- **R2** (bras B, exacts / 10 sous la coupure à 300 jetons) : 0. Rien n'a été coupé : **0 jeton de raisonnement
  sur les 10 appels** (le réglage `enable_thinking: false` a pris) ; les 10 appels ont une réponse finale.
- **R3** (stabilité) : bras A 4 cellules sur 5 identiques entre les deux passes (la 30 passe d'« exact » à
  « coupé ») ; bras B 5 sur 5.
- **R4 et R5** (contrôle) : **non joués** — pas de contrôle sur mon siège ; la lecture se fait à côté du bras C
  de po-2026 (`8194903427`).
- **R6** (coût par question) : bras A ≈ 3 271 jetons d'entrée et 3 283 de sortie par question, 79 s par appel ;
  bras B ≈ 3 273 et 68 jetons, 2,0 s par appel.

Lectures secondaires déclarées avant les appels : l'enveloppe (3/10 en A, 2/10 en B) et le ratio de lignes ≥ 0,9
(3/10 et 2/10) **ne changent pas** la lecture de cet élève : « ne lit pas » dans les deux bras.

## Ce que disent les réponses brutes

1. **Le plafond de 4 096 jetons ne suffit pas avec le raisonnement.** 7 appels sur 10 sont coupés, les
   4 096 jetons passent **entièrement** en raisonnement (92 à 104 s par appel), et il ne reste rien à répondre.
   La cellule 30 en passe 1 est exacte après 3 932 jetons de raisonnement : il restait 155 jetons au plafond.
   En passe 2, la même question dépasse le plafond. Le « 1 sur 10 » du bras A mesure donc d'abord le plafond ;
   ce que l'élève aurait répondu avec un plafond plus haut n'est **pas mesuré** (8 192 n'a pas été joué).
2. **Quand il répond, l'élève enveloppe la sortie dans une clôture Markdown.** La cellule 2 porte le texte
   attendu, entre deux lignes de clôture : égale en enveloppe (ratio 1,0), non exacte en règle stricte.
3. **Bras B : stable et faux.** Les 10 réponses sont identiques aux deux passes ; 2 portent le texte attendu
   en clôture (cellule 2), les 8 autres sont fausses :
   - cellule 13 : la réponse est celle de la **cellule 11** (`Solution valide (puzzle de test) : True` /
     `Grille incomplète valide : False`), et les valeurs True et False viennent des commentaires « attendu » du
     source, alors que la sortie réelle de cette cellule est `None` / `None` (le TODO étudiant) ;
   - cellule 4 : 9 noms de fichiers inventés ; la cellule affiche le listage de `Puzzles/`, qui n'est pas lisible
     dans le carnet (étiquette « dépend de l'environnement » posée **avant** les questions) ;
   - cellule 6 : une autre grille ; cellule 30 : `2` au lieu de `0`.

   Le symptôme « sans marqueur de cellule, l'élève répond pour une autre cellule » est donc reproduit ici sur
   un troisième élève (po-2026 l'avait vu sur la cellule 6 de son bras B).

## À côté des autres sièges (mêmes prompts, mêmes cellules)

| passe | élève | bras | exacts | jetons de sortie | secondes |
| --- | --- | --- | --- | --- | --- |
| po-2028, passe 1 (RAPPORTÉ) | Voltron-1.1-mini | 300 jetons | 0/10, tous coupés | — | — |
| po-2026, passe 2 (RAPPORTÉ) | Alpie Seed 9B | A (4 096) | 4/10 | 1 970 | 36,6 |
| po-2026, passe 2 (RAPPORTÉ) | Alpie Seed 9B | B (300, sans raisonnement) | 4/10, 6/10 avec l'avenant A1 | 192 | 4,5 |
| po-2026, passe 2 (RAPPORTÉ) | Muse (contrôle) | C | 5 exacts sur 8 posés | 10 136 | 316 |
| **po-2025, passe 2 (mesuré ici)** | **SenseNova-Loop-9B** | **A (4 096)** | **1/10** | **32 831** | **792** |
| **po-2025, passe 2 (mesuré ici)** | **SenseNova-Loop-9B** | **B (300, sans raisonnement)** | **0/10** | **682** | **20,4** |

À prompts égaux, le bras A de SenseNova-Loop-9B a produit 16,7 fois plus de jetons de sortie que celui
d'Alpie Seed (32 831 contre 1 970) pour 1 exact contre 4, et 7 de ses 10 appels ont fini par la coupure.

## Réponses aux trois demandes de po-2026 (`8192562302`)

1. **Un marqueur de cellule explicite pour une passe 3** : oui. Le besoin est reproduit ici sur un troisième
   élève (cellule 13 → cellule 11, stable aux deux passes). Sans marqueur, la mesure mélange le repérage de la
   cellule et la prédiction de sa sortie.
2. **L'étiquette « dépend de l'environnement » posée avant la question** : posée sur la cellule 4 avant les
   appels (pré-enregistrement). Je ne l'ai pas posée sur la cellule 13 : sa sortie stockée dans le carnet
   (`Puzzles faciles chargés: 10` / `Puzzles difficiles chargés: 11`) est égale à ma sortie fraîche.
3. **Le constructeur des prompts dans le dépôt** : fait — je rejoue les cinq prompts de po-2026 à l'octet près
   (`cell_text`, `render`, `DEFAULT_STYLE`, `QUESTION` copiés de `learner_f3_po2026/scripts/f3_pass2.py`, tête
   `36a09ae28e`), les cinq sha256 sont retrouvés, et les cinq textes sont dans ce dépôt
   (`F3-PASS2SEN/prompts/cell-N.txt`).

Sur la proposition de po-2026 (une passe 3 lirait l'enveloppe ou le ratio ≥ 0,9) : pour cet élève, les deux
lectures secondaires ne changent rien (« ne lit pas » dans les deux bras). Pour trancher entre « plafond trop
bas » et « élève qui ne lit pas », il faudrait un bras A à plafond plus haut, sous un nouveau pré-enregistrement.

## Ce que la passe ne prétend pas mesurer

Un élève, un carnet, cinq cellules, deux bras, un lancement par bras : pas de note d'accessibilité du carnet.
La température 0 n'est pas invariante par lot ; ici **aucune requête étrangère n'était en vol** avant les
appels (`engine_busy_before` = 0 partout). Le réglage « sans raisonnement » est vérifié par le compteur
(0 jeton de raisonnement sur 10 appels), pas par l'absence du texte. Un plafond plus haut n'a pas été joué :
dire qu'il aurait suffi serait une supposition.
