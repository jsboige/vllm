# nb_coder — vague 12 « Rust std · Chaines » : réalimenter la file en continu (2026-12-14)

Mandat user (14/12, 12:23Z, verbatim) : « nb_coder : le moteur n'est pas le facteur limitant.
Feeder PENDING-EMPTY / Il faut alimenter une queue de portages Rust en continue ».

## Où vit le kit

Le kit de production de pages est **hors dépôt**, sans versionnement :
`D:/Production/nbcoder/rust_std_lot12/` (`BRIEF.md`, `check_<key>.py`, `fill12.py`,
`portable12.py`, `skelgen12.py`, `final_<key>.md`, `src_<key>.ipynb`, `pub/`). Cette note en est
le point d'entrée ; [kit_manifest.txt](kit_manifest.txt) porte ses empreintes (`sha256[:12]`) au
moment du cycle. Les noyaux de référence Rust sont recopiés dans les pages (bloc ` ```rust `),
donc conservés avec elles.

## La chaîne, vérifiée de bout en bout (14/12, 21:04Z)

page (`final_<key>.md`) → `pub/publish.py Chaines --only <key>` (issue de spec + commentaire
« attach » + liste du lot #27842) → `pub/feeder_lines.py Chaines` **redirigé à la main, pour la
seule clé nouvelle**, dans `D:/vllm/.tmp/nbcoder/feeder/pending.jsonl` → feeder (`fed <issue>`)
→ `conveyor-20261203-reprise/queue.jsonl` → scheduler (`queued`, puis `launched`) → PR.
Mesuré sur #32174 : page publiée 21:0xZ, `fed 32174` à 21:04:08Z, `queued` 21:04:29Z,
`launched` 21:05:00Z. `feeder_lines.py` imprime **toutes** les clés publiées : le feeder rejette
lui-même les doublons (`rejected <n> delivered`, `rejected <n> held-by-another-lane`), mais ne
compter que sur la ligne nouvelle évite le bruit. **Un `>>` de la sortie entière a rendu trois
lignes (#32174, plus les doublons #32102 et #32119) : filtrer sur `"issue": <n>`.**

Deuxième mesure, sans intervention (14/12) : page Chaines-03 publiée 22:21Z (issue #32187) →
`fed 32187` 22:34:19Z → `queued` 22:34:34Z → `launched` 22:35:05Z. Entre la livraison de
#32174 (PR à 22:12:40Z) et le lancement du grain suivant : **22 min 25 s**, dont 9 pour écrire
la page dans le lot.

## État des pages au 14/12, 22:45Z

| Carnet | Issue de spec | État |
|---|---|---|
| Chaines-15-Theoreme-D-Ordre | #32102 | livré par `myia-po-2028:CoursIA` (PR #32120) |
| Chaines-13-Spin-Helicite-Groupe-Spin-C | #32119 | livré (PR #32170) par un rejoué isolé d'étape 5 |
| Chaines-14-P-C-T-Et-CPT | #32174 | contenu approuvé du premier coup ; livré (PR #32186, 5 fichiers, +4 482/−2, 15/15 gardes) par un rejoué isolé d'étape 5 (421,5 s, dont 352,4 s d'étape 5) |
| Chaines-03-Mesure-Lavage-POVM | #32187 | grain lancé 22:35:05Z (`timeout` 2700), en cours |
| Chaines-04, 02, 16 | — | à mesurer, dans cet ordre (02 et 16 sans jumeau Rust sur `origin/main`) |

Le lot #27842 est plafonné à **2 feuilles ouvertes non livrées** (c0021) : une page ne se publie
que sur une place libre, lue par `live_reserve.py`, jamais d'après un compte noté. Mesuré
22:19Z : 11 livrées, 0 ouverte, 0 tenue par une autre lane.

**Décision du coordinateur CoursIA (c0351, DM du 14/12 21:56Z, en réponse à
`msg-20261214T183056-d3lyev`)** : ma lane **ouvre le lot de famille « Rust std · Echelles »**
pour `SciencesCalcul/Physique/Echelles/`, avec **Echelles-02, 03 et 04 std-only mesurés** ;
gabarit et règle des deux places = ceux de #27842 ; le lot s'ouvre sous `myia-ai-01:vllm` et cite
le parent Origami Rust. Si le tapis repasse en `PENDING-EMPTY` après l'ouverture d'Echelles,
relever #27842 à **3 places** et le dire sur le lot. ⇒ l'horizon ne dépend plus de la seule série
Chaines.

## Ce qui a été mesuré

- **Le budget d'un grain se consomme en génération mono-flux** (#32119 : 184 836 jetons de
  complément pour 18 cellules, 59,5 tok/s de moyenne). Un **noyau de référence vérifié** dans la
  page règle le problème : #32174 (17 cellules) a été approuvé sans tour de réparation.
  Réglage par grain : `"timeout"` sur la ligne de file, secondes ≈ jetons attendus / 59.
- **Numpy se réécrit en `std`** quand il s'agit d'algèbre complexe en petite dimension : un
  complexe maison, une matrice `Vec<Vec<C>>`, une fonction par appel `np.` (`kron`, `vdot`,
  `outer`, `allclose`, trace partielle par boucles bornées, `eigvalsh` 2 × 2 par forme fermée).
  Chaines-03 : 9 cellules sur 9 identiques octet pour octet sous les deux chaînes du siège
  (`rustc` 1.100.0). La ligne « non portable » du classement initial était une supposition.
- **La porte de conformité lit les sorties committées** des carnets (`notebook_outputs`), elle ne
  réexécute pas le Python : l'absence de numpy dans le venv du harnais est sans effet.
- **Ce que la porte compare**, par cellule : **stdout et stderr** du noyau, plus le `text/plain`
  des `execute_result` — un `()` parasite ou un avertissement de `rustc` est du texte comparé ;
  les cellules à sortie riche côté Python sont sautées ; la table `## Tolerances` s'indexe sur
  l'**indice de cellule du carnet**, markdown compris.
- **L'autonomie des cellules reste exigée par le vérificateur** (rejet du 21/11 sur #27748),
  bien qu'evcxr garde les définitions d'une cellule à l'autre.
- **Piège attrapé par la comparaison octet pour octet** sur le noyau de la lane (Chaines-03) :
  le projecteur `|+><+|` de la source divise le ket **et** le bra par √2 ; normaliser deux fois
  divise les probabilités par 2.

## Scheduler de production : quatre morts sur la sonde de capacité (mesuré 14/12)

`conveyor-20261203-reprise/scheduler-sk-agent.out` porte **4 traces** `subprocess.TimeoutExpired`
— la sonde `swift_capacity_gate.py` lancée avec `timeout=30` et non rattrapée
(`nb_coder_scheduler.py:1405` de l'arbre épinglé `04778b19`). Chaque trace tue le scheduler avec
sa boucle ; les pilotes détachés continuent, et le gardien `vllm-nbcoder-keepalive` (10 min)
relance. Dernière occurrence : sortie du scheduler ≈ 21:47Z (mtime du fichier), gardien
« scheduler absent » à 21:51:47Z, noyau Rust prêt en 23,9 s, scheduler reparti 21:52:14Z, pilote
#32174 **adopté** à 21:52:15Z — **aucun grain perdu**, ≈ 5 min sans boucle. La même journée,
avant 08:01:45Z.

Le correctif est fusionné sur `main` du harnais (`4a4150e`, PR #2143, 11/12 : une sonde qui
pend se lit `unknown`, le grain est retenu) ; l'arbre de production a **125 commits de retard**
sur `main` `2b278448` (57 sous `servers/sk-agent/`, dont #2169 : porte de capacité et conventions
de livraison embarquées dans le harnais). Mesures du changement d'arbre, 14/12 22:3xZ :

- nouvel arbre `D:/Production/nbcoder/harness-2b278448` : clone indépendant (`.git` dossier,
  `rev-parse HEAD` = `2b278448ee…`, aucune worktree ajoutée au checkout interne) ;
- suite complète `nb_coder` avec l'interpréteur de production : **2 279 réussis, 2 échecs,
  3 erreurs, 4 sautés** (258 s) — les cinq non-réussites sont celles de la ligne de base de
  `main` (`test_belt_against_the_real_guard_reader`, `test_deep_entry_is_a_named_refusal`, et
  trois `test_nb_coder_window_replay.py` sur `ModuleNotFoundError`) : **aucun échec nouveau** ;
- porte et conventions embarquées : **identiques** aux copies de `jsboige/vllm` utilisées en
  production, hormis un en-tête de provenance (7 et 8 lignes de commentaire).

Le geste (à froid, aucun pilote en vol) et sa date sont consignés dans `BRIEF.md` du kit.

## Pont d'étape 5 (harnais)

Appliqué deux fois le 14/12, même résultat : #32119 → PR #32170 ; #32174 → PR #32186.

L'arbre de production épinglé ne porte pas le correctif `jsboige/jsboige-mcp-servers#2192` :
chaque grain Rust dont le portage édite la ligne de navigation du jumeau Python finit l'étape 5 en
`pr-integration-red:twin-parity-changed` avec un contenu `verify-approved`. Sans toucher au
scheduler de production, l'étape 5 se rejoue **seule** depuis le clone de la PR (files et état
isolés, `--verify-from` la trace de production, `--max-active 8`). Recette et env dans
`BRIEF.md` § « Pont d'étape 5 ». Le correctif durable est la fusion de la PR harnais, puis le
changement de l'arbre épinglé (geste à froid).

## Reprise

1. `python -I D:/vllm/.tmp/nbcoder/feeder/live_reserve.py --json <fichier>` (≈ 3 min, en tâche de
   fond) — lire le compte de places du lot #27842 (`open_undelivered`, `held_by`).
2. Sur place libre : `pub/publish.py Chaines --only <key>`, puis la ligne de la seule clé nouvelle
   dans `pending.jsonl` ; vérifier `fed` / `queued` / `launched`.
3. Au verdict `pr-integration-red:twin-parity-changed` + `verify-approved` : rejoué isolé d'étape 5.
4. Page suivante : `skelgen12.py` → noyau de référence vérifié cellule par cellule →
   `check_<key>.py` → `fill12.py` → 4 rejeus `replay.py` → `portable12.py stage`/`run` →
   `tablecheck.py` → clés dans `pub/build.py` et `pub/feeder_lines.py`.
