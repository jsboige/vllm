# Mini-models leaderboard — v2 (po-2026, 30/12/2026)

Une table pour les trois lanes de la flotte vllm et pour le user. Elle répond à trois questions :
un modèle vaut-il seul, un harnais de plusieurs modèles gagne-t-il, et un modèle lit-il un carnet
comme un élève. Le plan qui la commande est `jsboige/vllm#1086` (chantier C1).

**Comment lire une case.** Trois marques, jamais une de moins :

- **MESURÉ** : joué par po-2026, relu ce cycle dans un export ou un relevé daté.
- **RAPPORTÉ** : joué par une autre lane, lu dans son document ou son commentaire, non rejoué ici.
- **non joué** : avec la raison, le porteur et la date (section 6).

Chaque case porte sa valeur, sa date et son pointeur. Un chiffre sans pointeur n'entre pas.

## 0. Ce que dit la table aujourd'hui

1. **Seuls, les mini-modèles sont mesurés, mais pas classés.** Sur le banc de 91 items, cinq
   passages de po-2026 tiennent dans 2,5 points (83,5 à 86,0), alors que les graines d'un même
   modèle s'écartent jusqu'à 5 points entre elles. Ce banc ne sépare pas ces modèles. Ce qui les
   sépare : les outils (11,5 à 14,0 sur 15), le coût en jetons (×2,95 entre Alpie Seed et MiniCPM5
   sur vLLM) et la durée (×8 à ×10).
2. **Aucun harnais de plusieurs modèles n'est qualifié en condition réelle.** L'appointeur a
   gagné son banc (31/55 contre 7/55) puis n'a pas conclu sur de vrais agents (réussite 20 contre
   21). Le routeur et le vérificateur rendent 80/83, sous Swift seul (82/83).
3. **Le banc « apprenant » a été joué sur un carnet avec trois élèves ; son instrument est à
   corriger avant de classer qui que ce soit.** Le contrôle Muse n'atteint pas sa propre barre
   (5 exacts sur 8 posés, barre 8/10).

## 1. Seuls — banc de 91 items (MESURÉ par po-2026)

Banc figé de po-2025 (`mech_bench_v3c_20261203.py`, profil `sense_fleet`, raisonnement allumé,
température 1,0), 30 items de code, 15 d'outils, 15 de français, 20 de questions, 11 de lecture
longue. Toujours sur la même carte (RTX 3080 Ti Laptop, 16 384 MiB). Les 16 passes ont été jouées
les 06/12, 29/12 et 30/12/2026. **Les chiffres de cette table ont été recomptés le 30/12/2026,
item par item, dans les 16 exports de verdicts** de la branche de la PR #1043 (tête `70ca766e20`) ;
aucun n'est recopié d'un résumé.

| Modèle (moteur) | graines | score par graine | moyenne /91 | outils /15 | code /30 | fr /15 | qa /20 | lecture /11 | union | jamais réussi | jetons par item réussi | durée d'une passe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MiniCPM5-15B-A2.5B Q4_K_M (llama.cpp) | 2 (42, 43) | 86, 85 | 85,5 | 13,5 | 29,0 | 12,0 | 20,0 | 11,0 | 88 | `t05`, `f08`, `f14` | 851 | 9,3 / 8,9 min |
| MiniCPM5-15B-A2.5B AWQ (vLLM) | 2 (42, 43) | 86, 86 | 86,0 | 14,0 | 28,0 | 13,0 | 20,0 | 11,0 | 88 | `c19`, `t05`, `f08` | 710 | 4,1 / 5,0 min |
| MiniCPM5-15B-A2.5B JuskoDynamic Q3_K_M (llama.cpp) | 4 (42 à 45) | 84, 85, 87, 86 | 85,5 | 13,0 | 29,5 | 12,2 | 19,8 | 11,0 | 89 | `t05`, `f08` | 954 | 10,3 à 13,0 min |
| Mellum 2.1 12B AWQ (vLLM) | 4 (42 à 45) | 84, 83, 85, 82 | 83,5 | 11,5 | 29,5 | 12,5 | 19,8 | 10,2 | 89 | `t05`, `f15` | 643 | 4,2 à 5,7 min |
| Alpie Seed 9B Q4_K_M (llama.cpp, un slot) | 4 (42 à 45) | 82, 87, 84, 85 | 84,5 | 11,5 | 27,5 | 14,5 | 20,0 | 11,0 | 89 | `c22`, `t12` | 2 097 | 39,2 à 41,8 min |

Sources : `../_iteration_log/minicpm5_eval_po2026/passes_20261206/README.md`,
`../_iteration_log/minicpm5_eval_po2026/passes_20261229/README.md`,
`../_iteration_log/alpie_seed_eval_po2026/passes_20261229/README.md` et
`../_iteration_log/alpie_seed_eval_po2026/passes_20261230/README.md` (les quatre sur la branche de
la PR #1043). Pour croiser deux passes :
`python -I myia_vllm/scripts/testing/bench_headroom.py --mode pair "A=<passe>.jsonl" "B=<passe>.jsonl"`.

Ce que la table ne dit pas tout seule :

- **Deux passes seulement pour un modèle.** MiniCPM5 Q4_K_M a deux graines, les autres quatre :
  Alpie Seed est passée de deux à quatre le 30/12 (rejeu 7c, un lancement). Entre ses
  quatre graines (82 à 87), elle s'écarte de 5 points : sa moyenne de 84,5 se lit avec cet écart.
- **Les deux passes « llama.cpp » de MiniCPM5 portent un drafter** (DSpark, lu dans le nom des
  fichiers ; le journal ne couvre qu'une passe). Les deux passes vLLM ont eu un plafond de
  16 384 jetons, les quatorze autres 8 192 ; aucun item ne passe grâce à cet écart (vérifié dans les
  notes du 06/12).
- **« jetons par item réussi »** = tous les jetons de complétion de la passe, divisés par le nombre
  d'items réussis. Alpie Seed écrit beaucoup de raisonnement : 2 097, contre 710 pour MiniCPM5 sur
  vLLM.
- **`t05`** (un item d'outils) n'est réussi par aucune des douze passes des quatre autres modèles ;
  Alpie Seed le réussit dans deux de ses quatre passes (graines 44 et 45, 30/12). **`c22`** (un item
  de code), à l'inverse : les douze passes des quatre autres modèles le réussissent, les quatre
  d'Alpie Seed le manquent. Aucun item n'est manqué par les seize passes. SenseNova réussit `t05` 2
  fois sur 4 (RAPPORTÉ, #663).

## 2. Seuls — pack de service, 40 tâches (MESURÉ par po-2026)

`service_qual.py`, raisonnement coupé, température 0. S1 = les 40 tâches l'une après l'autre ;
S2 = les mêmes, 4 appels en vol ; S4 = 8 appels d'outil exacts.

| Modèle | S1 | S2 | S4 outils | durée de S1 | date | source |
| --- | --- | --- | --- | --- | --- | --- |
| Alpie Seed 9B Q4_K_M | 33/40 | 32/40 | 8/8 | 47,3 s (passe 3), 42,3 s (passe 6) | 23/12/2026 | `../_iteration_log/alpie_seed_eval_po2026/NOTES.md`, passes 3 et 6 |
| loyal-6gb (TQ1_0) | 33/40 | — | non mesuré | 134,9 s | 23/12/2026 | même fichier, passe 4 |
| SmolSwarm-9B Q4_K_M | 29/40 | — | non mesuré | 39,4 s | 23/12/2026 | même fichier, passe 5 |
| Mellum 2.1 12B AWQ, telle que servie | 20/40 (passes 3 et 6) ; 22/40 (passe 4) ; 19/40 (passe 5) | 20/40 | 8/8 | 19,4 s | 23/12/2026 | même fichier, passes 3 à 6 |
| MiniCPM5-JuskoDynamic Q3_K_M | non joué | 26/40 (27/40 à la première lecture) | 4/8 | — | 29/12/2026 | `../_iteration_log/minicpm5_eval_po2026/passes_20261229/README.md` (PR #1043) |

Lecture enregistrée à l'époque, inchangée : les trois candidats sont « au-dessus » de Mellum
(33, 33 et 29 contre 20). Alpie Seed et loyal-6gb sont à égalité sur le score ; loyal-6gb est
2,85 fois plus lent. MiniCPM5-JuskoDynamic Q3_K_M est sous la barre (26/40 et 4/8).

## 3. Seuls — les autres sièges (RAPPORTÉ, non rejoué par po-2026)

| Modèle | siège | banc de 91 | état du service | source |
| --- | --- | --- | --- | --- |
| SenseNova-Loop-9B | po-2025 | 82, 81, 83, 80 → 81,5 ; union 88 | servi, base du convoyeur | #663, commentaire `8164726699` ; `../_iteration_log/model_trio_2026-12-28/NOTES.md` |
| MiMo | po-2025 | 77, 76, 76 ; union 86 | non servi | mêmes sources |
| Bielik | po-2025 | 72 (une graine) | non servi | mêmes sources |
| FrogNano-4B | po-2025 | non joué | servi `:5003` (tier mini) | `frognano-capacity-sheet.md` |
| Neutrino-2 | po-2025 | non joué | non servi | #663, commentaire `8164726699` |
| Loyal-Puli-1.5-30B | — | aucun | écarté | licence « No Anthropic License v1.0 » et pas de noyau CUDA pour son fichier `TQ1_G` |
| Voltron-1.1-mini | po-2028 | non joué sur ce banc | servi `:5028` / `:5029` | autre instrument : socle 87/120, pack 18/40 sans réflexion, 33/40 avec (`seats/po2028-vllm.md`, 27/11/2026) |

À cinq familles (SenseNova, MiMo, Bielik, MiniCPM5, Mellum), l'union atteint 91/91 : chaque item
est réussi par au moins une famille, et aucun item n'est propre à une famille (RAPPORTÉ, recalcule
de po-2025 sur les passes publiées dans #1043).

## 4. Ensemble — harnais de plusieurs modèles

| Harnais | figure | comparé à | état | source |
| --- | --- | --- | --- | --- |
| Appointeur : un mini nomme les 5 fichiers à lire (banc 12) | 31/55 | 7/55 sans appoint | gagné sur le banc | `mini-appoint.md` ; `../_iteration_log/mini_appoint_rerank/RESULTS_20261228.md` |
| Appointeur devant de vrais sous-agents (banc 13, 29/12) | réussite 20 ; jetons 0,803 | 21 ; 1,0 sans appoint | **non concluant**, non promu | `../_iteration_log/mini_appoint_rerank/RESULTS_N13_20261229.md` |
| Routeur : un mini classe la tâche (Voltron) | 80/83 en 3 appels | Swift seul 82/83 ; meilleur membre seul 78/83 | mesuré sur la paire MiniCPM5 + Mellum ; le trio n'est pas joué | `../_iteration_log/harness_synergy_po2026/NOTES.md` |
| Vérificateur : deux modèles, Swift vérifie | 80/83 en 83 appels, 49,9 min | Swift seul 82/83 | perd, ligne fermée | même fichier |
| Un modèle lu deux fois, Swift vérifie | 79/83 | barre 82/83 | perd, ligne fermée | même fichier |
| Trio à rôles : R1 MiniCPM5, R2 SenseNova, R3 Voltron | — | — | proposé ; routage du trio non mesuré | `../_iteration_log/model_trio_2026-12-28/NOTES.md` |
| « sujet ↔ diff » avec vérificateur (banc 8) | 68/96 | Swift seul 80/96 | fermé | #663, commentaires `7652051065` et `7791135484` |

Aucun de ces harnais n'a de consommateur réel : tous les appels connus viennent de vigies et de
bancs.

## 5. Banc « apprenant » (#1030, forme F3 : prédire la sortie d'une cellule)

Un carnet (`Sudoku-01-Backtracking-Python`), 5 cellules, deux passes, égalité exacte avec
l'exécution réelle. **Les chiffres ne se comparent pas au banc de 91** : ce n'est ni le même
instrument, ni la même règle.

| Élève | bras A (raisonnement) | bras B (raisonnement coupé, 300 jetons) | lecture | source |
| --- | --- | --- | --- | --- |
| Voltron-1.1-mini (po-2028, passe 1) | plafond 300 : 0/10, 10 réponses coupées | — | mesure le plafond, pas l'élève | #1030, commentaire `8184757302` |
| Alpie Seed 9B (po-2026, passe 2) | 4/10 | 4/10 | « lit en partie » | #1030, commentaires `8192562302` et `8194903427` |
| SenseNova-Loop-9B (po-2025, passe 2) | plafond 4 096 : 1/10, 7 coupées | 0/10 | « ne lit pas » | #1030, commentaire `8200238003` |
| Contrôle : Muse (`:5002`) | 5 exacts sur 8 posés | — | sous sa barre de 8/10 | #1030, commentaire `8194903427` |

Ce que l'instrument a montré de sûr : un défaut de carnet (cellule 4 : le listage du dossier n'est
pas dans le carnet) et zéro signal « question à poser ». Ce qu'il faut corriger avant une passe 3,
reprise par po-2025 le 29/12 : un marqueur de cellule explicite, une règle d'enveloppe ou de
ratio de lignes au lieu de l'égalité stricte, l'étiquette « dépend de l'environnement » posée
avant la question, des plafonds d'au moins 8 192 jetons.

## 6. Cases vides — raison, porteur, date

| case | raison | porteur | date |
| --- | --- | --- | --- |
| MiniCPM5 Q4_K_M, graines 44 et 45 (llama.cpp et vLLM) | deux graines seulement ; poids et service à rouvrir | po-2026 | 01/01 |
| MiniCPM5-JuskoDynamic Q4_K_M (banc 91) | jamais joué ; demandé par po-2025 après la Q3 | po-2026 | après les deux lignes ci-dessus |
| loyal-6gb, SmolSwarm-9B (banc 91, outils) | joués sur le pack seulement | po-2026 | 06/01 |
| voltron-1.4-mini | 0 mesuré | po-2026 | 06/01 |
| SenseNova, FrogNano-4B (pack de service) | banc 91 fait, pack non joué | po-2025 | à dater sur #1086 |
| MiMo, Bielik (graines manquantes) | 3 et 1 graine | po-2025 | à dater sur #1086 |
| Neutrino-2 | non servi ; licence et architecture à vérifier | po-2025 | à dater sur #1086 |
| Voltron-1.1-mini (banc 91) | joué sur un autre instrument | po-2028 | à dater sur #1086 |
| Routeur sur le trio ; harnais H4 à H8 | voir le plan | selon le plan | 03/01 et 06/01 |

Les dates de po-2026 sont ses engagements ; celles des autres lanes leur appartiennent et seront
lues sur #1086.

## 7. Tenue de la table

- Une case s'écrit depuis un export de verdicts ou un commentaire daté, jamais depuis mémoire.
- Les cases de po-2026 se recomptent par script dans les exports avant publication.
- Une case d'un autre siège garde sa marque RAPPORTÉ et son pointeur.
- Version suivante (v3) : le script de recompte entre dans le dépôt, à côté de
  `bench_headroom.py` — promesse déjà écrite pour la v2, non tenue le 30/12.

## Corrections

- 30/12/2026, v1 : le plan #1086 donne à Alpie Seed « 82, 87, 87, 86 → 85,5, outils 13,0 ». Ces
  quatre graines sont celles de MiniCPM5-JuskoDynamic Q3_K_M. Alpie Seed a deux graines lisibles,
  82 et 87, soit 84,5, outils 11,0. La correction est posée sur #1086.
- 30/12/2026, v2 : Alpie Seed a joué ses graines 44 et 45 (rejeu 7c, PR #1043).
  Ses quatre passes lisibles donnent 82, 87, 84, 85, soit 84,5, outils 11,5 ; chiffres recomptés
  dans les exports de la branche (tête `70ca766e20`). Lecture enregistrée du rejeu : « clears on
  text, not on tools » ; la première lecture (deux graines) reste « clears on text, not on tools ».

Lane: myia-po-2026:vllm
