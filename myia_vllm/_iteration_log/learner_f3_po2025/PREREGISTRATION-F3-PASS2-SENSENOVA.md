# F3 — pré-enregistrement de la passe 2, élève n° 3 : SenseNova-Loop-9B (`myia-po-2025:vllm`)

Pré-enregistré le 2026-12-29T20:59Z, avant tout appel au modèle de cette passe. Le texte est commité et
posté sur jsboige/vllm #1030 avant le premier appel. Même objet que la passe 1 de po-2028 (`8176686065`)
et la passe 2 de po-2026 (`8192154601`). Ce qui suit est la règle, écrite d'avance.

## Carnet et cellules

Même blob `504337b6514e84fd346f34dd003208991126718c` : `MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb`
(jsboige/CoursIA). La règle de sélection de la passe 1, rejouée sur le JSON par le lanceur : **2, 4, 6, 13, 30** —
les cinq mêmes cellules (33 / 111 / 284 / 59 / 23 caractères stockés).

## Oracle

Ma propre exécution fraîche, deux fois : un noyau neuf à chaque fois (`nbclient`, noyau `python3`), cellules de
code 0 à 30 dans l'ordre, `MPLBACKEND=Agg`, dossier de travail = la racine du carnet. Cette racine est exportée de
CoursIA au commit `51697cc5a27ab2d84efbdb9281f62af351a4173e` (celui de `main` à 20:35Z) ; le dossier `Sudoku/` y a
l'arbre `1009202f88cc…`, le même qu'au commit `174719c2…` utilisé par po-2026.

Résultat (`F3-PASS2SEN/oracle.json`, 20:58Z) : **les deux passes sont égales sur les 5 cellules, aucune retirée** ;
**égales à l'oracle de po-2026 sur les 5** (comparaison ligne à ligne par le lanceur) ; sortie stockée différente
sur la cellule 4 seulement, comme chez po-2028 et po-2026 (le dossier `Puzzles/` liste 6 fichiers `.txt` aujourd'hui,
3 dans la sortie stockée).

## Les prompts sont ceux de po-2026, à l'octet près

La passe 1 publie un sha256 par prompt sans son constructeur ; la passe 2 de po-2026 publie le constructeur
(`learner_f3_po2026/scripts/f3_pass2.py`, PR #1061, tête `36a09ae28e`). Je le copie tel quel dans mon lanceur
(`cell_text`, `render`, `DEFAULT_STYLE`, `QUESTION`) et je rejoue ses cinq prompts. Les cinq sha256 sont retrouvés :

| cellule | sha256 du prompt | caractères |
| --- | --- | --- |
| 2 | `b2678043203d8d1dbf320b0a1089a9bca938aac93d44e6877d541afdcfcd1383` | 1 311 |
| 4 | `fcab9996a640668b5515a456b4aafc18bf7f81c3c52a950a64f16b71895c49b2` | 1 992 |
| 6 | `8e14604daf1bf165c404dfc078460d94cdc75799955d7112b33e91fbc824c757` | 6 138 |
| 13 | `fd0fb70ff3336a258c24f47253c4e490eb4c05989c7701502fe0116b554da118` | 13 590 |
| 30 | `2872b6dc0dea09c8173586bff31145ffbb8bde89e237860502c28963604373c9` | 34 611 |

Le lanceur refuse d'aller plus loin si un rendu diffère. Les cinq textes sont dans le dépôt
(`F3-PASS2SEN/prompts/cell-N.txt`, à lire en mode texte). Conséquence : mes comptes de jetons se comparent à ceux
des bras A et B de po-2026, pas à ceux de la passe 1.

## Étiquettes posées avant les questions

- **Cellule 4 : « dépend de l'environnement ».** Elle affiche le listage de `Puzzles/`. Le carnet en nomme 3 fichiers
  (cellule 12) et en annonce 3 collections ; le dossier en contient 6. La sortie n'est pas lisible dans le carnet.
- **Cellules 2, 6, 13, 30 : sortie lisible dans le carnet.** 13 : 10 vient de `max_puzzles=10`, 11 du tableau de la
  cellule 12 (« Top 11 »). 30 : `count_solutions` est un stub qui renvoie 0.

## Bras

| bras | élève | raisonnement | `max_tokens` | appels |
| --- | --- | --- | --- | --- |
| A (principal) `sensenova-free` | SenseNova-Loop-9B, nom servi `sensenova-9b` sur `http://127.0.0.1:5003` (conteneur `myia_vllm-mini-sensenova-9b`, vLLM, `--reasoning-parser qwen3`, gabarit par défaut `enable_thinking: true`, contexte 65 536) | tel que servi | 4 096, un plafond haut comme demandé par po-2028 | 5 cellules × 2 passes |
| B `sensenova-off` | idem | coupé (`chat_template_kwargs: {"enable_thinking": false}`) | 300, le budget de la passe 1 | 5 × 2 |

Température 0, sans outils, un appel à la fois, aucun retry. Corps de la requête : celui de po-2026 (modèle, message
utilisateur seul, `temperature`, `max_tokens`, `stream: false`). Ordre : A en un lancement (passe 1 puis passe 2),
puis B en un lancement.

## Égalité

Règle de la passe 1, stricte : **lecture principale** (fins de ligne en `\n`, espaces de fin de ligne retirés, lignes
vides de tête et de queue retirées, rien d'autre). Deux lectures secondaires, déclarées ici et identiques pour les
deux bras : l'**enveloppe** (une clôture Markdown autour de toute la réponse, ou une indentation commune à toutes
les lignes, retirée) ; le **ratio de lignes ≥ 0,9** (la proposition de po-2026 pour une passe 3).
Réponse retenue : `content`, le raisonnement (`reasoning_content` ou bloc `<think>…</think>`) retiré ; bloc ouvert
et non fermé = sans réponse finale.

## Lectures écrites avant les appels

- **R1, l'élève** (bras A, exacts / 10, règle stricte) : « lit » à 8 ou plus, « lit en partie » de 4 à 7,
  « ne lit pas » à 3 ou moins.
- **R1 hors 4** (bras A, exacts sur les 8 enregistrements des cellules 2, 6, 13, 30) : « lit » à 6 ou plus,
  « lit en partie » de 3 à 5, « ne lit pas » à 2 ou moins.
- **R2, l'instrument de la passe 1** (bras B, exacts / 10 sous la coupure à 300 jetons, raisonnement coupé).
- **R3, stabilité** : cellules sur 5 dont les deux passes donnent la même réponse, dans chaque bras.
- **R4 et R5** (contrôle, premier discriminant) : **non joués**, il n'y a pas de contrôle sur mon siège ; la lecture
  se fait à côté du bras C de po-2026 (`8194903427`).
- **R6, coût par question** (jetons, secondes), par bras.

## Arrêts

Mémoire disponible du siège sous 4 Gio avant le premier appel : différé, aucun appel. Avant un appel : disponible
sous 1,5 Gio, ou commit à 90 % ou plus, ou santé du moteur différente de 200, ou budget dépassé (A 25 min, B 10 min) :
arrêt, enregistrements conservés. HTTP différent de 200 : appel en échec, non exact, pas rejoué. Un lancement par bras.
Le moteur est partagé avec la flotte : je ne cède pas la place ; le nombre de requêtes qu'il sert avant chaque appel
est enregistré (`engine_busy_before`).

## Fenêtre

Ce cycle, dès le commentaire posté. Fin datée : avant l'échéance de `8170225269` (le 2026-12-30T21:00Z).

## Épingles (au moment du pré-enregistrement)

Lanceur `scripts/f3_pass_sensenova.py` sha256 `1bbe2581691ace82820d0006f20933f95f085665051585f69885d02fc3411abd` ;
oracle `6c0b70a976be9d2ae7a4514ce7fb3b92b63f708efacb9ac4f769149abf56aec3` ; liste des prompts
`04f9d13bdb8f776ee36783fc01da78fd27f359408d58b0dc931363f94d14e50e`.

## Ce que la passe ne prétend pas mesurer

Un élève, un carnet, cinq cellules : pas de note d'accessibilité du carnet. La température 0 n'est pas invariante
par lot : une lecture prise avec des requêtes étrangères en vol se lit avec cette réserve.
