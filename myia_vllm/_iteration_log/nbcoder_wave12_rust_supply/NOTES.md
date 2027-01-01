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

## Nuit 15/12 — file réalimentée, défaut harnais en traitement à la main, station 3d amorcée

**File du scheduler** : une seule ligne par grain (`issue`+`notebook` unique). Ajouter une ligne de
reprise **en plus** de l'originale ⇒ `queue-reload-error: duplicate grain` (le scheduler garde
l'ancienne file). Remède : **remplacer** la ligne du grain par l'entrée de reprise
(`verify_from`, `claim:true`, `claim_late:true`, `max_stage:5`, `retry:2`), sauvegarde
`queue.jsonl.bak-20261215-reprise32229`, réécriture atomique ; puis `queue-reloaded`/`requeued`/
`launched`.

**Défaut harnais ms#2207 pas encore dans l'arbre `harness-2b278448`** : tout grain Rust dont le
portage ajoute le lien jumeau Rust dans la nav du carnet Python finit l'étape 5 en
`pr-integration-red:twin-parity-changed` avec un contenu `verify-approved` (même sur un grain
neuf, ex. #32252). Le driver **ne commite pas** l'attestation de parité (le yaml n'est écrit
qu'après, par l'opérateur). Recette opérateur rejouée trois fois le 15/12 (#32229, #32252) :
1. dans le worktree du grain (`wt-N-*`), `check_twin_parity.py --update --pair "<pair>" --by
   "myia-ai-01:vllm" --reason "<lien jumeau Rust dans la nav ; contenu Python inchangé>"` ;
2. commit du yaml (`chore(notebooks): attest twin parity for <key> after Rust twin nav link`,
   `Refs: #N`, `Lane:`, `Co-Authored-By:`), rejouer les 5 gardes (`twin-parity-changed`,
   `check_twin_parity --check --pair`, `nav-chain`, `readme-notebook-coverage`,
   `translation-drift`, `rust-conformance`) → toutes rc 0, `DRIFT_RESOLVED` ;
3. pousser la branche (auth `gh auth token` + `http.https://github.com/.extraheader`, hook LFS) ;
4. ouvrir la PR + poster `[DELIVERED]` + mettre la trace `pr-created` via un script opérateur
   qui importe le driver réel (`/d/vllm/.tmp/surv/pr32229_deliver.py`, `pr32252_deliver.py`) ;
   le `state.json` du scheduler n'est pas modifié (grain `failed`), le feeder ne relance pas.
- **#32229 → PR #32256** (Automata-04, attestation `0003-2026-12-15`), **#32252 → PR #32259**
  (Complexity-06c, attestation `0015-2026-12-15`), `[DELIVERED]` postés.
- **Ne jamais relancer la reprise `--verify-from`** d'un grain déjà `twin-parity-changed` : l'étape
  5 refait `checkout -B` sur `origin/main` et **efface** l'attestation committée.

**Publications lot 12 (15/12)** : Complexity-06c → **#32252** (PR #32259) ; ChoixSocial-12 →
**#32253** (running) ; GameTheory-13h → **#32258** (running). Feeder : `32252` puis `32253` puis
`32258` fed/queued/launched. Id stable #32238 (Compression-11) minté opérateur avant ms#2207 :
`nb-0b9e43fa63`, commit `0d5b7178a5` (`mint_pr.py`, GET/PUT contents + `insert_id_into_text`).

**GameTheory-13h — tolérance déclarée** : vérif `gnu` 7/9 vs `seat`/gnullvm 9/9 ; cause mesurée
= `pow` libm UCRT (CPython hôte et gnullvm) non correctement arrondi sur 4/8000 appels (1 ulp) vs
gnu exact. Le noyau `rust` du siège est **evcxr-gnullvm** ⇒ l'exécution du harnais matche CPython ;
tolérance de la page acceptée (stricte sous gnullvm, écart mesuré sous gnu).

**Correctifs kit** : `fill12.py` l.47 relâché (`t.endswith("\n")` — stdout légitime à `\n\n`) ;
`REASON` GameTheory-13h ajouté. Bug connu non corrigé : `live_reserve.py` `kit_index()` cherche
`D:/vllm/.tmp/rust_std_lot*` au lieu de `D:/Production/nbcoder/rust_std_lot*` → `kit=NONE`.

**Conflits CoursIA #32186 / #32207 (Chaines-14 / Chaines-04)** : `mergeable=False`, `update-branch`
422, conflit limité au README Chaines (main porte déjà les liens Rust de Chaines-03/13). Résolu
sans toucher `D:/CoursIA` par **Git Data API** (`/d/vllm/.tmp/surv/resolve_chaines.py` : blob README
fusionné = lignes main + ligne Rust de la PR, tree `base_tree=main`, commit merge parents
`[main, head]`, PATCH ref) → nouvelles têtes `10dcdf778181` (#32186) et `2528fe915572` (#32207),
`mergeable=True`, `compare main...tête` = 5 fichiers ; DM au coordinateur pour ré-approve.

**Chemin Rust du 15/12 (dispatches CoursIA `rustpath`) : la file change de nature** : le Rust suit
le chemin des jumeaux C# (tronc avant SciencesCalcul). En vol jusqu'au merge : #32207, #32208,
#32214, #32226, #32238, #32229, #32230. Gel : #32199, #32227, #32004, #27842. File : (a) #32237
(en vol) ; (b) **station 3d de #32246** — 10 pages std/numpy seul, **claim posé à notre nom** :
GameTheory-03c/04d/06l/11e/13b/14b/16k, Dynamics-04, Dynamics-10, Metajeux-01 ; (c) 7 pages std
d'Argumentation sous #27884 après (b). **Mesure `:dep` demandée et rendue** (commentaire #32246
7728847069) : le noyau `rust` du siège exécute `:dep ndarray` (16,1 s) et `:dep plotters` (35,0 s)
sous evcxr, `use` compilé derrière (sortie réelle). Une page à crate est portable dès que #32250
fixe la crate et que le spécifieur écrit l'amorce (version épinglée dans `:dep`).

**Station 3d amorcée (15/12 08:5xZ)** : census des 10 sources (numpy `random.default_rng` seedé,
`np.__version__` littéral, un carnet sans numpy : Dynamics-04). Producteurs lancés (Sonnet) sur
`GameTheory-03c` (1ʳᵉ du tableau) et `Dynamics-04` ; sources copiées dans le kit + `src_*.txt`.
Question au coordinateur : numéro du lot parent des specs 3d (non bloquant).

**Revue vllm#835** (po-2028, Voltron evidence #797 remarques 1-3) : lue (corps, 0 commentaire/revue,
diff), CI verte, approuvée en commentaire (APPROVE GitHub 422 = même compte auteur `jsboige`) et
**fusionnée** — commit `649efa94c8de421feaf10caaf7beaafbbd5d0cc0`. `main` local ff.

**Cycle 15/12 08:48Z — clôtures et réponses**
- **PR vllm #837** (docs cycle) : `mergeable: CLEAN`, aucune protection sur `vllm/main`, **fusionnée**
  (`cf1acd39fb91dab9fdc5d4ca59af7d2d95cd0f26`), `main` local ff.
- **ms#2205 / ms#2206** (po-2028:claudish, msg `msg-20261215T022337-ubrf46`) : diffs, tests et
  contexte lus ; **revue favorable postée en commentaire** (#2205 `7728984154`, #2206 `7728984598`),
  réponse message `msg-20261215T084531-efbt3z`. **Fusion bloquée** : `main` protégée exige 1 revue
  de code owner (CODEOWNERS `* @jsboige @myia-ai-01 @myia-po-2023 @MyIA-Web1`) et notre compte
  GitHub est `jsboige`, l'auteur — `405 Waiting on code owner review from MyIA-Web1, myia-ai-01,
  and/or myia-po-2023`. Un lane à compte distinct doit poser l'`APPROVE` formel.
- **ms#2192** (CHANGES_REQUESTED coord, msg `ai01-c0015-vllm-2192` + `hermes-reply-ms2192-...`) :
  réécrite dans le sens **(a)** — le rescellement automatique `--audit-kind manual` est **retiré**
  (le harnais n'écrit pas une lecture humaine ; #22267 garde son refus + routage lecture humaine) ;
  la PR ne porte plus que le correctif claim-late, **rebasée sur `main`** (`aa3aa82` → `dfca25f`,
  3 fichiers 43+/8−, `pytest test_nb_coder_claim_late.py test_nb_coder_revise.py` = **218 passed**),
  cause du claim perdu corrigée en « non établie », PR retitrée/corps réécrit, commentaire round 2
  `7729047420`, **issue #2213** ouverte pour le défaut 3 (`--verify-from` reset branche /
  rescellement manuel). Reste une revue de code owner (même blocage CODEOWNERS).
- **CoursIA #32197** : fusionnée (tête finale `af60a9db50d0…`), `metadata.coursia.id = nb-f15813007c`
  sur `main`, `PR gate` success — la plainte secrétaire (tête `4634ad374d`) était antérieure.
- **Parent des specs 3d confirmé par CoursIA (msg `msg-20261215T084440-6rhrar`)** : **#32246**,
  section 3d ; pas #32237. Chaque spec porte `Part of #32246` + gabarit avec « Amorce du
  spécifieur » (PR #32254 en relecture). À partir de maintenant nous sommes aussi le **codeur des
  pages amorcées par les lanes de station 3a-3c, crates comprises**, quand la cible est fixée en
  #32250 (additif #26510, commentaire 7728321253).
- **Dispatch c0353** : #32208 n'a **pas** de rouge de code — `PR gate` = **DWELL** (minuteur 120 min
  depuis la tête 07:48:38Z, échéance 10:07Z ; ne pas re-pusher). #32207 approuvée, en attente ;
  #32214 pas encore relue.
- **Prod 08:48Z** : health 200 (87 ms), `RC=0`, `StartedAt 2026-12-14T11:37:13Z` inchangé,
  GPU 0/1 à 23 276 / 22 424 MiB (marge GPU 0 ≈ 1,3 GiB), GPU 2 15 761 MiB (CoursIA), 3 conteneurs
  Up, eng 4000 lignes 0 OOM, watchdog 3912/3943 `OK health=200 decode=200`, aucun wedge depuis le
  boot. Cron `4ce49486` armé (next run 15/12 9:49 locale).
- **File** : `pending.jsonl` 0 ligne, queue 68 grains (21 done, 45 failed, 2 running : #32253
  ChoixSocial-12 lancé 08:23:13Z, #32258 GameTheory-13h lancé 08:32:24Z). Les 2 producteurs Sonnet
  (GameTheory-03c, Dynamics-04) tournent encore — la prochaine alimentation viendra de leurs pages
  publiées (kit lot 12 → `feeder_lines.py`).

**Cycle surveillance 15/12 08:50Z + Dynamics-04 publié**
- **Prod** : health 200 (14 ms), RC=0, `StartedAt 2026-12-14T11:37:13Z`, GPU 0/1 23 280 / 22 424 MiB
  (marge GPU 0 ≈ 1,28 GiB), GPU 2 15 761 MiB (CoursIA), 0 OOM, watchdog 3 914/3 945 OK, 3 Up,
  `/dev/shm` 224 Mo (1 %). Metrics : préfixe 823 074 800 / 864 249 421 = **95,24 %** (device seul),
  préemptions 0, `kv_cache_usage_perc` 87,2 %, en attente 0. Marge commit hôte 270,2 / 383,5 Gio
  = **70,5 %** (113,3 Gio libres). Disques C: 369 Go libres (9,9 %, cap fstier 0 = pression C:),
  D: 115 Go ; G: probe OK. fstier : âge 20 min, tier 0, guest 94,2 Go, 0 erreur. Watchdog hôte :
  UP (health 200/132 ms à 08:46:36Z), `LastTaskResult=0`, aucun bloc non livré.
- **Condensation** : vintage `build-59fd87b3d469ff25` sha `d6d8a036` ; aujourd'hui 10 déclencheurs
  / 8 troncatures / 47 succès cloud (défaut connu roo-extensions #4872). **nbaudit** : ok, 0 échec
  (08:13Z, subpath `19451:Texte/`). **Sécurité** : 200 externes = site <ip 7018c3484a5d> (18), web1
  <ip da2e3256f884> (2), 92.184.113.10 (1, famille Free mobile connue) ; aucun inconnu.
- **Veille amont** (`qwen4_upstream_watch.py`, exit 1) : 21 SAME, 15 WAKE, 0 ERR — WAKE sur
  `vllm-69141`/`69181`/`69444` (updated), `fork-open-prs` (827, 824 nouveaux), listes HF Qwen4
  (base/finetunes/swift/thinkingcap), révision ThinkingCap ; aucune réaction sans qualification.
- **Station 3d — Dynamics-04** : producteur Sonnet livré (cmp gnu + seat 11/11 identiques,
  `check` oracle 28 contrôles/graine 4/4 graines, RESULT OK, skel 33 684 car.). Pipeline :
  `final_Dynamics-04` (Parent #32246, fill12 `--rust` kernel `--result` log) ; `replay.py` 4 graines
  = **11/11** (cwd arborescence équivalente sous `.tmp/surv/d04root` pour la cellule 20 qui lit le
  dépôt) ; `portable12.py stage/run` = **OK 4/4** (30 contrôles/run) ; famille **Station3d** ajoutée
  au kit (build.py, lots.txt `Station3d 32246`, feeder_lines.py, timeout 2700) ; place mesurée :
  **1 feuille ouverte non livrée sur #32246** (#32255) → 2ᵉ place prise. **Spec #32262 publiée**
  (57 992 car., attach 26 470 car.) et **ligne feeder ajoutée** (`pending.jsonl` 1 ligne,
  grain #32262 Dynamics-04, timeout 2700).

**Station 3d — GameTheory-03c prête, publication retenue par c0021 (15/12 09:01Z)**
- **Producteur Sonnet** livré (agent `a21ed42b6d690326e`) : cmp gnu + seat **9/9 identiques**
  (cellule 14 : seule la ligne 8 d'horloge diffère), 0 avertissement aux deux chaînes, noyau
  **1 346 lignes** avant `fn main()`, oracle `check_GameTheory-03c-Capstone-Metajeux.log` **36
  contrôles/graine, 0 FAIL, 4/4 graines** (numpy shimé en Python pur dans l'oracle,
  `np.__version__ = "2.5.3"` ; horloge masquée), skel 14 388 car. (12 placeholders seulement).
- **Pipeline** : `final_GameTheory-03c-Capstone-Metajeux.md` (Parent #32246, fill12 `--rust`
  kernel `--result` log) = **59 346 car.** ; `replay.py` 4 graines = **7/9 × 4** (écarts
  déclarés : cellule 2 `import numpy` absent en `-s -P` ; cellule 14 ligne 8 d'horloge 3,7-4,3 s
  contre `4.5s` committée ; aucune dépendance de graine) ; `portable12.py stage`/`run
  GameTheory-03c-lane` = **OK 4/4, 36 contrôles/run** ; famille Station3d : build.py
  (`specs`/`cs`/`REASON`), feeder_lines.py (`REL` GameTheory, `FAMS`, `TIMEOUT` 2700).
- **Garde de taille** : payload bâti **62 520 car.** (62 828 o) — première page au-delà du plafond
  kit de 60 000 ; `MAX_BODY_CHARS = 64000` dans `pub/build.py` (limite dure GitHub 65 536 car.,
  marge 3 016), commentaire posé.
- **Publication RETENUE (c0021)** : #32246 porte **2 feuilles ouvertes non livrées** — #32255
  (po-2026, station 3c, 08:25:49Z, ouverte) et **#32262** (Dynamics-04, 08:52:53Z, `pending`
  dans la queue du tapis). `payload_spec_GameTheory-03c-Capstone-Metajeux.json` + `attach_...md`
  (20 894 car.) prêts dans `pub/`. **Reprise** : dès que #32255 ou #32262 est `[DELIVERED]`/fermée
  (slot libre mesuré), lancer `publish.py Station3d --only GameTheory-03c-Capstone-Metajeux
  --no-list` puis `feeder_lines.py Station3d` → ligne à ajouter à `pending.jsonl` (timeout 2700).
- **Tapis (08:55Z)** : queue 69 lignes ; running #32253 (ChoixSocial-12, 08:23:13Z) et #32258
  (GameTheory-13h, 08:32:24Z) ; `pending` #32262 ; `seat-full` cap 2 ; `pending.jsonl` 0 ligne
  (le feeder a vidé la ligne de #32262 à 08:53:44Z).
- **Correctif body PR (c0354, 09:04Z)** : les bodies de #32256 et #32259 étaient un chemin littéral
  (93 car.) — cause : mes scripts `pr32229_deliver.py` / `pr32252_deliver.py` passaient
  `-F body=<chemin>` **sans `@`**, pas le convoyeur (`nb_coder_driver.py:9489` passe bien
  `-F body=@{body_file}`, vérifié dans l'arbre de prod `harness-2b278448`). Bodies PATCHés par
  `-F body=@<fichier>` et relus (2 204 / 3 763 car., `Grain:` en tête) ; les deux scripts sont
  corrigés. Réponse `msg-20261215T090420-gu9a4g`.
- **Collision #30941 (po-2026:CoursIA-3)** : #32186/#32207 ne touchent pas ICT-38 ni DecPyMC-07c
  (blobs égaux à `main` : `26955e2c9348` / `f9b1b81ffec6`) ; leur liste de 536/509 fichiers est
  calculée contre une base périmée (`bf768f2e28` / `d827a7c6f0`) ; diff effectif vs `main` = 5
  fichiers (jumeaux Rust + nav + README). Réponse `msg-20261215T090420-ow32hj`, chemins libres.

## Cycle surveillance 15/12 09:35Z — prod, PR #32256/#32259 réparées, réponse capacité/AWQ

- **Prod (09:35-09:38Z)** : health 200 (4,5 ms), RC=0, StartedAt 14/12 11:37:13Z, 0 OOM (5 000 l.),
  3 conteneurs Up, GPU 0/1/2 23 365 / 22 424 / 15 756 MiB (marge GPU 0 ≈ 1,2 GiB), `/dev/shm`
  224 Mo (1 %), watchdog 3 971 `OK health=200 decode=200`, aucun WEDGE depuis le boot. Metrics :
  6 running / 32, 0 attente, KV 81,7 % (71,3 % à 09:35Z), préfixe 841 993 840 / 886 201 709 =
  **95,01 %**, 0 préemption, 9 210 requêtes.
- **Hôte/disques** : commit 276,6/383,5 GB = **72,1 %** (106,9 GB libres) ; C: 369 Go, D: 110 Go,
  G: probe OK (351 Go) ; fstier âge 7 min, cap 0, 0 erreur ; watchdog hôte UP (LastTaskResult 0) ;
  RSM condensation : vintage `build-59fd87b3d469ff25` sha `d6d8a036`, 13 déclencheurs /
  10 troncatures / 65 succès cloud (défaut connu roo-extensions #4872).
- **Sécurité** : 200 externes = site <ip 7018c3484a5d> (20), web1 <ip da2e3256f884> (2), 92.184.113.10 et
  92.184.113.253 (2, famille Free mobile) — aucun inconnu. Census 12 h : 4 954 req (6,9/min),
  4 sièges via hub (po-2023 981, po-2028 923, po-2024 811, po-2027 482), 1 755 sans en-tête
  machine (sondes curl 1 417, condensation, scanner).
- **Organe** : exit 0 — overdue=28 waiting=7 repaired=1101 (9 sur défaut connu de l'hôte), aucune
  de la lane. **nbaudit** : ok (09:14Z), planned 0, fresh_ahead 7 (`19451:Texte/`). **Veille
  amont** : exit 1 — 21 SAME, 15 WAKE, 0 ERR (vllm#69141/69181/69444, fork-open-prs 827/824,
  listes HF, ThinkingCap `e13234b0`).
- **PR #32256 / #32259** : rouges réels vus aux watchers — `Every PR-added notebook carries a
  stable id` (carnet neuf sans `metadata.coursia.id`) sur les deux ; `Always-on guards -- metadata
  + body` (« Grain tag absent ») sur #32259 était un run du 08:42Z antérieur au PATCH du body
  (09:04Z), disparaît au re-run. **Frappe par l'organe** `scripts/notebook_tools/notebook_ids.py`
  (insert_id_into_text, invariant I1) via Git Data API : **#32256 `nb-2386badb59` commit
  `83ea36a9ab`** (Automata-04) ; **#32259 `nb-aedb03f441` commit `f31786c490`** (Complexity-06c).
  Heads poussés 09:41Z, checks à re-vérifier au cycle suivant.
- **Question user capacité (09:44Z)** : lanes Haiku servies = 4 sièges mesurés (hub) ; marge KV à
  6 running (81,7 %) ≈ 1-2 sessions longues ; tapis plafonné par `--seat-cap 2` (2 running
  #32253/#32258, 1 pending #32262, max-active 8) — 3 défendable, file = 1 grain (03c retenue
  c0021) ; `nb_audit` planned 0. **AWQ maison** : précédent K2-Horizon (llm-compressor
  GPTQModifier, checkpoint par couche) = 13,8 min/couche × 49 = 11-16 h GPU 2 ; Qwen4 40 couches
  ⇒ ~9-12 h, une nuit GPU 2 suffit juste (2 nuits sûres) + ~1 j adaptation + ~2 h validation.
- **ms#2205/2206/2192** : revues favorables postées, fusion bloquée faute de code owner ;
  **vllm#835** fusionnée 08:42Z. **CoursIA** : #32255 et #32262 ouvertes ⇒ 03c toujours retenue.

## Cycle 15/12 21:34Z — schedulers à 0 (mesuré), alimentation de la station 3d relancée, dispatch c0358

- **Question user (21:19Z)** : « tes schedulers nb_coder et nb_audit tirent-ils toujours toute la
  capacité dispo du modèle ? » — **non** (mesures 21:19:58Z et 21:21:06Z) : moteur 6 puis 7
  running / 32, 0 attente, KV 62 % → 77 %, décodage ≈ 242 jetons/s (16 452 jetons en 68 s ; banc
  N=16 : 526,9). Census 30 min (252 req, 8,5/min) : hubs po-2023 75, po-2024 66, po-2028 32,
  po-2027 14 (186 corps de 100 Ko à 1 Mo), 58 sondes curl, 5 × 401 Go-http-client ; **0 requête
  nb_coder / nb_audit**. Tapis : dernier lancement 12:46:40Z, `pending 0`, feeder
  `PENDING-EMPTY`, `nb_coder_reserve.py` 21:26Z `pool_a=0 pool_b=46 lots=37` ; nbaudit `planned 0`.
- **Plafonds lus** (ligne de commande du scheduler + porte) : `--max-active 8` (ramp fixe `[8]` :
  budget = 8 − max(actifs, running moteur)), `--seat-cap 2`, `--launch-gap-s 300` ; porte jaune à
  running ≥ 8, rouge à ≥ 12 ; règle c0021 (station 3, point 5) : au plus 2 pages ouvertes non
  livrées par lane. ⇒ la consommation nb_coder de la lane est bornée à 2 grains ; le levier est
  l'alimentation, et la marge réelle est côté KV (23-38 % libres avec 7 sessions longues).
- **Chaîne d'alimentation (relue)** : `scripts/coordination/rust_tapis.py` (CoursIA) ne voit une
  page qu'avec son issue de spec (`Spec portage Rust -- <page>`, statut `[SPEC-…]`, ligne
  `Grain: … -- lane …`, mention `evcxr` = amorce exécutée). Tableau du coordinateur (commentaire
  7730275725 de #32246, mesure 10:11Z) : Dynamics-04 `SPEC-DRAFT`, les 9 autres pages 3d « à
  spécifier ». Atelier des producteurs : `D:/Production/nbcoder/rust_std_lot12/`
  (`PRODUCER_BRIEF.md`, `pub/build.py` station `Station3d`, `pub/feeder_lines.py`), noyaux et dumps
  dans `D:/vllm/.tmp/rust_std_lot12_ref/`. Une page = noyau de référence (sorties identiques
  octet pour octet, deux chaînes) + oracle 4 graines + squelette ; ≈ 1 h de producteur Sonnet.
  Règle 7 (consolidation d'abord) vérifiée : 115 PR ouvertes, aucune sur les 8 pages 3d restantes.
- **Relance 21:40Z** : deux producteurs Sonnet en arrière-plan, ordre du tableau — GameTheory-04d
  (35 cell., 13 code ; numpy `mean`/`isfinite`/`clip`/`linspace`/`exp`/`default_rng`, `Fraction`)
  et GameTheory-06l (24 cell., 10 code ; `inspect`, `itertools`, `pathlib`, `re`). Briefs générés
  par `.tmp/harness/c0357/mk_briefs.py` depuis `PRODUCER_BRIEF.md` ; dump de source avec sorties
  committées : `dump_page.py`. 04d n'est pas bloquée (le jugement de 16:2xZ tenait à l'échéance du
  tour). Reprise : vérifier (`portable12.py`, `fill12.py`), publier (`publish.py Station3d
  --only <clé>`), une ligne feeder par grain nouveau ; puis 11e et 13b.
- **PR de la lane** : fusionnées #32256 (17:14:06Z), #32259 (17:24:25Z), #32208 (21:38:50Z),
  #32214 (21:44:30Z), #32238 (21:55:20Z) ; ouvertes, PR gate PASS, approuvées, sans commentaire
  depuis 19:30Z : #32281, #32282, #32305 (1 échec = Naming canon advisory, état de série connu).
- **Dispatch c0358** (coordinateur CoursIA, 21:32:51Z, jusqu'à ~01:13Z) : les lots #27790, #27884
  et #27948 marqués NEUF portent l'en-tête `chemin-rust-2026-12-15` qui ferme les pages neuves
  (station 3 / station 4 non ouverte / station 7) ⇒ tour = station 3d + en-vol. `check_lane_claim`
  CLEAR sur les 5.
- **Prod (21:54Z)** : health 200 (3,4 ms), RC=0, même boot 14/12 11:37:13Z, 0 OOM, 0 préemption,
  GPU 0/1/2 23 391 / 22 424 / 8 784 MiB (marge GPU 0 ≈ 1,15 Gio), watchdog 3 988/4 000 `OK`, aucun
  WEDGE ; 7 running, KV 74,7 %, préfixe 94,8 % (1 234 727 984 / 1 302 957 837) ; commit hôte
  73,0 % (279,9/383,5 GB, marge 103,6) ; organe exit 2 — overdue=34 waiting=7 repaired=1115, 0 de
  la lane ; veille amont exit 1, 0 ERR, rien d'actionnable (aucun AWQ ; finetunes BF16 du jour).

## 15/12 23:34Z — surveillance (prod, hôte, tapis, veille), page 04d livrée, retrait Docker du Mainteneur

- **Prod (23:52Z)** : health 200 (5,5 ms), RC=0 status=running health=healthy, `StartedAt`
  2026-12-14T11:37:13Z (inchangé), 5 000 lignes 0 OOM 0 préemption, GPU 0/1/2 23 201 / 22 424 /
  8 839 MiB (total 24 564), 3 conteneurs Up, `/dev/shm` 237 Mo / 63 Go (1 %), watchdog
  3 988/4 000 `OK health=200 decode=200`, aucun WEDGE/CRASH-LOOP/RESTARTING/BOOT-STALL depuis le
  boot, fstier âge 2 min tier 0,0 Go cap 0,0 Go guest 95,8 Go c_free 9,8 % 0 erreur. Metrics :
  préfixe Σ cached 1 317 284 016 / 1 391 443 976 = **94,67 %**, préemptions 0, KV 66,3 %,
  6 running, 0 attente.
- **Hôte** : commit 269,5 / 383,5 GB = **70,3 %** (marge 114,0 GB) ; C: 365 Go libres (91 % occupé),
  D: 139 Go (86 %), G: 347 Go probe OK ; watchdog hôte UP (health 200/125 ms, LastTaskResult 0,
  aucun bloc non livré) ; **nbaudit** ok 23:12:44Z (runner_rc 0, deliver_rc 0, planned 0,
  fresh_ahead 7, `19451:Texte/`).
- **Sécurité** : 7 h — `?` 2 899 (2 873 × 200, dernier 23:52:54Z), site <ip 7018c3484a5d> 31 × 200
  (dernier 22:14:15Z), 92.184.113.4 4 × 200, 92.184.113.218 1 × 200, web1 <ip 91a80dd23f14> 1 × 200 ;
  aucun inconnu en 200. Census 12 h : 5 087 lignes / 719,8 min ≈ 7,1 req/min ; clés MEDIUM
  `be312daf7c1c` 4 948, refusée connue `1f7f6080cb65` 121, NONE 4, **fp `77445ece0b46` 1** = 401
  seul sur `/v1/models`, UA Mozilla/5.0, IP 193.233.55.146 (14/12 22:28Z, 15/12 09:54Z, 12:46Z)
  → clé refusée, la porte tient (ligne au rapport). Statuts 200 4 922 / 401 139 / 400 26.
- **Condensation RSM** : vintage `build-59fd87b3d469ff25` sha `d6d8a036` (14 commits derrière
  `origin/main` au `merge-base`, même vintage que les cycles précédents) ; 15/12 UTC : 40
  déclencheurs / 28 troncatures (`applying deterministic truncation`) / 185 succès cloud (défaut
  connu roo-extensions #4872). Workspace-vllm condensé à 23:53:16Z (13 archivés, 10 gardés).
- **Veille amont** (exit 1, 0 ERR) : WAKE `vllm-69141`/`69181`/`69444` (Inkling 2, information
  seule) ; `fork-open-prs` 820 792 → `844 827 824 820 792` (#827 MiniCPM5 bench read-out, #824
  liste de veille po-2026, #844 pilote trio en revue) ; listes HF nouvelles (asf0 Strix-W8 /
  Mixed16 / W4-G16 = compressed-tensors, Echo9Zulu Swift Heretic AutoRound W4A16 ; quants base et
  Swift, finetunes) ; qualification : aucun AWQ propre ni W4A16 neuve qui déclenche un banc.
  Passes par nom : `Qwen4-35B-A3B-AWQ` 15 ids, `Qwen4-35B-A3B-W4A16` 60 ids — rien de retenu.
- **Organe** : **exit 4** (verrou mono-observateur tenu par une autre passe, pid 53768 siège
  MYIA-AI-01 depuis 23:51:47Z) — cette passe n'a RIEN mesuré ; ne rien conclure.
- **Tapis** : feeder a poussé #32373 (06l) à 23:43:42Z puis #32375 (04d) à 23:52:45Z ; dernier tick
  23:52:11Z `held gate-yellow pending 0 active 1` ; state : running 1 (#32373, attempt 1, lancé
  23:44:37Z, pid 5764), done 21, failed 49, withdrawn 2, queue 72, pending 0 ; 2 interpréteurs
  scheduler ; keepalive Running, LastTaskResult 2147946720 (bénin documenté).
- **Registre** : collecteur lit `myia-ai-01|vllm` entrée 22:22:35Z « live » (Q101, Q100, Q99,
  Q94) — rien à re-poster. `global` : ERROR CoursIA-3 23:29:49Z (commentaire de claim #7752873931
  publié sous le login partagé `jsboige` en lane DEGRADED ; Papermill 900 s sur
  `fix/31464-ict24-paths`) — hors lane vllm, noté. Mention 23:53:48Z de po-2026:Embeddings :
  #844 nouvelle tête `44434e13d1` (44 tests), relire points 1-4 au cycle suivant.
- **Page 04d livrée (23:52Z)** : voir `[INFO] ai01-vllm-info-gt04d-publiee-20261215T2353Z` —
  spec CoursIA #32375, ligne feeder poussée ; 2 pages ouvertes non livrées (#32373, #32375) ⇒
  c0021 : 11e / 13b attendent une PR CoursIA.
- **Maintenance / Docker (23:46Z)** : conteneur `gguf-serve-q4fix` (arrêté Exited(1)) et image
  `63a160daa7b2` (= `vllm/vllm-openai@sha256:63a160…`, digest du registre amont, donc
  récupérable par digest) retirés sans `--force` (rc 0) ; journaux q4fix conservés + inspect
  archivé dans `.tmp/gguf/build/logs/` ; `tts-qwen-ai01` pas à la lane (préservé) ; réponse
  `ai01-vllm-reply-docker-retrait-20261215T2346Z` sur le dashboard machine.

## 16/12 01:34Z — surveillance ; grain 06l livré par réparation d'opérateur (PR #32394) ; grain 04d représenté ; vllm#820 relue et fusionnée

- **Prod (01:34Z)** : health 200 (3,2 ms), RC=0 status=running health=healthy, `StartedAt`
  2026-12-14T11:37:13Z (inchangé), 5 000 lignes 0 OOM 0 préemption, GPU 0/1/2 23 172 / 22 424 /
  8 839 MiB (total 24 564, marge GPU 0 ≈ 1 392 MiB), 3 conteneurs Up, `/dev/shm` 248 Mo / 63 Go
  (1 %), watchdog 3 988/4 000 `OK health=200 decode=200`, 0 ligne famille WEDGE depuis le boot,
  élagueur âge 14 min tier 0,0 Go cap 0,0 Go guest 99,8 Go c_free 9,7 % 0 erreur. Metrics :
  préfixe Σ cached 1 422 638 432 / 1 502 070 406 = **94,71 %**, préemptions 0, KV 47,8 %,
  4 running, 0 attente.
- **Hôte** : commit 266,4 / 383,5 GB = **69,5 %** (marge 117,1 GB) ; C: 362 Go libres (91 %
  occupé), D: 149 Go (85 %), G: 344 Go sonde OK ; watchdog hôte UP (200/89 ms, exit 0), 0 bloc
  non livré ; nbaudit ok 01:12:45Z (planned 0, fresh_ahead 7, `19451:Texte/`).
- **Sécurité** : 7 h — `?` 3 121 (3 102 × 200, dernier 01:34:53Z), site <ip 7018c3484a5d> 32 × 200
  (dernier 00:54:35Z), 92.184.113.4 4 × 200, 92.184.113.218 1 × 200, web1 <ip 91a80dd23f14> 1 × 200 ;
  aucun inconnu en 200. **Journal complet** (12 454 lignes, 14/12 20:34:53Z → 16/12 01:53:20Z) :
  bloc `92.184.113.x` = **19 requêtes acceptées de 5 adresses** (`.253` 10, `.4` 5, `.170` 2,
  `.10` 1, `.218` 1), la dernière 15/12 20:07:02Z, aucune depuis ; toutes `fp=be312daf7c1c`
  (= `VLLM_API_KEY_MEDIUM`), UA `OpenAI/JS 4.104.0`, sans en-tête de lane, corps 6 597-14 088 o.
  Clé inconnue `fp=fefb5a032192` 1 = 401 seul sur `/v1/chat/completions`, IP 187.7.206.46, UA
  `OpenAI/Python 1.65.0`, 15/12 19:21:43Z → clé refusée, la porte tient (ligne au rapport).
  `193.49.65.9` (Q94) : 0 requête dans le journal. Census 12 h : 5 602 lignes / 719,7 min ≈
  7,8 req/min ; UA Bun/1.4.5 3 944, curl 1 400, Go-http 121, aiohttp 54, OpenAI/JS 53,
  AsyncOpenAI 17 ; clés MEDIUM 5 476, refusée connue `1f7f6080cb65` 121, NONE 4 ; statuts
  200 5 445 / 401 126 / 400 31 ; corps 100K-1M 3 731, <1K 1 564.
- **Veille amont** (exit 1, 0 ERR) : WAKE `vllm-69141`/`69181`/`69444` (Inkling 2, information
  seule) ; `fork-open-prs` 844 827 824 820 792 ; ids HF nouveaux (quants, finetunes, swift,
  thinkingcap), `hf-rev-thinkingcap` → `e13234b05e…`, `hf-rev-adaptive-looped` → `530c6552a5…` ;
  `hf-quants-base-awq` SAME (aucun AWQ) → aucun banc. **Ligne de base non réécrite** : #824 et
  #827 (autres sièges) n'ont toujours aucune revue de cette lane — le réveil reste légitime.
- **Organe** : exit 2, lecture complète 102/102 tableaux — overdue=34 waiting=8 repaired=1093,
  0 de cette lane (donné en données, échéances des voisins non appropriées).
- **Tapis (01:34Z)** : feeder `01:23:36Z PENDING-EMPTY`, `01:33:40Z drift-sweep 1 PRs,
  drifted=[]` ; dernier tick 01:00:39Z `held gate-yellow pending 0 active 0` ; grains failed 51,
  done 21, withdrawn 2, running 0 ; queue 72, pending 1 ; 2 interpréteurs scheduler ; keepalive
  Running, LastTaskResult 2147946720 (bénin documenté).
- **Grain 06l (#32373) — `pr-integration-red:twin-parity-changed` : cause racine lue dans les deux
  sources, réparation d'opérateur, PR #32394.**
  - Chronologie : tentative 1 23:44:37Z `verify-error` (récupération 1, retry 60 s) ; tentative 2
    00:02:50Z → 00:11:55Z : verdict `pr-integration-red:twin-parity-changed`, verify `approve`,
    2 gardes rouges sur 5, toutes twin-parity (`Python a drift (content) : a2911330 -> bd1adc7a`),
    rescelle forcé rc=1 sans fichier d'audit ; worktree conservé, claim libéré, PR nulle, branche
    non poussée. Contre-mesure de la lane : même dérive par `--check` lancé dans le worktree
    (exit 1).
  - Cause racine : l'insertion du lien de navigation vers le jumeau Rust est une modification
    **asymétrique** (le carnet Python bouge d'une ligne markdown, le jumeau C# ne bouge pas) ;
    `check_twin_parity.py --update` la refuse sans `--reason` (`twin_parity_attest.run_update`,
    classes refusées) ; le `reseal_pair` du harnais épinglé (`nb_coder_integrate.py:1256`) n'en
    passe pas ⇒ garde rouge, branche retenue. Défaut du harnais, **non corrigé ici** (harnais
    épinglé) : à porter dans sk-agent — passer un `--reason` dérivé du geste d'intégration.
  - Geste (recette des grains 32229/32252 du 15/12) : attestation écrite par l'organe du dépôt
    (`--update --pair … --by myia-ai-01:vllm --reason « lien vers le jumeau Rust inséré dans la
    ligne de navigation … »`, exit 0) → `0003-2026-12-16-myia-ai-01-vllm.yaml` ; commit
    `0ba56585183` ; 6 gardes rejouées rc=0 (`DRIFT_RESOLVED`, verdict PASS) ; push (≈ 8 min) ;
    `grain_deliver.py` (dry-run puis `--apply`) → **PR #32394** (créée 02:00:58Z) + `[DELIVERED]`
    sur l'issue (`7756449652`) + trace `pr-created` (sauvegarde `.bak-pr-integration-red`) ;
    identifiant stable par `mint_pr.py` → tête `6e2f993464e7`, `metadata.coursia.id =
    nb-628fc48542` (24 cellules, 10 code ; trailers Lane + Co-Authored-By). PR : 3 commits,
    5 fichiers, +1663/−2, fusionnable ; CI à 02:14Z : 20 verts, 6 en cours, 19 en file, 0 rouge.
    **Durée d'arrêt : 00:12Z → 02:01Z, ≈ 1 h 49 min.**
  - Corps de PR : ligne « Réparation d'opérateur » ajoutée (`grain_deliver.py` modifié pour
    cela) — les 4 PR du 15/12 livrées par le même script ne disaient que « rescellée,
    attestation en dernière opération ».
- **Grain 04d (#32375) — `stage2-call-failed: empty model response` (8 tentatives, 1 623,5 s).**
  Lignes d'usage du `driver.log` : `completion_tokens=4157` puis `9199` (appels sains), puis
  **`32768` dont `reasoning_tokens=32768`** sur les deux derniers appels d'étape 2 — tout le
  budget de complétion pris par le raisonnement, contenu visible vide. Moteur sain sur la fenêtre
  (200, 0 OOM, 0 WEDGE). Piège connu : budget de pensée contre `max_tokens`.
  **Représentation** : une ligne recopiée telle quelle dans `pending.jsonl` est **ignorée**
  (`skip already-known 32375`, 01:53:44Z) — le feeder ne re-joue jamais un grain connu (piège 1,
  `REOFFERABLE = ("failed", "withdrawn")`) ; il faut `"retry": 1` (génération N+1) dans la ligne →
  fait à 01:59Z (382 o) → feeder `02:04:01Z retried 32375 retry=1 (inflight was 0)`, scheduler
  `02:04:46Z launched … attempt 1` (pid 14564). `stage2-call-failed` n'est pas dans
  `TRANSIENT_VERDICTS` : aucune reprise automatique par le feeder.
- **Dispatch c0359** (01:04Z, HIGH) : file = 5 lots Rust std hors chemin (#27790, #27884,
  #27948, #32199, #32227), « finir l'en-vol seulement » ; réponse en une ligne
  (`ai01-vllm-c0359-reponse-20261216T0205Z`, **amendée** : la première version portait
  « arrêté 50 min », mesure fausse — corrigée en ≈ 1 h 48 min, de l'arrêt du grain (00:12Z) à la
  livraison (02:00Z)) ; aucune PR ouverte de la lane : les 25 PR de ses grains
  sont fusionnées (lecture REST, `pr_health.py`), dont 13 le 15/12.
- **Relance Hermes T#265** (#198, #228, #239, 3e relance) : lignes datées posées
  (`7756636696`, `7756637040`, `7756637434`) — pauses maintenues, revue du 22/12 ; #239 : la
  session V4 promise avant le 15/12 n'a pas eu lieu, écrit tel quel.
- **vllm#820** (po-2026:Embeddings, `[ASK]` 01:59:46Z : dernier prérequis du jeu B4) : diff lu en
  entier (3 fichiers, +124/−10) ; arbre fusionné (`db31a73cf9` + `main` `c9f0b67182`, 104
  commits d'écart, sans conflit) : 24 tests du fichier (95,27 s), suite sans GPU telle que la CI
  la lance : **363 passed** (166,62 s) ; revue `6363697544` (COMMENT sur la tête, 3 remarques
  non bloquantes) ; **fusionnée** 02:11:29Z (`c6e037c5f8`), `main` raccord, worktree de test
  retiré.
- **Registre** : entrée du 15/12 22:22:35Z lue « journal » (condensation du `global` de
  23:53:40Z) → reposée `ask-user-vllm-20261216T0200Z` (magasin 01:55:25Z ; 4 ouvertes Q101,
  Q100, Q99, Q94 ; fait neuf Q99 : 5 adresses, 19 requêtes dans le journal). **Âge porté quand
  l'en-tête l'écrit** : `### Q99 (1 j) — …` (le collecteur lit la parenthèse) ; collecteur
  02:02Z (exit 0) : « live », âges 0 / 1 / 1 / 5 j. `global` à 97 % (49 688 / 51 200 o),
  condensation différée (#4527). Le résumé de condensation du workspace (02:00:58Z) écrit
  « Q99 = alerte sécurité IP <ip 7018c3484a5d> » — **faux** (hairpin du site, connu ; Q99 porte sur
  `92.184.113.x`) : corrigé par une ligne dans le `[DONE]`.
- **Canaux** : boîte à 1 238 messages, 0 non lu après lecture ciblée (dispatch c0359 répondu ;
  rapport C5 Hermes ICT-03b lu ; rapport claude-worker github-5444 lu — cadence de l'organe des
  escalades, niveau machine, aucun geste ; DM CoursIA-2 `tts-qwen-ai01` : ACK).

## 16/12 03:34Z — surveillance ; veille amont qualifiée et ligne de base réécrite ; 04d : noyau (30 s) et réponse vides, représenté ; proposition « classe mesurée » à CoursIA ; vllm#827 relue

- **Prod (03:38Z)** : health 200 (3,6 ms), RC=0 status=running health=healthy, `StartedAt`
  2026-12-14T11:37:13Z (inchangé), 5 000 lignes 0 OOM 0 préemption, GPU 0/1/2 23 181 / 22 424 /
  8 839 MiB (total 24 564, marge GPU 0 ≈ 1 383 MiB), 3 conteneurs running, `/dev/shm` 248 Mo / 63 Go
  (1 %), watchdog 3 988/4 000 `OK health=200 decode=200`, 0 ligne famille WEDGE depuis le boot,
  élagueur âge 14 min tier 0,0 Go cap 0,0 Go guest 93,5 Go c_free 9,6 % 0 erreur. Metrics (03:56Z) :
  préfixe Σ cached 1 516 878 864 / 1 601 171 097 = **94,73 %**, préemptions 0, KV 38,3 %,
  3 running, 0 attente.
- **Hôte** : commit 259,2 / 383,5 GB = **67,6 %** (marge 124,4 GB) ; C: 358 Go libres (91 %
  occupé), D: 159 Go (83 %), G: 340 Go (91 %) sonde OK ; watchdog hôte UP (200/61 ms, exit 0),
  0 bloc sans identifiant (0 / 0) ; nbaudit ok 03:12:43Z (planned 0, published 0, fresh_ahead 7).
- **Sécurité** : 7 h — `?` 3 367 (3 359 × 200), site <ip 7018c3484a5d> 29 × 200 ; aucun inconnu en
  200. Clés : MEDIUM `be312daf7c1c` 5 509, refusée connue `1f7f6080cb65` 121 (Go-http-client),
  NONE 4, inconnue `fefb5a032192` 1 (déjà relevée le 15/12 19:21:43Z, 401 seul). Statuts
  200 5 478 / 401 126 / 400 31 — les 31 « 400 » sont toutes « maximum context length is 262144
  tokens », la dernière 16/12 00:37Z, 0 dans les 2 h : débordement de fenêtre, pas une panne.
  Census 12 h : 5 635 lignes / 719,7 min ≈ 7,8 req/min (15 15:40Z → 16 03:39Z) ; UA Bun/1.4.5
  3 978, curl 1 400, Go-http 121, aiohttp 54, OpenAI/JS 42 ; sièges po-2023 1 441, po-2027 957,
  po-2028 740, po-2024 655, sans en-tête 1 842 ; corps 100K-1M 3 787, <1K 1 564.
- **Condensation RSM** : build servi `build-b4426d3ddb638e93` (sha `38c15f9b`, v1.0.14, construit
  16/12 01:26:56Z) = main ; jour : 5 processus ; gardien 7 déclencheurs / 2 auto-condensed / 1
  échec de passe 1 / 2 « did not converge » (défaut #4872, donné en données) ; post-append
  03:09:43Z → terminée 03:09:54Z. Trio de WARN toutes les 5 min (`NonNominativeBaselineService
  non disponible`, `Recent heartbeat found for myia-ai-01 (0s ago)`, `Shutdown already in
  progress`) : 94 fois aujourd'hui, 492 hier — régime installé, périmètre RSM, à relayer au
  propriétaire, non diagnostiqué ici.
- **Veille amont** : passe 03:45Z exit 1, 0 ERR, 17 lignes WAKE sur 10 clés — **toutes qualifiées
  ce cycle**, puis **ligne de base réécrite** (mesurée 03:59Z, sur la branche du cycle, après la
  revue de #827) ; passe de contrôle 03:59Z : exit 0, **30 SAME, 0 WAKE, 0 ERR**.
  - `vllm-69141`, `vllm-69181` : mergify 15/12 08:39Z, « merge conflicts that must be resolved » —
    PR amonts en conflit, information seule. `vllm-69444` : compte rendu d'un testeur (2 × RTX
    5060 Ti 16 Go, SM120, TP=2), 14/12 20:16Z, information seule.
  - `fork-open-prs` : 844 827 824 792. #824 relue (`6363780197`, 02:21Z) ; #827 reciblée sur
    `main` à 02:25Z puis relue ce cycle (`6364581483`, rien à changer ; fusion d'essai
    `merge-tree 0016e8f5c1 × 8f81042637` exit 0) ; #844 relue deux fois (`6361483058`,
    `6362415472`) ; #792 inchangée depuis le 11/12 (autre siège).
  - Hub : 22 ids nouveaux dans `hf-quants-base`, 27 dans `hf-finetunes-base`, 16 dans
    `hf-quants-swift`, 5 dans `hf-quants-thinkingcap` ; **aucun AWQ** (`hf-quants-base-awq`
    SAME). Lu sur les seuls faits de configuration, rien d'essayé : les 4 bits non-MLX dépassent
    la place (dépôts de 35 à 46 Go, contre ≈ 41 Go utilisables sur deux cartes à 0,86 :
    `TokenAI-zer/…Sharp-oQ4-mtp` 35,2 ; `davetha/Swift-…W4A16-FP8PLE-B70` 43,8, gptq 4/128 ;
    `IteraCompute/Swift-…-MXFP4` / `-NVFP4` 45,9 / 46,9 ; `primitive-ai/…mixed-NVFP4-FP8-PLE-NVFP4`
    45,0) ; le reste est MLX, EXL3, GGUF, WSQ, QEngine ou hors format.
  - `hf-rev-thinkingcap` : l'id porte sur `bottlecapai/ThinkingCap-Qwen4-35B-A3B` (le finetune
    BF16), **pas** sur le quant NVFP4A16 d'AdrienBrault — lu dans le manifeste après une
    confusion de ce cycle. Révision `e13234b05e44` du 14/12 10:00:14Z, « Card: link our FP8, NVFP4
    and GGUF builds under Quantized versions » : fiche modèle seule. `hf-rev-adaptive-looped` :
    révision `530c6552a55d` du 15/12 10:20:31Z, « Model card metadata: set base_model_relation… » :
    métadonnées seules ; le verdict du 14/12 (pas de fenêtre) tient.
- **Organe** : exit 2, 102/102 tableaux, 327 archives, 158 s — overdue=40 waiting=5 repaired=1118,
  0 de cette lane. 3 échues depuis 02:00Z, toutes d'autres lanes : Epita (échéance 02:02:10Z),
  po-2026 CoursIA-3 (03:13:37Z), po-2024 claudish (03:24:46Z). Sonnerie du jour UTC déjà posée
  par po-2025:Maintenance à 00:00:09Z (RAPPORTÉ par Embeddings c57) — non rejouée ici.
- **Tapis (03:38Z)** : feeder `03:33:49Z retried 32375 retry=3 (inflight was 0)` ; scheduler
  `03:34:13Z requeued … retry 3`, `03:34:43Z launched … attempt 1` (pid 65560) ; grains failed 50,
  done 21, withdrawn 2, running 1 ; queue 72, pending 0 ; 2 interpréteurs scheduler ; keepalive
  LastTaskResult 2147946720 (bénin documenté).
- **Grain 04d (#32375) — deux causes mesurées, représenté (retry 3).**
  - Passage 2 (02:04:46Z → 02:48:19Z) : `kernel-start-failed` — `Failed to start kernel 'rust':
    Kernel didn't respond in 30 seconds`, 3 essais (02:46:48Z, 02:47:24Z, 02:48:06Z) ; rejoué seul
    par le feeder (`TRANSIENT_VERDICTS`, retry=2). Passage 3 (→ 03:16:06Z) :
    `stage2-call-failed: empty model response … no output:8`, 2e fois.
  - **Littéral localisé (VÉRIFIÉ)** : `papermill_mcp/core/jupyter_manager.py:354` —
    `run_in_executor(None, kc.wait_for_ready, 30)` : attente de poignée de main fixe à 30 s après
    `km.start_kernel()` (`:344`) ; ligne identique dans l'arbre épinglé `harness-2b278448`.
    Mesure indépendante (02:51Z, `jupyter_client` seul, même kernelspec) : démarrage à froid
    **39,6 s** ; à chaud 5,0-5,6 s (4 essais), encore chaud après 180 s. Ce qui rend le noyau
    froid : **non établi** ; ma suite de tests (02:45:40-02:48:30Z) recouvrait les 3 essais —
    contributeur possible, non établi.
  - **Réponses vides** : dans les passages 1 à 3, le 3e appel de construction (invite 85 522-86 958
    jetons) atteint `completion_tokens=32768` (`BUILD_MAX_TOKENS`, constante,
    `nb_coder_driver.py:5764` ; un rejeu, `:5939`). Passage 4 (lancé 03:34:43Z) : 3e appel vide
    (32 768 / 85 662), rejeu **non vide** (18 701 / 94 850), le modèle poursuit ; noyau non encore
    démarré à 04:00Z.
  - Rustine bornée : `kwarm_keep.py` (noyau de chauffe toutes les 290 s tant que le grain court
    sans avoir démarré le sien) — 03:14:47Z 5,3 s ; 03:44:35Z 5,4 s ; 03:49:30Z 5,2 s. Deux
    sondes de diagnostic ont laissé 3 noyaux evcxr orphelins (02:5xZ), arrêtés et comptés
    (0 restant).
  - Coût : 3 passages perdus ≈ 91 min de moteur, aucun livrable. **Proposition au propriétaire**
    (roo-extensions) : attente réglable par noyau — `global`
    `ai01-vllm-proposal-papermill-kernel-start-timeout-20261216T0400Z` (cross-post machine +
    workspace roo-extensions, 2/2).
- **Outil d'opérateur `grain_repair.py`** (`D:/Production/nbcoder/ops/`, README à côté, avec
  `grain_deliver.py` et `mint_pr.py`) : répare un grain arrêté sur `pr-integration-red:twin-parity-
  changed` — mesure que la seule différence du jumeau Python est un élément de navigation écrit
  par le harnais (effacement exact des 6 formes de `plan_nav_link`, `nb_coder_integrate.py:861-1055`,
  et des lignes de tableau), puis attestation par l'organe du dépôt, commit, 6 gardes, push,
  livraison, PR. À sec : branche réelle 06l et les 8 formes acceptées, 16 mutations refusées ;
  **pas encore joué de bout en bout**. Après une livraison d'opérateur, `state.json` garde
  `status: failed` + `last_verdict` : la vérité « livré » est la trace (`verdict: pr-created`).
- **Proposition à CoursIA** (rescelage de parité ; 10 grains arrêtés depuis le 14/12 18:06Z) :
  classe **mesurée** `navigation-seule` dans l'organe du dépôt — `global`
  `ai01-vllm-proposal-twin-parity-reseal-20261216T0250Z` + DM au coordinateur (02:46Z) ;
  complément 03:55Z (`…-complement-20261216T0400Z`) : l'option « le harnais passe `--reason` » a
  été refusée par le coordinateur le 15/12 (ms#2192, revue `6342547158`). ms#2192 (correctif
  « claim tardif » seul) : approuvée 15/12 16:50Z par le compte `myia-ai-01`, toujours ouverte →
  lecture complète puis fusion au prochain cycle. Aucune réponse à 04:00Z.
- **vllm#848 fusionnée** (`0016e8f5c1`) : `--write-baseline` garde le `_doc` propre au manifeste
  (`setdefault`) ; un délai d'attente (`OSError`) est un `ERR` (exit 2) au lieu d'une trace avec
  exit 1 ; 4 tests (3 échouent sur le script précédent) ; suite telle que la CI : 367 passed
  (169,70 s).
- **Alimentation** : tapis sans grain (`PENDING-EMPTY` 03:16:52Z → 03:33:47Z) ; places c0021 : 06l
  livrée (#32394) → 1 place libre, prise par **11e** ; producteur Sonnet lancé 03:31Z sur
  `GameTheory-11e-Global-Games` (26 cellules, 10 de code, numpy **et** scipy : des cellules
  peuvent ne pas se porter en Rust std seul — le producteur doit le dire) ; 13b attend une 2e
  place.
- **Registre** : entrée `ask-user-vllm-20261216T0200Z` lue « live » par le collecteur (03:44Z,
  exit 0) — 4 ouvertes (Q101, Q100, Q99, Q94), aucune nouvelle, aucune close ; non reposée.
- **Canaux** : boîte 1 237 messages, 0 non lu ; `machine` : 1 ASK neuf = LivresAgités → claudish
  (pas pour cette lane) ; `global` : #5443 point 2 (CoursIA, qdrant) ; signalement papermill de
  po-2023:CoursIA (02:15Z, 02:45Z : exécution async expirée) — autre symptôme, même serveur,
  aucun lien établi.

## 16/12 05:34Z — surveillance ; 11e échoue comme 04d (4 passages sur 4, même défaut) ; correctif harnais en écriture ; lot : stock 13b et 14b en production ; veille amont qualifiée et ligne de base réécrite ; registre reposé

- **Prod (05:48Z)** : health 200 (3,9 ms), RC=0 status=running health=healthy, `StartedAt`
  2026-12-14T11:37:13Z (inchangé), 5 000 lignes 0 OOM 0 préemption, GPU 0/1/2 23 190 / 22 424 /
  8 839 MiB (total 24 564, marge GPU 0 ≈ 1 374 MiB), 3 conteneurs running, `/dev/shm` 248 Mo / 63 Go
  (1 %), watchdog 3 988/4 000 `OK health=200 decode=200`, 0 ligne famille WEDGE depuis le boot,
  élagueur âge 23 min tier 0,0 Go cap 0,0 Go guest 94,1 Go c_free 9,6 % 0 erreur. Metrics (05:48Z) :
  préfixe Σ cached 1 592 382 464 / 1 680 724 435 = **94,74 %** (device seul = même valeur), préemptions 0,
  KV 40,4 %, 4 en cours, 0 en attente, 28 636 520 jetons générés depuis le boot.
- **Hôte** : commit 254,9 / 383,5 GB = **66,5 %** (marge 128,6 GB) ; G: 341 Go libres (91 %) sonde OK ;
  watchdog hôte UP (200/146 ms, LastTaskResult 0), 0 bloc non livré ; nbaudit ok 05:13:10Z
  (planned 0, published 0, fresh_ahead 7). Prouveur : aucune passe armée.
- **Sécurité** : 7 h — `?` 3 359 (3 353 × 200), site <ip 7018c3484a5d> 13 × 200 ; aucun inconnu en 200.
  Clés : MEDIUM `be312daf7c1c` 13 793, refusée connue `1f7f6080cb65` 333 (Go-http-client), NONE 11,
  inconnues `77445ece0b46` et `bdcbeb2bbbf0` 3 chacune — toutes 401 (`Mozilla/5.0`, `/v1/models`,
  193.233.55.146, 14/12 22:28Z → 15/12 12:46Z) : famille du scanner déjà connue, la porte tient.
  Statuts 200 13 762 / 401 371 / 400 31. Census (fichier : 14/12 20:34:53Z → 16/12 05:48:11Z, 14 164
  lignes) : UA Bun/1.4.5 9 496, curl 3 908, Go-http 333, AsyncOpenAI/Python 174, OpenAI/JS 151 ;
  sièges po-2023 3 046, po-2028 2 280, po-2027 1 990, po-2024 1 938, sans en-tête 4 735 ; modèles
  swift-1.5-27b 9 668, qwen3.6-35b-a3b 4 078, qwen4-35b-a3b 1.
- **Condensation RSM** : build servi `build-b4426d3ddb638e93` (sha `38c15f9b`, v1.0.14, construit
  16/12 01:26:56Z, inchangé — lecture seule, sans fetch dans le checkout d'une autre lane) ; 107
  fichiers RSM du jour ; post-append 04:07:35Z et 04:35:52Z terminées ; `condense-health` 05:06:35Z
  au-dessus du seuil (horloge armée), identifiants posés 05:06:57Z. Compteurs du jour : gardien
  10 déclencheurs / 4 auto-condensed / 1 échec de passe 1 / 3 « did not converge » (#4872, en
  données) / 52 « cloud fallback condensation succeeded ». WARN `BaselineManager`
  (`NonNominativeBaselineService non disponible`) répété toutes les 1-5 min : régime déjà relevé,
  périmètre RSM, à relayer au propriétaire.
- **Veille amont** : passe 05:47Z exit 1, 0 ERR, 8 lignes WAKE sur 4 clés — toutes qualifiées ce
  cycle, puis **ligne de base réécrite** sur la branche du cycle.
  - `vllm-58813` : PR amont de he-yufeng « [Bugfix][Model] Build the Qwen3.5 MTP head unquantized
    when the checkpoint ships it dense » **fermée sans fusion** le 16/12 05:41:01Z (`merged_at`
    absent) ; commentaire de clôture de l'auteur (05:40:54Z) : « The code it builds on is gone from
    main, and the direction upstream has settled on is a different layer. » Information seule : la
    famille décodage spéculatif/MTP est CLOSE 0/5 ici. Relais po-2028:vllm (sa veille locale exit 2,
    05:48Z) → réponse DM 06:01Z (`msg-20261216T060127-u5qe2r`).
  - `fork-open-prs` 844 792 : #827 et #824 **fusionnées par po-2026:Embeddings** à 04:04:53Z et
    04:05:01Z (merge sha `dab86ea494` / `40565da412`, rapporté en c58) ; #844 attend l'admission
    po-2025:vllm ; #792 inchangée (autre siège).
  - Hub : 2 ids nouveaux dans `hf-quants-base` (`dendriteholdings/Ingot-X-35B`, config illisible
    404 ; `danielhanchen/Qwen4-35B-A3B-INT8-testing`, compressed-tensors INT8, 56,8 B params, dépôt
    80,8 GB, tag vllm False) et 1 finetune (`nectec/Pathumma-llm-text-qwen4-35b-a3b-4.1.0`, 56,8 B,
    dépôt 113,7 GB, sans quantification) ; **aucun AWQ** (`hf-quants-base-awq` SAME) ; rien
    d'essayable (dépôts très au-dessus des ≈ 41 Go utilisables sur deux cartes à 0,86). Un 2ᵉ finetune apparu entre-temps
  (`Tenvor/Blackwell-Model-Pack`, config illisible 404) a fait un WAKE à la passe de contrôle ; qualifié,
  ligne de base réécrite une seconde fois ; contrôle suivant : exit 0, **30 SAME**.
- **Organe** : exit 2, 102/102 tableaux, 331 archives, 166 s — overdue=40 waiting=5 repaired=1118,
  0 de cette lane ; une lecture de tableau en délai (tools-call, 10 s, best-effort). Sonnerie du
  jour UTC déjà posée par po-2025:Maintenance à 00:00:09Z (rapporté par Embeddings c58) — non rejouée.
- **Tapis (05:48Z)** : arbre épinglé `harness-28c637dc` présent, 2 interpréteurs scheduler (pids
  69980, 77400), `state.json` fraîche (âge 0 min) ; feeder `05:44:02Z drift-sweep 1 PRs, drifted=[]`
  puis `PENDING-EMPTY all fed grains terminal` ; grains failed 52, done 21, withdrawn 2 ; file 73,
  pending 0 ; keepalive LastTaskResult 2147946720 (bénin documenté), `rust kernel ready in 7.4 s`.
- **Grain 11e (#32417) — échoué à 05:27:22Z, même signature que 04d.** Nourri 05:03:46Z, lancé
  05:04:39Z (pid 68780, porte verte, mode block), 1 363 s ; relevé
  `live/runs/issue-32417-36682a88/issue-32417.json` : plan 83,5 s ; `2-build+0` 121,3 s (15 028
  car.) ; `2-build+8` 432,1 s, `completion_tokens=32768`, 0 car. ; `2-build+8-retry` 457,6 s,
  `completion_tokens=32768`, 0 car. → `stage2-call-failed: empty model response — agent.invoke
  produced no output:8`. Sur l'appel en échec (`tools: true`) le moteur a produit 107 805 jetons
  pour 4,95 M jetons d'invite (plusieurs tours d'outils), puis un dernier tour coupé au plafond.
  **4 passages sur 4** avec cette signature (04d ×3, 11e ×1). Le noyau du grain n'a jamais démarré
  (échec avant l'exécution) ; le chauffe-noyau s'est arrêté seul à 05:29:15Z.
- **Le feeder ne rejoue pas ce verdict** (`nb_coder_feeder.py:480-489` : rejeu automatique une seule
  fois et seulement sur `TRANSIENT_VERDICTS`) → `FED-GRAIN-ENDED 32417 failed … (streak 1/5)` ; les
  passages 2 à 4 de 04d venaient de mes lignes `retry:N`. **Les deux places c0021 du lot #32246
  sont donc tenues par des pages en échec sur ce défaut** : plus aucun grain Rust ne peut entrer sur
  ce lot sans correctif harnais ou page allégée. **Non établi** : taille de la réponse attendue
  (quatre cellules autonomes de ≈ 200 lignes) ou dérive de raisonnement ; la trace de la
  conversation sk-agent (`9e67ed0e-…`) n'a pas été retrouvée sur disque (recherche par nom, 4 racines).
- **Correctif harnais (en écriture)** : producteur Sonnet lancé 05:14Z — branche
  `ai01-vllm/nb-coder-empty-at-cap-bisect` sur `jsboige/jsboige-mcp-servers` (clone
  `D:/vllm/.tmp/harness/ms_pr04d_c0357`, **sans PR** : la lane vérifie puis ouvre la PR) — une
  réponse vide dont l'usage atteint le plafond devient une 3ᵉ cause de bissection de tranche, et la
  même tranche n'est plus redemandée à neuf. Suite complète `harness/nb_coder` en cours à 06:03Z.
- **Alimentation du lot** : tableau du lot relu (commentaire 7730275725 de #32246) ; 5 pages
  restantes à notre nom (13b, 14b, 16k, Dynamics-10, Metajeux-01 — toutes avec jumeau C#, sans
  carnet `-Rust`) ; sources 13b et 14b extraites d'`origin/main` en lecture seule (`srcdump12.py`,
  copies identiques aux blobs : 13b 29 cellules / 12 code / 23 595 car. de code ; 14b 28 / 9 /
  10 811) ; producteurs Sonnet 13b et 14b lancés 05:14Z (**stock non publié** — lot plein) ;
  16k, Dynamics-10 (imports `urllib` + `os`, réseau à qualifier) et Metajeux-01 restent à extraire.
- **Registre** : collecteur 06:01Z lisait `myia-ai-01|vllm` en « **journal** » (entrée 15/12
  22:22:35Z ; la reprise de 02:00Z avait quitté la vue vive) → entrée **reposée**
  `ask-user-vllm-20261216T0605Z` (4 ouvertes : Q101 0 j, Q100 1 j, Q99 1 j, Q94 5 j ; Q99 : 17
  requêtes toutes en 200, 5 adresses, dernière 15/12 20:07Z ; Q94 : 0 requête dans le journal) ;
  append `success: true`, global à 79,5 %. Premier passage du collecteur en échec d'instrument
  (`workspace-CoursIA` muet, délai 10 s), rejoué exit 0 → `live` (entrée 06:03:04Z).
- **Canaux** : boîte 1 232 messages, 1 non lu (mention po-2028:vllm, relais #58813) → lu
  (`mark_read` ciblé) + réponse DM ; `global` mentions : aucune ; workspace : dernières lignes =
  mon [INFO] ms#2192, mon [DONE] 11e, po-2026:Embeddings c58, po-2028:vllm WARN/DONE.

## 16/12 07:34Z — surveillance ; dispatch c0360 (2 grains bloqués sur ms#2227) ; veille amont qualifiée, ligne de base réécrite

- **Prod (07:35Z)** : health 200 (3,6 ms), RC=0 status=running health=healthy, `StartedAt`
  2026-12-14T11:37:13Z (inchangé), 5 000 lignes 0 OOM 0 préemption, GPU 0/1/2 23 181 / 22 424 /
  24 115 MiB (total 24 564 ; GPU 2 = CoursIA), 3 conteneurs running (Up 44 h), `/dev/shm` 248 Mo /
  63 Go (1 %), watchdog 3 988/4 000 `OK health=200 decode=200`, 0 ligne WEDGE / CRASH-LOOP /
  RESTARTING / BOOT-STALL (journal du 14/12 21:40Z au 16/12 07:36Z), élagueur âge 10 min tier 0,0 Go
  cap 0,0 Go guest 92,9 Go c_free 9,6 % 0 erreur (cap 0 = pression C: ; C: 359 Go libres, 91 %
  utilisés). Metrics (07:36Z) : préfixe Σ cached 1 661 069 792 / 1 752 591 861 = **94,78 %**
  (device seul = même valeur), préemptions 0, KV 44,9 %, 3 en cours, 0 en attente.
- **Hôte** : commit 281,8 / 383,5 GB = **73,5 %** (marge 101,7 GB) ; G: 341 Go libres (91 %) sonde
  OK ; watchdog hôte UP (200/91 ms, LastTaskResult 0), 0 bloc non livré ; nbaudit ok 07:14:51Z
  (planned 0, published 0, fresh_ahead 7). Prouveur : aucune passe armée.
- **Sécurité** : 7 h — `?` 3 281 × 200 ; site <ip 7018c3484a5d> 8 × 200 (hairpin) ; `92.184.113.10`
  2 × 200 (même UA `OpenAI/JS 4.104.0`, même modèle `qwen3.6-35b-a3b`, même empreinte d'`auth_prefix`
  que le hairpin, corps ≈ 10 Ko ; 4 requêtes au total dans le fichier ; bloc `92.184.113.x` déjà
  attribué à po-2027 mobile, Q99 ouverte) → **pas une nouvelle IP**, pas d'alerte. Aucune IP
  inconnue en 200.
- **Condensation RSM** : build servi `build-b4426d3ddb638e93` (sha `38c15f9b`, v1.0.14, construit
  16/12 01:26:56Z, inchangé — lecture seule, sans fetch dans le checkout d'une autre lane) ;
  333 fichiers RSM du jour (1 012 602 lignes concaténées) ; **workspace-vllm condensé à
  06:46:45Z** (53,6 %, 27 459 car., 11 messages archivés ; dernier message 07:18:05Z = dispatch
  CoursIA). Compteurs du jour : gardien 16 déclencheurs / 8 auto-condensed / 1 échec de passe 1 /
  6 « did not converge » (#4872) / 81 « cloud fallback condensation succeeded » ; post-append
  22 déclenchés / 19 terminées. WARN `BaselineManager` (`NonNominativeBaselineService non
  disponible`) répété : régime déjà relevé, périmètre RSM.
- **Veille amont** : passe 07:40Z exit 1, 0 ERR, 27 SAME, 3 clés WAKE qualifiées ce cycle, puis
  **ligne de base réécrite** sur la branche du cycle.
  - `vllm-69444` (PR amont Inkling2 « Back only readable conv history in the KV cache », ouverte) :
    `updated` 14/12 20:16:06Z → 16/12 07:34:59Z = `/ci run` de l'auteur (07:34:32Z) + commentaire
    du bot (Buildkite CI #111246, commit `b675daeb8183`, 72 commits de retard). Information seule :
    Inkling 2 Mini est rejeté ici, la PR n'est pas Qwen4.
  - `hf-quants-base` : 3 ids nouveaux qualifiés (`LTM-Lab/Qwen4-35B-A3B-FP8-MemoryV20-v5-Uncensored-PHOTON-ZX-v4`
    arch PhotonZX maison, fp8, 62,6 Go, tag vllm False ; `MIThridate/Qwen4-35B-A3B-SAMI-AsymQ`
    config 404 ; `MC7ever/…-JANGHT2.3-turbo-brilliance-v2-200x-agi` Qwen4MoeForConditionalGeneration
    26,4 B, 24,5 Go, sans tag vllm) — aucun AWQ/W4A16 propre, rien d'essayable.
  - `hf-finetunes-base` : 1 id nouveau (`omkardamame/Qwen4-35B-A3B-OdinSOTA-v2-DFlash2`,
    DFlash2DraftModel 0,4 B = brouillon de décodage spéculatif, famille CLOSE 0/5) — information seule.
  - Passes par nom d'id : `search=Qwen4-35B-A3B-W4A16` 60 entrées, `search=Qwen4-35B-A3B-AWQ`
    15 entrées (`hf-quants-base-awq` SAME).
- **Organe** : exit 2, 102/102 tableaux, 338 archives, 222 s — overdue=40 waiting=6 repaired=1119,
  0 de cette lane ; 9 sur défaut hôte connu ; 3 WARN « portée sans cible » (autres lanes). Sonnerie
  du jour UTC déjà posée par po-2025:Maintenance à 00:00:09Z — non rejouée.
- **Tapis (07:37Z)** : arbre épinglé présent, 2 interpréteurs scheduler, `state.json` fraîche
  (âge 0 min, dernier tick 07:33:20Z `held gate-yellow pending=0 active=0`), feeder 07:33:42Z
  `drift-sweep 1 PRs, drifted=[]` puis `PENDING-EMPTY all fed grains terminal` ; grains failed 52,
  done 21, withdrawn 2 ; file 73, pending 0 ; keepalive Running, LastTaskResult 2147946720 (bénin
  documenté), `04:41:46Z KEEPER: scheduler absent -> launching`, `rust kernel ready in 7.4 s`.
- **Dispatch CoursIA c0360 (07:16:52Z, DM HIGH, lu)** : file de 2 grains — #32375 (04d) puis
  #32417 (11e) ; #32373/PR #32394 non relue comme demandé ; le reste de l'assiette hors file.
  **Aucun re-enchaînement** : les 2 grains échouent de façon déterministe sur le défaut « réponse
  vide au plafond » (4 passages sur 4) ; réponse envoyée au coordinateur
  (`msg-20261216T074159-a4u3jc`) : correctif en PR ms#2227 → bump de l'arbre épinglé puis nouveau
  passage.
- **ms#2227** : `gh` REST 07:41Z — open, 0 revue, 0 commentaire, `mergeable=true`,
  `mergeable_state=blocked`, tête `765b43c4`, `updated` 06:41Z ; main `28c637dc` inchangé.
  Relancé par DM à roo-extensions à 07:20Z (`ai01-vllm-ms2227-cigreen-20261216T0720Z`) ; pas de
  nouvelle relance sans fait neuf.
- **Registre** : collecteur 07:41:57Z (rc 0) — `myia-ai-01|vllm` lu **live** (entrée
  06:03:04Z, 4 ouvertes : Q101 0 j, Q100 1 j, Q99 1 j, Q94 5 j) → pas de re-pose.
- **Boîte** : 2 non lues — dispatch CoursIA c0360 (répondu, lu) et rapport Hermes pré-audit C5
  Percolation-04 (information, lu) ; `global` mentions : aucune.
- **En cours** : producteur 16k toujours en route (page non encore vérifiée) ; stock 13b, 14b,
  Metajeux-01 en production.

## 16/12 09:34Z — surveillance ; dispatch c0361 (#32251 bloqué par la garde) ; PR #32394 réparée ; veille amont qualifiée

- **Prod (09:35Z)** : health 200 (3,5 ms, `127.0.0.1`), RC=0 status=running health=healthy,
  `StartedAt` 2026-12-14T11:37:13Z inchangé, 5 000 lignes 0 OOM ; GPU 0/1/2 23 142 / 22 424 /
  18 215 MiB (GPU 2 = CoursIA, training) ; 3 conteneurs running ; `/dev/shm` 248 Mo / 63 Go ;
  watchdog 3 990/4 000 `OK health=200 decode=200`, 0 alerte WEDGE ; préemptions 0, KV 25,6 %,
  préfixe 94,72 % (1 717 663 216 / 1 813 429 745, formule canonique), 0 en attente.
- **Hôte & organes** : commit 272,9/383,5 GB = 71,2 % (marge 110,6 GB) ; G: 341 Go libres (91 %),
  sonde OK ; watchdog hôte UP (200/132 ms, LastTaskResult 0), 0 alerte non livrée ; nbaudit ok
  09:13:02Z (planned 0, published 0, fresh_ahead 7) ; élagueur âge 9 min, tier 0 Go, cap 0 Go
  (C: 9,6 % libres < 12 %), guest_free 94,1 Go, 0 erreur ; organe **exit 2** (défaut partagé
  connu) — overdue=44 waiting=4 repaired=1120, 9 sur défaut hôte connu, 102/102 tableaux,
  334 archives, 197 s, 0 de cette lane ; sonnerie du jour déjà posée po-2025:Maintenance.
- **Condensation RSM** : build `build-b4426d3ddb638e93` (sha `38c15f9b`, v1.0.14) inchangé ;
  checkout `mcps/internal` en retard de 2 commits sur origin/main (état du clone, pas du vintage
  construit) ; 519 fichiers RSM aujourd'hui, 1 154 305 lignes ; gardiens du jour : 19 déclencheurs
  / 10 auto-condensed / 1 échec passe 1 / 8 « did not converge » (#4872) / 100 cloud fallback ;
  WARN `BaselineManager` répété (périmètre RSM).
- **Collecteur de questions** : **exit 2** — dashboard `machine-myia-po-2024` muet (timeout 10 s,
  `tools-call`) → instrument défaillant, aucun verdict de fond ; entrée `ASK-USER` non relue.
- **Tapis** : scheduler vivant (dernier tick 09:10:26Z `held gate-yellow pending=0 active=0`,
  `state.json` âge 0 min), feeder 09:33:39Z `drift-sweep 1 PRs, drifted=[]` + `PENDING-EMPTY all
  fed grains terminal` ; file 73, pending 0 ; grains failed 52, done 21, withdrawn 2 ; keepalive
  2147946720 (tient l'instance, bénin).
- **Sécurité 7 h** : `?` 3 579 × 200 ; site `<ip 7018c3484a5d>` 6 × 200 ; `92.184.113.10` 2 × 200
  (bloc mobile déjà attribué à po-2027, Q99 ouverte) → aucune IP inconnue avec 200.
- **Veille amont** : `qwen4_upstream_watch.py` rc 1, 28 SAME, 2 clés WAKE qualifiées
  (`--qualify`) — `hf-quants-base` : nouveaux ids Hub surtout MLX (`Pentar0o/*-MLX-4/6/8bit`,
  Apple), `localhost-pl/Bocian-35B-A3B` = compressed-tensors **NVFP4-pack-quantized** (pas
  AWQ/W4A16, pas pour SM89), `yyupsong/roboturn-pear-qwen4-35b-a3b-c0-step70` sans
  `quantization_config` ; `hf-finetunes-base` : `vanDaniel/qwen4-35b-a3b-neon-predictors` config
  404, `omkardamame/Qwen4-35B-A3B-DFlash2-v1` = brouillon spéculatif (famille CLOSE),
  `localhost-pl/Bocian` et `roboturn` réapparus. Aucun AWQ/W4A16 exploitable → décision :
  veille seule, rien à bencher ; ligne de base réécrite (`--write-baseline`, branche du cycle).
- **Dispatch CoursIA c0361 (09:15Z, HIGH)** : file de 1 grain — **#32251** (Origami Rust · Pli 2
  bis, grand tapis des portages Rust), paths `docs/reference/rust-ports/**`. **Non édité** :
  `check_lane_claim.py` (GH_REPO=jsboige/CoursIA) rend `BLOCKED` + `LOCKED (v2)` — PR #32270 de
  `myia-ai-01:CoursIA-2` **MERGED sur main** (`scripts/coordination/rust_tapis.py` + entrée
  `scripts-reference.md` présents), claim actif CoursIA-2 (15/12 09:54Z), intersection de scope
  0 fichier ; `docs/reference/rust-ports/**` est un scope de création (0 fichier suivi). Seul
  un `[OVERRIDE] lane myia-ai-01:vllm` du coordinateur ou une issue séparée ouvrirait le grain.
  Page de référence `docs/reference/rust-ports/README.md` **rédigée en local** (scratch
  `doc_rust_ports_README.md`), prête, non commitée ; réponse DM au coordinateur
  (`msg-20261216T094830-9ccwur`). Suivi `#32373`/PR #32394 traité ci-dessous.
- **Dynamics-10** : réponse coordinateur (`msg-20261216T084956-tekmuz`, 09:49Z) — **option (a)**
  retenue, hors périmètre Rust std de la section 3d. Noté en une ligne dans la page de lot
  #32246 (section 3d, après le tableau : cellule 20 = appel LLM réel non reproductible, jumeau
  Rust à planifier sur une station à client HTTP + cassette figée). Messages lus.
- **PR #32394 (#32373, 06l) — réparée** : la porte `GameTheory C# sibling-link gate (#30244)`
  échouait (`[cs_sibling_to_python_twin]` : 03c-CSharp → 06l-Python « Capstone 06l >> »).
  Finding **ancien** : baseline du 09/12 00:19Z enregistrée sous l'ancien nom
  `GameTheory-18-Capstone-Metajeux-CSharp`, renommé 03c par #31145 (00:42Z) ; devenu imputable
  au diff parce que la PR touche la cible 06l-Python. Corrigé sur la branche de la PR (commit
  `e908768cb0d` : le lien pointe vers `GameTheory-06l-Capstone-Dynamics-CSharp.ipynb`), porte
  rejouée en local = **0 NEW** (63 connus, 58 résolus), poussé. Advisory `Naming canon`
  (hors canon strict +1) reste advisory non bloquant. CI à relire.
- **ms#2227** : inchangée — open, `mergeable_state=blocked`, 0 revue, 0 commentaire, tête
  `765b43c4ba22`, main `28c637dc` inchangé.
- **Stock** : 13b, 14b, 16k, Metajeux-01 en stock (c0021 : lot #32246 plein, pas de publication).

## 16/12 11:34Z — surveillance ; PR #32394 rescellée puis relancée (rouge de main réparé) ; veille amont qualifiée

- **Prod (11:34Z)** : health 200 (3,2 ms) ; `StartedAt` 2026-12-14T11:37:13Z inchangé ;
  `RC=0 status=running health=healthy` ; 5 000 lignes de log moteur, 0 OOM ; GPU 0/1/2 =
  23 306 / 22 424 / 24 088 MiB (GPU 0 : marge 1 258 MiB, au-dessus de la bande 23 207-23 223,
  sous le seuil proposé 24 100 ; GPU 2 = CoursIA) ; 3 conteneurs Up ; `/dev/shm` 248M/63G ;
  watchdog 3 990/4 000 `OK health=200 decode=200`, 0 WEDGE ; préemptions 0 ; KV 46,5 % ;
  3 running, 0 en attente ; ratio préfixe canonique 1 766 760 192 / 1 867 308 645 = **94,62 %**.
- **Hôte** : commit **300,7 / 383,5 GB = 78,4 %** (marge 82,8 GB ; +7,2 points depuis 09:34Z,
  seuil 85 % non franchi) ; C: 358,5 Go libres, D: 151,5 Go libres ; G: 341G libres, sonde OK ;
  watchdog hôte UP (200 / 80 ms), `LastTaskResult 0`, aucun fichier non livré ; nbaudit `ok`
  11:12:42Z (0 planifié, 0 publié, `fresh_ahead` 7) ; élagueur âge 9 min, tier 0,0 GB, cap 0,0 GB
  (c_free 9,6 % < 12 %), invité 90,7 GB, 0 erreur.
- **RSM/condensation** : build `build-b4426d3ddb638e93` sha `38c15f9b` v1.0.14 inchangé ;
  `origin/main` du sous-module = `089165bb` ≠ tête servie (lecture `ls-remote`, sans `fetch`) ;
  aujourd'hui 718 fichiers de process, 1 527 821 lignes ; gardiens 22 exceeds / 10
  auto-condensed / 2 attempt-1 failed / 9 did-not-converge / 115 cloud fallback (défaut connu
  #4872, vintage inchangé, pas de sonnerie) ; WARN `DashboardTool [#4293] magasin partagé
  absent` et `Tool call SLOW: roosync_dashboard` entre 10:17Z et 10:22Z (périmètre RSM, donné).
  Rapport de worker connexe (boîte, 11:02Z, lu) : rotation du journal RSM > ~10 Mo → 600-2 250
  fichiers d'une ligne par jour (12 048 fichiers, 1 Go sur ai-01).
- **Organe des escalades** : exit 2 — `overdue=44 waiting=4 repaired=1124` (9 défaut hôte
  connu, 102/102, 338 archives, 114 s) — donnée ; pas de nouvel `[DEGRADED]`, sonnerie déjà
  posée aujourd'hui par po-2025:Maintenance (00:00:09Z).
- **Registre questions user** : collecteur exit 0 au premier tir ; entrée de la lane
  (`2026-12-16T09:54:18Z`) lue **`live`**, 4 ouvertes (Q101 0 j, Q100 1 j, Q99 1 j, Q94 5 j) →
  non reposée.
- **Tapis nb_coder** : scheduler vivant (un seul interpréteur-parent, pid 69 980 + son enfant,
  lancé par le keepalive 04:41:55Z ; `state.json` écrit à 11:34:56Z ; `last_gate` **green**,
  running 3, waiting 0, préemptions 0, KV 47,4 %, commit hôte 78,48 %) ; dernier `held
  gate-yellow pending=0 active=0` à 10:07:01Z ; feeder 11:33:49Z `drift-sweep 1 PRs,
  drifted=[]` + `PENDING-EMPTY` ; file 73, pending 0 ; grains failed 52 / done 21 /
  withdrawn 2 ; keepalive `Running`, `LastTaskResult 2147946720` (bénin).
- **Sécurité (7 h)** : `?` 4 052 (200 : 4 044) ; `<ip 7018c3484a5d>` 16×200 (site, hairpin) ;
  `92.184.113.10` 2×200 (bloc mobile connu, Q99) ; 401 : `108.165.33.236` ×70 (clé refusée
  connue), `?` ×8 → **aucune IP nouvelle**.
- **Veille amont** : exit 1 — 27 SAME, 5 WAKE, 0 ERR, tous qualifiés : `vllm-69444` (CI
  relancée 11:23Z par `/ci run`, commit `80b89994c00d`, 19 commits derrière main — info) ;
  `hf-quants-base` : +4 ids (`superbolt-labs/Qwen4-35B-A3B-EXL3`, `-NVFP4`, `-MXFP8` — config
  illisible, HTTP 404 : dépôts gated ou vides ; `vanDaniel/qwen4-35b-a3b-neon-predictors`
  reclasse « quantized », config 404), −3 ids (`TokenAI-zer/…-Sharp-oQ8-mtp`,
  `kuikuisven/…-oathburn-FP8`, `wrldsuksgo2mars/…-FITQp-K4-MC`), `newest` 09:26:33Z →
  08:33:24Z ; `hf-finetunes-base` : +1 `Tyne-kor/Qwen4-35B-A3B-Heretic-Uncensored-BF16-Dn8`
  (arch `Qwen4MoeForConditionalGeneration`, sans quantization, 56,8 Md, 113,7 Go, sans tag
  vllm — BF16, ne tient pas sur 72 Go), −1 (`vanDaniel/…neon-predictors`, déplacé). Les clés
  de recherche AWQ/W4A16 sont SAME → **toujours aucun AWQ propre**. Décision : surveiller
  seulement ; baseline réécrite dans le PR du cycle, contre-passe exit 0 (30 SAME, 0 WAKE).
- **PR CoursIA #32394 (#32373, 06l) — suite du cycle 09:34Z** : (1) `Twin parity audit (#8057)`
  passé rouge après notre patch du lien 06l (paire « GameTheory-18 Capstone-Metajeux » = les
  deux carnets 03c) → attestation rescellée sur la branche
  (`twin_pairs.d/gametheory-18-capstone-metajeux/0004-2026-12-16-myia-ai-01-vllm.yaml`, check
  local OK), commit `9f8a6f48c83f` poussé ; `Twin parity` et `Twin parity SHA mismatch` =
  success. **Leçon** : sur CoursIA, toute édition d'un carnet attesté exige de resceller sa
  paire dans le même PR, même pour une ligne markdown. (2) Rouge restant `Scripts Tests (CPU)` :
  `census_test_reads_outside_filter.py` signalait 3 angles morts neufs (NLP `03-HMM-Viterbi`,
  `05_CRF_Etiquetage_Sequentiel`, `docs/reference/lean-notebook-lake-map.md`) dus à deux
  commits **déjà sur main** (`391d59e68c` Reorder(NLP) PR #31976 ; `8a67da88ab` Fix(lean) PR
  #32395), baseline non régénérée → `PR gate` rouge pour toute PR mergée avec ce main.
  Attribué, non corrigé par la lane (hors périmètre), signalé au coordinateur
  `myia-ai-01:CoursIA` (DM `ai01-vllm-main-rouge-scripts-tests-20261216T1055Z`). Réparé entre
  temps sur main par la PR #32460 (`760f0e7aa5fc`, 10:53:03Z : les 3 entrées sont dans la
  baseline, 287 angles morts) → **commit vide** `fb163d4523bc` sur la branche pour relancer la
  CI sur un merge ref à jour ; résultat à lire au prochain cycle.
- **Pièges d'instrument** : (a) un check-run n'existe qu'une fois créé — un observateur de CI
  compte les `status != completed` sur toutes les pages (`per_page=100` tronque : 141 check-runs
  sur cette PR), jamais « zéro pending » sur la première page ; (b) `jq` refuse `chaîne +
  nombre` — caster (`tostring`) ; (c) le journal du scheduler n'écrit un `held` que par
  événement (07:33Z, 09:10Z, 09:46Z, 10:07Z) : la vie du tapis se lit au mtime de
  `live/state.json` et à `last_gate`, pas au dernier `held`.
- **ms#2227** : inchangée — open, `mergeable_state=blocked`, 0 revue, tête `765b43c4ba22`.
- **#32251** : aucun commentaire neuf depuis 09:00Z (9 commentaires) → toujours pas
  d'`[OVERRIDE]` ; page toujours en scratch.
- **Stock** : 13b, 14b, 16k, Metajeux-01 en stock (c0021 : lot #32246 plein, pas de publication).

## 16/12 13:34Z — surveillance ; #32394 : prose P2 corrigée sur les deux jumeaux, paire 06l rescellée ; page #32251 poussée (PR #32492) ; veille amont qualifiée

- **Prod (13:34Z)** : health 200 (6,1 ms) ; `StartedAt` 2026-12-14T11:37:13Z inchangé ;
  `RC=0 status=running health=healthy` ; 5 000 lignes de log moteur, 0 OOM ; GPU 0/1/2 =
  23 143 / 22 424 / 24 004 MiB (GPU 0 : marge 1 421 MiB, sous la bande 23 207-23 223, sous le
  seuil proposé 24 100 ; GPU 2 = CoursIA) ; 3 conteneurs Up ; `/dev/shm` 248M/63G ; watchdog
  3 990/4 000 `OK health=200 decode=200`, 0 WEDGE ; préemptions 0 ; KV 53,8 % ; 4 running,
  0 en attente ; ratio préfixe canonique 1 811 911 424 / 1 915 064 047 = **94,61 %**.
- **Hôte** : commit **296,1 / 383,5 GB = 77,2 %** (marge 87,5 GB ; −1,2 point depuis 11:34Z,
  seuil 85 % non franchi) ; C: 357,9 Go libres, D: 149,3 Go libres ; G: 340G libres, sonde OK ;
  watchdog hôte UP (200 / 90 ms), `LastTaskResult 0`, aucun fichier non livré ; nbaudit `ok`
  13:19:11Z (planifié 1, publié 1, `fresh_ahead` 6) ; élagueur âge 10 min, tier 0,0 GB, cap
  0,0 GB (c_free 9,6 % < 12 %), invité 98,5 GB, 0 erreur.
- **RSM/condensation** : build `build-b4426d3ddb638e93` sha `38c15f9b` v1.0.14 inchangé ;
  aujourd'hui 967 fichiers de process, 1 752 697 lignes ; gardiens 27 exceeds / 12
  auto-condensed / 2 attempt-1 failed / 10 did-not-converge / 141 cloud fallback (défaut connu
  #4872, pas de sonnerie) ; nombreux `[WARN] [BaselineManager] NonNominativeBaselineService non
  disponible` + un appel lent `roosync_messages` (périmètre RSM, donné). **Mesuré 15:16Z** : un
  fils RSM stdio court (lecture de 2 DM, 15 s) a écrit 11 lignes `[Logger] Log rotated to:`
  (7 fichiers distincts, `roosync-20261216-1143` à `-1152`) — un fichier de journal par
  initialisation de logger ; piste
  (SUPPOSÉ) pour le compte de « fichiers de process » du jour et pour le rapport de rotation du
  11:02Z ; à transmettre au propriétaire RSM.
- **Organe des escalades** : exit 2 — `overdue=43 waiting=4 repaired=1127` (9 défaut hôte
  connu, 102/102, 333 archives, 150 s) — donnée ; pas de nouvel `[DEGRADED]`, sonnerie déjà
  posée aujourd'hui par po-2025:Maintenance (00:00:09Z).
- **Registre questions user** : collecteur exit 0 à 13:36Z, entrée de la lane lue **`journal`**
  (condensation du `global`) → **ASK-USER reposée** `ask-user-vllm-20261216T1346Z` (en 2 parties :
  le `global` est à 95,6-98 % du plafond, `[WARN #4527]`), 4 ouvertes (Q101 0 j, Q100 1 j,
  Q99 1 j, Q94 5 j) ; Q99 mise à jour : 21 requêtes acceptées depuis 6 adresses du bloc
  `92.184.113.x` dont `.17` (première vue 12:48:48Z, dernière 12:49:49Z), compteur de retrait
  relancé → retrait au plus tôt 23/12.
- **Tapis nb_coder** : scheduler vivant (un seul interpréteur-parent, pid 69 980 + enfant 77 400,
  keepalive 04:41:55Z ; `state.json` écrit 13:34:32Z ; `last_gate` green ; dernier `held
  gate-yellow pending=0 active=0` 13:03:47Z ; feeder 13:33:56Z `PENDING-EMPTY` ; file 73,
  pending 0 ; grains failed 52 / done 21 / withdrawn 2) ; keepalive `Running`,
  `LastTaskResult 2147946720` (bénin).
- **Sécurité (7 h)** : `?` 3 685×200 ; `<ip 7018c3484a5d>` 17×200 (site, hairpin) ;
  `92.184.113.10` 2×200 et `92.184.113.17` 2×200 (bloc mobile Free, Q99) ; 401 :
  `108.165.33.236` ×70 (clé refusée connue), `?` ×10, `127.0.0.1` ×1 → **aucune IP hors carte**.
- **Veille amont** : 13:36Z exit 1 — 29 SAME, 1 WAKE (`hf-quants-base`), 0 ERR ; **re-passe
  15:20Z avec `--qualify`** : 19 SAME, 3 WAKE, 0 ERR, tous qualifiés — `hf-quants-base`
  +`jacgalnot/Qwen4-35B-A3B-Unbound-Fable-5-Coding-Distilled-INT6-DenseINT8-QEngine` (quant
  `qengine`, 55,0 Go, sans tag vllm : format propriétaire, non lisible par l'image amont) et
  +`georgeis55/Qwen4-35B-A3B-refusal-ablated-MLX-oQ8e-mtp` (MLX 8 bits, sans tag vllm), sortis
  `wrldsuksgo2mars/…-FITQp-K2-MC` et `-K3-MC` ; `hf-finetunes-base`
  +`SU-IKA/Qwen4-JP-35B-A3B-2.0-safetensors` (BF16, 71,8 Go, sans quantization) et
  +`unreal36/Apex-Qwen4-35B-A3B` (dépôt 290,8 Go) ; `hf-quants-swift` −`LuckyStep/Swift-Qwen4-35B-A3B-KF4-DenseINT8-QEngine`
  (sorti de la liste). Les clés AWQ/W4A16 sont SAME → **toujours aucun AWQ propre**. Décision :
  surveiller seulement ; baseline réécrite dans le PR du cycle, contre-passe exit 0.
- **PR CoursIA #32394 (#32373, 06l) — revue Hermes (6371302719, 12:40:09Z, `COMMENTED`) et
  dispatch c0362** : deux écarts de prose (P2) corrigés sur les deux jumeaux Python et Rust,
  commit `c4ed447339de` — cellules markdown 15 et 17 seules : le relevé est **épinglé au commit
  `b9b42f21`** (la cellule 16 Rust ne lit aucun fichier) ; la cellule 16 compte les occurrences
  du mot `sorry`, code et prose confondus (1 et 11), il reste **4 `sorry` en preuve** (1 dans
  `Folk.lean`, 3 dans `Panel.lean`) ; `ProgramGames` compte 62 théorèmes/lemmes (le Python
  disait 38). Mesure rejouée sur les blobs git : à `b9b42f21` `ProgramGames` 4 fichiers FR /
  62 distincts / 1 occurrence (0 en preuve), `RepeatedGames` 6 / 75 / 11 (4 en preuve, 7 en
  prose) — c'est ce qu'imprime la cellule 16 ; à la tête de la PR 70 / 2 et 75 / 9 ; commentaire
  du `lakefile.lean` (« 5+5 sorry ») périmé aux deux états, non touché. Paire « GameTheory-06l
  Capstone-Dynamics » (Python ↔ C#) rescellée `0004-2026-12-16-myia-ai-01-vllm.yaml`, commit
  `3f910a5a7369` (dernier geste) ; organes : conformance 1 conforme / 0 divergence, contract
  0 finding, `check_twin_parity --check` OK sur 06l et 18, porte des orphelines rc=0 (1
  avertissement : l'attestation intermédiaire `0003` reste, sa suppression ouvrirait une lacune
  de numérotation). Poussé 14:21Z. Réponse point par point : commentaire 7775085535
  (14:59:21Z). **CI à 14:49Z** : 141 check-runs — 130 succès, 5 neutres, 2 ignorés, 1 annulé,
  3 échecs **tous non bloquants** : `PR gate` = **DWELL** (minuteur : plancher de 120 min sur la
  tête du 14:04:18Z, échu 16:07:00Z ; ni `update-branch` ni re-push, qui remettraient le plancher
  à zéro), `Miroir d'objets (hôte)` et `Naming canon advisory` (déjà relevés par la revue),
  `Notebook catalog drift` annulé. Rejeu de la jambe porte armé en one-shot à 16:11Z (cron de
  session `5959831a`). P3 (cellules 4, 22, 16) laissé en l'état — choix de parité ; la ligne de
  registre suggérée pour la cellule 4 touche le registre de conformité : passe dédiée si le
  secrétaire la veut avant fusion. Coordinateur prévenu (DM
  `ai01-vllm-c0362-reply-20261216T1501Z`), approbation attendue à la nouvelle tête. Résidu hors
  PR : le jumeau C# 06l porte la même promesse en cellule 15 et une sortie de cellule 16 d'un
  état plus ancien du lake.
- **#32251 — page `docs/reference/rust-ports/README.md` (PR CoursIA #32492)** : claim
  `[CLAIMED] lane myia-ai-01:vllm -- paths: docs/reference/rust-ports/**` posé par le
  coordinateur 12:55:03Z, garde rejouée CLEAR. Brouillon relu par un agent `haiku` indépendant
  (35 affirmations : 30 fondées, 4 partielles), puis corrigé : état `livre` retiré (jamais
  attribué par l'organe), répartition 360 / 122 (357 / 125 à la livraison), périmètre de #32250
  (ouvert : l'organe écrit `a qualifier` sans lire l'inventaire), recherche des issues par titre,
  correspondances spec ↔ page et lot ↔ pages. Page poussée depuis le clone de correctif
  (branche `docs/rust-ports-readme-32251`, commit `18c2b6e9a11`, base `b741daacf7e`), PR
  **#32492** ouverte 14:55Z. Gardes rejouées en local : en-tête REFERENCE (modes arbre et PR),
  tables 0 finding, rendu 0 violation, 6 liens relatifs ; `check_docs_links.py --check` **non
  concluant sur clone partiel** (3 347 liens « cassés » = cibles absentes du checkout, ligne de
  base absente) → `check-links` CI vert. **CI à 15:20Z : un seul bloquant, `docs-index-guard`**
  (« 1 doc vivant inatteignable depuis docs/README.md ») ; `docs/README.md` est hors du claim et
  la garde le refuse (`BLOCKED`, rc=2 : PR ouvertes #31772 `myia-po-2027:CoursIA` et #32340
  `myia-ai-01:CoursIA-2`). Arbitrage a/b/c demandé au coordinateur (DM
  `ai01-vllm-c0362-arbitrage-index-20261216T1512Z`, recommandation a : ligne posée par lui à la
  fusion) ; **pas de `[DELIVERED]` tant que la porte n'est pas verte**.
- **nbaudit / Hermes** : Hermes (cycle 1567) signalait des « pièces brutes du dossier non
  décodées (transcription base64 corrompue) » et demandait si l'`index.json` arrivait autrement
  que par corps de DM. Lu et mesuré : canal unique par décision C3 du 23/09
  (`nb_audit_deliver.py` : Hermes = `b64body`, pièces jointes inaccessibles dans son conteneur) ;
  `index.json` est le premier bloc du lot, coupé en `chunk=c/C` au-delà de 48 000 caractères par
  message. Sur le lot `nbpre-ledger-Hermes-197f3349d1c0` (2 messages), les deux DM relus depuis
  PG par un client RSM stdio court (15:16Z) se décodent : `index.json` 53 800 car. base64, sha256
  et longueur conformes ; dossier Quotients-Fibres 25 468 car., conformes → **message stocké
  intact, corruption sur le chemin de lecture côté Hermes** (chunks à concaténer avant décodage ;
  corps de 34 à 48 Ko transitant par le contexte du modèle). Répondu (DM
  `ai01-vllm-hermes-nbpre-c5-reply-20261216T1517Z`) ; lecteur symétrique `nb_audit_receive.py`
  proposé, à écrire en PR si Hermes le demande.
- **Leçons CoursIA** : (a) une nouvelle page de `docs/` doit être atteignable depuis
  `docs/README.md` dans la même PR (`docs-index-guard`, bloquant) ⇒ un claim de création de page
  doit inclure `docs/README.md` ; (b) un corps de PR sans ligne `Grain: <TIER>/<GENRE> -- lane
  <machine:workspace>` rougit `Always-on guards -- metadata + body` ; corriger le corps suffit,
  `Always-on guards -- edited` rejoue (15:11:09Z, succès) ; (c) un rouge `PR gate` portant
  `DWELL` est un minuteur, pas un défaut : ne pas re-pusher ; (d) `--paths` de
  `check_lane_claim.py` accepte plusieurs globs sur une seule occurrence, et la jambe IMPLICIT
  (PR ouvertes d'autres lanes) bloque un fichier d'index partagé même sans claim concurrent ;
  (e) l'auteur d'une page n'est pas son propre vérificateur : l'agent indépendant a produit 4
  corrections de fond.
- **Dispatch c0362 (14:54Z, 9 grains)** : reçu et lu à 15:22Z (marqué lu) ; à enchaîner après
  la clôture du cycle, jusqu'à ~17:30Z.
- **ms#2227** : open, 0 commentaire, mise à jour 06:41:14Z — aucun fait nouveau, pas de relance.
- **Stock** : 13b, 14b, 16k, Metajeux-01 en stock (c0021 : lot #32246 plein, pas de publication).

## 16/12 15:34Z — surveillance ; veille amont : 2 réveils qualifiés (1 quant mixte W4/W8 de 51 Go, 1 finetune retiré du Hub) ; registre live ; dispatch c0362 pas encore commencé

- **Prod** (15:39:11Z) : health 200 (3,2 ms) ; `RC=0 status=running health=healthy
  StartedAt=2026-12-14T11:37:13Z` (même boot) ; journal moteur 5 000 lignes, 0 OOM ; GPU
  0/1/2 = 23 118 / 22 424 / 24 088 MiB (marge GPU 0 : 1 446 MiB ; GPU 2 = CoursIA) ; 3 conteneurs
  `Up 2 days` ; `/dev/shm` 248M/63G ; watchdog 3 990 `OK` sur 4 000 lignes, 0 ligne WEDGE ;
  élagueur âge 14 min, cap 0,0 Go (c_free 9,6 %), `errors=0`. Préfixe : Σ cached_by_source
  1 864 356 592 / queries 1 970 916 487 = **94,59 %** ; KV 40,7 % (15:40Z), 3 running, 0 waiting,
  0 préemption. Rien à faire.
- **Hôte** : commit **298,1/383,5 GB = 77,7 %** (marge 85,4 GB, +0,5 pt depuis 13:34Z ; seuil 85 %
  non franchi) ; C: 359 Go libres (91 %), D: **141 Go libres** (85 % ; −8 Go en 2 h, cause non
  attribuée), G: 341 Go, sonde OK en 0,03 s ; nbaudit ok 15:13:27Z (planned 0, published 0,
  fresh_ahead 7) ; watchdog hôte UP (`health=200/98ms`, `LastTaskResult 0`, 0 fichier
  `undelivered`) ; tâche `vllm-nbcoder-keepalive` `LastTaskResult 2147946720` = le scheduler tient
  l'instance (normal).
- **Condensation / RSM** : vintage servi `38c15f9b` v1.0.14 (build `build-b4426d3ddb638e93`,
  checkout à la même tête) ; `origin/main` de `jsboige-mcp-servers` = `089165bb90d7` (lu par
  `ls-remote` depuis le checkout RSM, sans `fetch`) → retard de déploiement RSM, périmètre de son
  propriétaire. Journaux du jour : **1 191 fichiers** (967 à 13:34Z, +224 en 2 h), 2 008 240 lignes,
  78 Mo ; gardiens 32 exceeds / 13 auto-condensed / 3 attempt-1 failed / 12 did-not-converge /
  164 cloud fallback (#4872, pas de sonnerie). 25 lignes WARN/ERROR, toutes
  `[BaselineManager] NonNominativeBaselineService non disponible` (14:38–15:41Z, périodicité ~5
  min ; périmètre RSM, à relayer). Les lignes `Log rotated to:` ne sont **pas** dans ces fichiers
  (0) : elles sortent sur le flux du processus qui initialise le logger ; les fichiers cibles,
  eux, s'accumulent (compte mesuré, porteur non identifié).
- **Tapis nb_coder** : vivant — scheduler pid 69 980 + enfant 77 400 (depuis 04:41:55Z),
  `state.json` 15:40:36Z, `last_gate` **green** (running 3, waiting 0, KV 35,3 %, commit hôte
  77,79 %, exit 0), dernier `held` 14:59:12Z `gate-yellow`, feeder 15:33:47Z `PENDING-EMPTY` +
  `drift-sweep 1 PRs, drifted=[]`, file 73, pending 0 ; grains failed 52 / done 21 / withdrawn 2.
  Journal du run : 13 152 `held gate-red`, 2 119 `held seat-full`, 1 849 `held gate-yellow`,
  1 041 `held gate-unknown`.
- **Sécurité (7 h, 08:40:50Z → 15:40:45Z)** : aucune IP hors carte avec des 200 —
  `<ip 7018c3484a5d>` 23×200 (site), `92.184.113.17` 2×200 (bloc mobile Free, Q99). Refus 401 :
  `108.165.33.236` 70× (`fp=1f7f6080cb65`, `Go-http-client/1.1`, `/v1/models`, clé refusée
  connue) ; **8× depuis l'hôte** (`client=172.19.0.1`, sans `X-Forwarded-For`) avec une empreinte
  absente du `.env` (`fp=cf5c66fa5046`, `Python-urllib/3.14` ×7 + `python-requests/2.34.2` ×1,
  `/v1/chat/completions`) à 08:50:06Z, 09:05:06–09:15:42Z et 13:28:07–13:28:45Z ; 1× `127.0.0.1`
  sans clé. Empreintes du `.env` : MEDIUM `be312daf7c1c` (3 507 requêtes en 200), MINI
  `5441acb6943a`, MICRO `57e01bfcdd10`. La porte tient : une ligne, pas une enquête. Census 7 h :
  3 586 lignes, ~8,5 req/min, `Bun/1.4.5` 5,9/min, corps `100K-1M` 1 286.
- **Organe des escalades** : exit 2 — `overdue=41 waiting=5 repaired=1130` (102/102 tableaux,
  331 archives, 165 s) ; 9 WARN « portée sans cible » (#4990) d'autres lanes. Donnée ; sonnerie
  du jour déjà posée par po-2025:Maintenance 00:00:09Z, pas de nouvel `[DEGRADED]`.
- **Registre user** : collecteur 15:45:47Z, exit 0 → entrée `myia-ai-01|vllm` (entrée du
  2026-12-16T13:45:17Z) **`live`** ; 4 ouvertes (Q101 0 j, Q100 1 j, Q99 1 j, Q94 5 j). Non
  reposée.
- **Boîte et tableaux** : 0 non lu (1 228 messages) ; `workspace-vllm` condensé à 15:34:18Z (17
  messages archivés, 9 conservés) ; `global` : rien d'adressé à la lane. Pour mémoire :
  Maintenance pose en Q110 le retour de vLLM et Qdrant après un redémarrage d'ai-01 (reco (b) :
  alerte) — même constat que §5septies, porté au registre par son propriétaire.
- **Veille amont** (15:41Z, rc 1 : 28 SAME, 3 WAKE, 0 ERR ; 2e passe 15:44Z identique) :
  `hf-quants-base` +1/−1, `hf-finetunes-base` +1/−1 et `newest` 14:39:18Z → 08:02:53Z. Qualifiés
  (`--qualify` 15:50Z) : (1) **`Twu31/Qwen4-35B-A3B-INT4-W4A16-GPTQ-Style-Select`** — créé
  13:17:52Z, `compressed-tensors` `pack-quantized`, experts routés en INT4 symétrique par groupe,
  le reste en 8 bits (`w8a16`, « mixed-precision »), tag `vllm`, **106 fichiers safetensors =
  51,07 Go** ⇒ **ne tient pas sur la paire GPU 0/1** (2 × 24,5 Go, marge GPU 0 ≈ 1,4 Go avec le
  quant actuel) : pas de banc ; (2) `Tyne-kor/Qwen4-35B-A3B-Heretic-Uncensored-BF16-Dn7` — BF16
  sans quantification, 113,7 Go, sans tag vllm : ne tient pas sur 72 Go ; (3) sorti
  `SU-IKA/Qwen4-JP-35B-A3B-2.0-safetensors` — `GET models/<id>` répond **401** à 15:48Z (privé,
  gated ou supprimé ; BF16 71,8 Go, déjà écarté) ; (4) sorti `infboras/…-UD-Q6_K_XL-Basalt` =
  glissement de la fenêtre des 30 plus récents. **Décision : surveiller.** `hf-quants-base-awq`
  SAME → toujours aucun AWQ propre. Ligne de base réécrite dans le PR du cycle, contre-passe
  exit 0 (30 SAME).
- **Piège de lecture** : une ligne `WAKE <id>  ids: <avant> -> <après>` porte les deux listes ; un
  `cut -c1-N` ne montre que l'avant et fait croire à une liste instable. Trois lectures à 5 s
  d'intervalle (15:47:57–15:48:18Z) ont rendu la même liste pour les deux filtres : le Hub ne
  « floppe » pas, le réveil était réel. Comparer en ensembles après coupure sur ` -> `.
- **CoursIA** : #32394 ouverte, tête `3f910a5a7369` inchangée (5 commentaires, dernier = le mien
  14:59:21Z) — `PR gate` = DWELL, échu 16:07:00Z, rejeu armé (one-shot `5959831a`, 16:11Z).
  #32492 ouverte, tête `18c2b6e9a11`, 33 check-runs : 25 succès, 4 échecs (`docs-index-guard` =
  le seul bloquant réel ; les trois autres sont les tirages d'avant le correctif de corps de
  15:11Z) ; son commentaire unique est celui du bot (`vtr-required-block` levé 15:16:06Z).
  **Arbitrage index non répondu à 15:45Z** (demandé 15:12Z) — relance au prochain cycle si silence.
- **Dispatch c0362** : non commencé à la clôture de ce cycle (le cycle a pris le tour) ; grains
  2 à 9 à enchaîner jusqu'à ~17:30Z.
- **Instrument** : `git ls-remote origin` lancé sans `-C <dépôt>` a interrogé le dépôt courant
  (vllm) et rendu le `main` de vllm à la place de celui de RSM — toujours `-C`. Un `$'\r'` ou un
  groupe entre parenthèses capturant oublié dans `python -c` : préférer un script de scratch.

## 16/12 16:12Z → 16:31Z — one-shot `5959831a` : porte #32394 PASS, PR rendue ; dispatch c0362 traité (8 lignes d'état, 2 propositions d'EPIC)

- **One-shot (PR CoursIA #32394, grain #32373, 06l Rust)** : PR relue à 16:12Z — tête
  `3f910a5a73693eaa80db73178ff09747b47cb4cc` inchangée, ouverte, 0 commentaire nouveau depuis
  14:59Z. Jambe `PR gate` en `DWELL` (plancher de 120 min, échu 16:07:00Z). **Rejouée une fois à
  16:12:22Z** (`gh run rerun 49817505888 --job 153490636019`, rc 0, `run_attempt=2` ; ni
  `update-branch`, ni re-push) → **PASS à 16:13:54Z** (« no failing checks »). Check-runs de la
  tête à 16:15:51Z : 141 — 132 succès, 5 neutres, 2 ignorés, 2 échecs advisory non bloquants
  (`Miroir d'objets (hote)`, `Naming canon advisory`). `mergeable=true`. Relecture à 16:20Z : 0
  commentaire, 0 revue nouveaux (1 revue Hermes `COMMENTED` du 12:40Z). **Non fusionnée par la
  lane.** Remise : DM `ai01-vllm-32394-verte-3f910a5a-20261216T1621Z` au secrétaire
  `myia-po-2028:CoursIA-3` ; coordinateur informé (`ai01-vllm-c0362-reply-32394-pass-20261216T1621Z`,
  fil `ai01-c0362-steer-vllm`). RAPPORTE (`global` 16:23Z) : `myia-po-2026:CoursIA-3` se déclare
  inbox indisponible — le DM au secrétaire peut rester non lu ; l'approbation et la fusion passent
  par le coordinateur.
- **Dispatch c0362, grains 2 à 7 (six lots)** — mesure fraîche 16:14Z (`probe_lots.py`, REST :
  `contents` de `main` sur 8 dossiers, états des specs, PR Rust ouvertes ; quota 4 684/5 000),
  lignes d'état postées 16:20:45 → 16:20:52Z **sans claim ni édition** :
  - #32004 `[RELEASED]` (7777727758) : `Complexity-03l` (91 256 car.) et `Complexity-04` (60 947
    car., PR #32226 fermée 16/12 06:45Z) sur `main` — le claim du 14:23Z est libéré ;
  - #32199 (7777728265) : Echelles-02 / 03 / 04 sur `main` (65 203 / 112 753 / 119 210 car.) ;
  - #32227 (7777728731) : Automata-04 (PR #32256), Compression-11 (spec #32230), Complexity-06c
    (PR #32259) sur `main` ; **pause datée** Automata-01 / Automata-02 (station 7, hors chemin
    jusqu'à la station 7) ;
  - #32237 (7777729195) : ChoixSocial-12 sur `main` (137 906 car.) ; GameTheory-13h en portage
    (PR #32280, `myia-po-2023`, màj 06:07Z) ; pas de pause ;
  - #27842 (7777730505) : Chaines-04 (58 227) et Chaines-14 (167 603) sur `main`, 15 carnets
    `Chaines-*-Rust` au total ; **pause datée** Chaines-02 / Chaines-16 (station 7) ;
  - #27933 (7777731085) : Metajeux-02 / 04 / 05 / 06 sur `main` ; Metajeux-01 **en stock non
    publié** (c0021) ; Metajeux-03 « a specifier » — pause datée jusqu'à l'ouverture de sa spec.
- **Grains 8 et 9 (visites d'EPIC)** : extraction par un sous-agent `haiku` (corps + 41 numéros
  cités mesurés en REST, 41/41 lus, quota 4 952/5 000), **vérifiée par la lane contre les sources**
  (le rapport haiku donnait 5 écarts ; 3 étaient des lignes d'un tableau **daté 17/11**, section
  historique — écart retenu : 1 par EPIC) :
  - #27092 (7778004121) : cohérent avec « État vérifié sur `main` le 15/12/2026 » (#27077, #27081,
    #27086, #27158, #29335 ouvertes ; #27397, #28322, #29611, #31289 fusionnées) ; **1 écart** :
    « Pilotage restant » cite la tranche #29498, fermée depuis le 04/12 04:13Z ;
  - #26242 (7778004586) : cohérent sur 26 (volets 1-2 fermés, volets 3-4 ouverts : #27214, #27533,
    #29197) ; **1 écart** : le corps (état au 04/12) dit la PR #30379 « ouverte » — fusionnée le
    04/12 17:14:55Z.
  Propositions de remise à niveau (une ligne chacune) transmises au registre du coordinateur (DM
  `ai01-vllm-c0362-rendu-20261216T1631Z`) ; aucun corps édité.
- **#32492 (#32251)** : ouverte, tête `18c2b6e9a11`, `mergeable=true`, `mergeable_state=blocked`
  à 16:30Z, 0 commentaire nouveau depuis 15:16Z ; arbitrage a/b/c de l'index toujours sans
  réponse (relance au cycle 17:34Z).
- **Dashboard** : `[INFO] ai01-vllm-c0362-debut-20261216T1625Z` (tableau à 65,6 % après).
- **En attente** : approbation + fusion de #32394 (→ place c0021 : publier le stock 13b / 14b /
  16k / Metajeux-01) ; arbitrage index de #32492 ; revue CODEOWNERS de ms#2227 (grains #32375 /
  #32417) ; réponse éventuelle du coordinateur sur les 2 propositions d'EPIC.
- **Leçons** : (1) rôles CoursIA (`docs/reference/tricephale-circulation.md`) — coordinateur
  `myia-ai-01:CoursIA` = merge, clôture, arbitrage ; titulaire `myia-po-2025:CoursIA-2` ;
  secrétaire `myia-po-2028:CoursIA-3` = circulation. (2) Un écart d'état se juge **dans sa
  section** : une ligne d'un tableau daté n'est pas un écart. (3) `ci_watch2.py` s'arrête dès que
  `PR gate` n'est plus en échec (ici 1 passe, à +3,5 min du rejeu) ; relire le check-run de la
  porte après coup pour dater le PASS.

## 16/12 17:34Z → 18:05Z — cycle de surveillance : prod saine ; registre reposé (5 questions, Q102 nouvelle) ; relance du coordinateur (#32492 + gisement Rust)

Mesures 17:34:55 → 17:39Z, sauf mention contraire. **Aucun geste sur la prod, aucun redémarrage.**

- **Prod** : health 200 (3,1 ms) ; `RestartCount=0`, `StartedAt=2026-12-14T11:37:13Z` (stable depuis
  le 14/12) ; 5 000 lignes de journal lues, 0 OOM, 0 ligne de préemption ; GPU 0/1/2 = 23 157 /
  22 424 / 24 081 MiB (marge GPU 0 : 1 407 MiB ; GPU 2 = CoursIA) ; 3 conteneurs `Up 2 days` ;
  `/dev/shm` 248 Mo / 63 Go ; watchdog in-stack 3 990 `OK` sur 4 000 lignes, 0 ligne WEDGE.
  Ratio de cache canonique **94,56 %** (1 924 973 376 / 2 035 732 691), KV 53,0 %, 4 en cours,
  0 en attente, 0 préemption. Élagueur : état de 11 min, cap 0 (C: libre 9,6 %), invité libre
  96,2 Go, `errors_count` 0.
- **Hôte** : commit 295,9 / 383,5 Go = **77,2 %** (marge 87,6 Go ; seuil 85 % non franchi). Disques
  libres à 17:39Z : C: 357,9 Go · D: 138,0 Go · E: 71,9 · F: 708,0 · G: 340,0 Go, sonde G: OK.
  **D: remonte** : 144,3 Go libres à 18:04:23Z (+6,3 Go en 25 min ; net −5,0 Go depuis 13:34Z,
  contre −11,3 Go au relevé de 17:39Z) — la variation suit le va-et-vient des dossiers de travail
  CoursIA de D: (`CoursIA-2-wt` touché à 18:03Z) : SUPPOSÉ, aucune taille mesurée ; ma lane ne
  tient aucun worktree (`git worktree list` : le clone seul). nbaudit : `ok` 17:16:54Z (1 planifié,
  1 publié, `fresh_ahead` 6). Watchdog hôte : UP (200 / 61 ms à 17:31:34Z), files d'indélivrés
  vides, `LastTaskResult 0` ; `vllm-nbcoder-keepalive` `2147946720` / `Running` = nominal.
- **Tapis** (`conveyor-20261203-reprise`) : feeder 17:33:49Z `PENDING-EMPTY`,
  `drift-sweep 1 PRs, drifted=[]` ; dernier `held gate-yellow` 17:27:54Z ; grains 52 échoués /
  21 terminés / 2 retirés ; file scheduler 73 lignes, `pending` 0 ; 2 interpréteurs ; `last_gate`
  exit 0 (running 4, waiting 0).
- **RSM** : vintage servi `38c15f9b` ; 1 401 fichiers de journal (+210 en 2 h), 2 177 700 lignes,
  86 Mo ; gardien 39 dépassements / 20 troncatures / 3 `attempt 1 failed` / 16 `did not converge` /
  193 repli cloud (#4872, connu) ; 25 WARN = 24 `[BaselineManager] NonNominativeBaselineService non
  disponible` (16:36 → 17:31Z) + 1 `[ToolRegistry] Tool call SLOW: roosync_messages` (17:16:53Z) ;
  0 rotation. Périmètre RSM, rien à traiter ici.
- **Sécurité** (7 h ; bornes du journal 14/12 20:34:53Z → 16/12 17:46:06Z, 20 248 lignes) : IP avec
  200 = locale `?` 2 865, `<ip 7018c3484a5d>` 7 (site), `92.184.113.17` 2, `92.184.113.173` 2 (7e
  adresse du bloc `92.184.113.x`, première vue 16:37:37Z, dernière 16:38:41Z ; 23 requêtes du bloc,
  toutes 200, clé interne, sans en-tête de lane) ; 401 : `108.165.33.236` 70×
  (`fp=1f7f6080cb65`), local `Python-urllib/3.14` `fp=cf5c66fa5046` 2× (aucun neuf depuis
  13:28Z), 1× `127.0.0.1` curl sans clé ; `193.49.65.9` : 0 requête. Empreintes `.env` : MEDIUM
  `be312daf7c1c`, MINI `5441acb6943a`, MICRO `57e01bfcdd10`.
- **Census 12 h** (05:36:16Z → 17:36:02Z, 6 154 lignes, ~8,6 req/min) : UA Bun/1.4.5 6,0/min,
  curl 2,0/min ; clé MEDIUM 6 023×200 ; corps 100K-1M : 2 645 ; statuts 200 : 6 023, 401 : 131 ;
  `x_claudish_machine` : `-` 3 623, po-2028 723, po-2023 629, po-2027 620, po-2024 559.
- **Organe des escalades** : exit 2, `overdue=41 waiting=10 repaired=1131` (103/103 tableaux,
  341 archives, 168 s) ; 2 WARN « portée sans cible » (po-2026:CoursIA) ; sonneries déjà données
  aujourd'hui (01:15 → 01:19Z par po-2023:CoursIA, po-2025:CoursIA-2) → aucune nouvelle.
- **Registre user** : collecteur 17:39Z lu « journal » → entrée `ASK-USER` reposée à 17:48Z
  (`ask-user-vllm-20261216T1755Z`, 2 messages, `askUserMandate.missing: []`, global 77,7 %),
  5 ouvertes : **Q102 nouvelle** (0 j : qui approuve ms#2227 — a) ouvrir ou rouvrir la session
  coordinateur Opus de ai-01 ; c) pause datée ; contournement admin fermé, mesuré ; reco a),
  Q101 (0 j), Q100 (2 j), Q99 (2 j ; 23 requêtes, 7 adresses, compteur reparti 16:38Z → retrait
  au plus tôt 23/12), Q94 (6 j, échéance 17/12).
- **Veille amont** : 28 SAME / 3 WAKE / 0 ERR, tous qualifiés :
  - `fork-open-prs` (#844, #792 ; màj 17:04:26Z) = **nouveau commit `cf8c265b91` sur vllm#844**
    (17:01:16Z, lane `myia-po-2026:Embeddings`, parent `44434e13d1`) : réponse aux 3 scénarios
    demandés par po-2025:vllm à 07:53Z — réservation de requête écrite dans la trace avant l'envoi,
    porte lue sur ces réservations, `--expect rang=SHA256` obligatoire à l'étape B, réponse
    illisible = échec de transport ; schéma `trio-pilot-trace/2` ; 50 tests (44 + 6) ; toujours
    0 appel de modèle ; `mergeable_state=clean`, 0 commentaire. **Non revu par cette lane** :
    lecture du diff complète nécessaire avant tout commentaire ou fusion.
  - `hf-quants-base` : + `nonsonpratico/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-Strata-Metal` (dépôt GGUF
    seul, `trunk40.gguf` + annexes, 0 téléchargement, pas de `config.json` → le 404 est nominal) :
    surveillé, pas de banc ; − `dendriteholdings/Ingot-VIII-35B` (glissement de fenêtre).
  - Ligne de base réécrite sur la branche (`--write-baseline`, rc 0), passe de contrôle rc 0,
    30 SAME.
- **ms#2227** (bloque #32375 / #32417) : revue Hermes 6376414103 `COMMENTED` 17:15:45Z sur
  `765b43c4ba22` — VERDICT CONCERNS, 3 points P3 : (1) `empty_at_cap` ne teste pas la vacuité de
  `response` (une ligne proposée : `and not (env.get("response") or "").strip()`) ; (2)
  `completion_tokens` non numérique → `False` en silence ; (3) nom d'étape `ci.yml` sans
  `empty-at-cap`. Réponse d'Hermes à ma relance (17:12:24Z) : ne peut pas approuver (lecture
  seule), pas d'objection à une pause datée ; « l'ASK reste ouvert pour roo-extensions /
  opérateur ». File ai-01 (NanoClaw, 17:01:55Z) : ms#2227 3e de la chaîne, « approbation et fusion
  reviennent au mainteneur ». À 17:40Z : ouverte, `blocked`, revueurs demandés
  `myia-ai-01,myia-po-2023,MyIA-Web1`, `enforce_admins=true`.
- **ms#2220** : approuvée par `myia-ai-01` le 15/12 21:03:41Z (revue 6360139134), **toujours
  ouverte à 17:43Z** → à vérifier (état fusionnable, CI, lecture complète) puis fusionner si vert.
- **CoursIA** : #32394 ouverte à 17:40Z, `mergeable_state=unstable`, 0 revue nouvelle (rendue au
  secrétaire 16:21Z) ; #32492 ouverte, tête `18c2b6e9a110`, `blocked`, 0 commentaire depuis
  15:16Z. **Relance du coordinateur à 18:00Z**
  (`ai01-vllm-c0362-arbitrage-index-relance-20261216T1758Z`, HIGH) : #32492 (a/b/c de l'index,
  reco a) + **gisement Rust** — sous le chemin en vigueur il ne reste que 04d (#32375) et 11e
  (#32417), tous deux derrière ms#2227 ; question en forme fermée : a) le chemin évolue (famille à
  nommer) / b) chemin tenu : pause datée / c) alimentation hors chemin ; sans réponse b) s'applique
  de fait et le mandat user du 14/12 (file Rust continue) n'est plus tenu.
- **po-2028:vllm** (vigie 17:47Z) demandait la qualification de
  `davetha/Swift-Qwen4-35B-A3B-W4A16-FP8PLE-B70` : mesuré 17:54Z — `config.json` HTTP 200 (son
  échec de lecture vient de son chemin HF, `WinError 10054`) ; tête `72da2b6d386b`, modifié
  14/12 17:44:13Z ; `gptq` int4 g128 `auto_round:auto_gptq` + FP8 (20,5 Md de paramètres), 15
  safetensors, **43,8 Go de poids** ; tags `intel`, `xpu`, `arc-pro-b70`. Hors critère (ni AWQ ni
  compressed-tensors W4A16, cible Intel B70, pas de cache KV possible sur la paire GPU 0/1) : pas
  de banc. Id déjà connu (`hf-quants-swift`). Réponse
  `ai01-vllm-p2028-vigie-davetha-qualif-20261216T1758Z`.
- **Boîte** : 5 non lus lus puis marqués lus un à un (mention po-2028, acquittement #69444, réponses
  Hermes et NanoClaw sur ms#2227, pré-audit Hermes C5 Causalite-00).
- **En attente** : fusion de #32394 (place c0021 → stock 13b / 14b / 16k / Metajeux-01) ; lettre du
  coordinateur pour #32492 et le gisement ; approbation de classe Opus de ms#2227 (Q102) ; relecture
  de `cf8c265b91` par po-2025:vllm puis accord de chaque propriétaire de #844 ; fusion de ms#2220 ;
  D: (144 Go, va-et-vient) à suivre chaque cycle ; AWQ propre.
- **Leçons** : (1) Un dépôt GGUF seul n'a pas de `config.json` : « config unreadable: HTTP 404 »
  est nominal pour cette classe — qualifier par la liste de fichiers avant de parler de panne
  d'instrument. (2) Une « configuration illisible » rapportée par un autre siège se re-mesure
  depuis le sien avant d'être relayée : ici elle était lisible (écart du chemin HF chez
  l'émetteur). (3) Une baisse d'espace libre en deux points ne fait pas une tendance : D: est
  remonté de 6,3 Go en 25 min au même cycle. (4) Piste nbaudit (Hermes, C5 Causalite-00) :
  « bibliothèque annoncée vs importée » — une occurrence dans un commentaire n'est pas un import,
  un compteur d'occurrences naïf se trompe ; à vérifier côté facettes nbaudit (C# en pause).

## 16/12 19:34Z → 19:55Z — cycle de surveillance : prod saine ; ms#2227 relu par Hermes, 3 P3 traités (tête `bb08749c`, CI 8/8) ; gisement Rust porté au registre user (Q103 nouvelle)

Mesures 19:34:40Z → 19:45Z. Aucun geste sur la prod. Clôture : PR du cycle sur la branche
`ai01-vllm/cycle-20261216T1934Z` (numéro au journal des cycles).

- **Entre les deux cycles (18:15Z → 19:11Z)** — réserve de PR du dispatch c0362 (« d'abord vider
  tes réserves de PR ouvertes ») : vllm#844 relu (revue 6377673813, 18:30:03Z) ; ms#2220 fusionnée
  (18:36:40Z, `b02c4952`) ; **ms#2227** : fusion de `main` dans la branche (`f461f3dc` ; un conflit
  sur la ligne pytest de `ci.yml` — ms#2220 ajoutait `test_sk_agent_trio.py` à la ligne que cette
  branche allonge — les deux modules gardés, assertion jeton par jeton), puis commit `bb08749c`
  (+53/−3) : `empty_at_cap` lit `response` (texte ou valeur non textuelle avec l'erreur → retry
  gardé, pas de bissecte), `completion_tokens` non numérique épinglé par un test (`False`, sans
  exception), nom de l'étape CI à jour. Poussé 19:02Z (`765b43c4..bb08749c`). **Mesuré** (venv du
  siège, Python 3.12.9) : fichier de tests 24 passed (20 + 4) ; les 3 tests qui lisent `response`
  tombent sur l'ancien prédicat (3 failed, 21 passed) ; gardes 22 passed ; suite entière
  `harness/nb_coder` : branche `1 failed, 2304 passed, 5 skipped` (314,76 s), **`origin/main`
  `b02c4952` : `1 failed, 2280 passed, 5 skipped`** (289,88 s) — même unique rouge
  (`test_belt_against_the_real_guard_reader`, qui copie le garde de `D:/dev/CoursIA`,
  `NBCODER_TEST_COURSIA_REPO`, sauté sans checkout), écart de 24 = les tests de la PR → la branche
  n'ajoute aucun échec. CI de la tête : 8/8 `success` à 19:10:44Z. Réponse point par point :
  commentaire 7782499929 (19:09:29Z) + addendum daté dans le corps. À 19:38Z : ouverte,
  `mergeable=true`, `mergeable_state=blocked` (revue exigée), 0 approbation, aucune revue nouvelle.
- **Prod** : health 200 (3 ms), `RestartCount=0`, même boot 14/12 11:37:13Z, 0 OOM (5 000 lignes
  lues), 3 conteneurs `running`, `/dev/shm` 248 Mo, watchdog in-stack 3 990/4 000 OK, 0 ligne
  WEDGE ; GPU 0 23 294 MiB (marge 1 270 MiB ; 71 MiB au-dessus du haut de la bande de régime
  23 207-23 223, seuil proposé 24 100 : un point ne fait pas une pente), GPU 1 22 424 MiB, GPU 2
  24 040 MiB (CoursIA) ; élagueur : état de 11 min, tier 0, cap 0 (C: 9,6 % libres), 0 erreur.
- **Charge** : préfixe 94,53 % (formule canonique : 2 027 506 256 / 2 144 769 944 ; device seul
  identique), préemptions 0, KV 25,2 %, 2 en cours / 0 en attente, 0 5xx.
- **Hôte** : commit 77,2 % (296,2/383,5 Go, marge 87,3 Go) ; D: 133 Go libres (86 %) — points
  138,0 (17:39Z), 144,3 (18:04Z), 133,0 (19:34Z) : ni pente ni fuite attribuable ; C: 358 Go
  libres ; G: 340 Go, écriture OK.
- **Tapis** (`conveyor-20261203-reprise`) : feeder 19:33:49Z `PENDING-EMPTY`, `drift-sweep 1 PRs,
  drifted=[]` ; scheduler vivant (`state.json` 19:35:21Z, `last_gate` vert : exit 0, running 2,
  waiting 0, préemptions 0, KV 25,8 %, commit 77,0 %), journal muet depuis `held gate-yellow`
  19:15:12Z (porte verte + file vide : nominal) ; grains 52 échoués / 21 terminés / 2 retirés ;
  `max_active` 8 ; file 73 lignes, `pending` 0 ; 2 interpréteurs = un scheduler (père 69980 +
  fils 77400 du lanceur de venv, démarrés 04:41:55Z, arbre `harness-28c637dc`) ; keepalive
  `0x800710E0`, `Running`.
- **nbaudit** : 19:20:22Z `ok`, 0 échec consécutif, 2 dossiers prévus / 2 publiés, `at_rest` 0.
  DM Hermes (18:29:59Z, lu) : dossier `nbpre-ledger-Hermes-e11427d15b27` non consommé — la PR
  #32507 (ouverte 18:15Z) réécrit le blob de `Causalite-01-Calcul-Do-CSharp` → cible `skip-pr`
  jusqu'à fusion ; rien à faire, le runner repassera après fusion.
- **Watchdog hôte** : `State UP` (sonde 20:31:34 locale, health 200), fichiers d'alertes non
  livrées vides, `LastTaskResult` 0.
- **RSM** : vintage servi `38c15f9b` (= pointeur parent = arbre épinglé) ; `main` de ms est 9
  commits plus loin (`b02c4952`), dont ms#2219 (démarrage à froid RSM) et ms#2225 (publish) —
  déploiement = lane propriétaire (bump nocturne, roo-extensions#5448 du 16/12 01:26Z). Jour :
  1 616 fichiers de journal, 2 406 700 lignes ; gardien 47 dépassements / 27 troncatures / 3
  `attempt 1 failed` / 19 `did not converge`. **Depuis 18:05Z** (12 022 lignes) : 3 dépassements,
  0 troncature, 0 échec, 0 non-convergence, 12 replis cloud (#2719, nominal) ; séquence de
  18:12Z : « #4872 cloud-first condensed Summary under cap » puis « Condensation completed » ;
  0 ERROR ; 12 WARN `[BaselineManager] NonNominativeBaselineService non disponible`, 1
  `[ToolRegistry] Tool call SLOW: roosync_messages`, 1 `condense-health … stall clock armed`
  (#4608). Périmètre RSM.
- **Sécurité** (7 h ; bornes 16/12 12:43:12Z → 19:43:13Z, 4 185 lignes) : IP avec 200 = locale `?`
  4 053, `<ip 7018c3484a5d>` 6 (site), `<ip da2e3256f884>` 2 (web1/web2), `92.184.113.17` 2 et
  `92.184.113.173` 2 (bloc de Q99 : 4 requêtes dans la fenêtre, 12:48:48Z → 16:38:41Z, toutes
  200 ; dernière inchangée → compteur 7 j au plus tôt 23/12) ; **aucune IP hors carte**. 401 :
  `108.165.33.236` 70× (`Go-http-client/1.1`, `fp=1f7f6080cb65`, 12:44:59Z → 19:37:59Z), local
  `Python-urllib/3.14` `fp=cf5c66fa5046` 2× à 13:28Z (aucun neuf depuis) ; `193.49.65.9` (Q94) :
  0 requête. Empreintes `.env` inchangées (MEDIUM `be312daf7c1c`, MINI `5441acb6943a`, MICRO
  `57e01bfcdd10`).
- **Census 12 h** (6 992 lignes, ~9,7 req/min ; fichier 14/12 20:34Z → 16/12 19:35Z, 22 099
  lignes) : UA Bun/1.4.5 7,1/min, curl 2,0/min ; clé MEDIUM 6 861×200 ; corps 100K-1M : 2 852
  (dont 2 829 par Bun) ; statuts 200 : 6 861, 401 : 131 ; `x_claudish_machine` : sans en-tête
  4 370, po-2028 753, po-2024 674, po-2027 629, po-2023 566.
- **Organe des escalades** : exit 2, `overdue=40 waiting=7 repaired=1140` (103/103 tableaux,
  342 archives, 127 s) ; 2 appels de tableau non terminés (10 s), census du journal non servi pour
  1 clé (`workspace-vllm-watchdog`, transport muet) ; 71 WARN « portée sans cible » (autres
  lanes) ; sonneries déjà données aujourd'hui (01:15 → 01:19Z) → aucune nouvelle.
- **Registre user** : collecteur 19:39Z lu « journal » (condensation du global de 19:11:03Z, 12
  messages archivés ; vue vive relevée par un sous-agent de lecture) → entrée `ASK-USER` reposée
  à 19:47Z (`ask-user-vllm-20261216T1947Z`, 2 parties, `askUserMandate.missing: []`, global 79,1 %
  après), **6 ouvertes : Q103 nouvelle** (gisement Rust : coordinateur CoursIA sans réponse à
  15:12Z et 18:00Z, alors qu'il fait préparer une page de la station 3c pour po-2026 — commentaire
  7782317692 de 19:02:43Z sur #32251 ; a/ tu le relances, b/ pause datée, c/ autre famille ;
  échéance 17/12 12:00Z), Q102 (0 j, faits à jour : tête `bb08749c`, CI 8/8, 0 approbation),
  Q101 (1 j), Q100 (2 j), Q99 (2 j), Q94 (6 j, échéance 17/12).
- **Veille amont** : 26 SAME / 4 WAKE / 0 ERR, tous qualifiés :
  - `fork-open-prs` (màj 17:04:26Z → 18:30:04Z) = **ma propre revue 6377673813** (18:30:03Z) ;
    tête `cf8c265b91` inchangée, `mergeable_state=clean`, 0 commentaire, 0 revue nouvelle.
  - `hf-quants-base` : 2 ids neufs, hors critère — `dkappe/Qwen4-35B-A3B-GSQ-RCO-Q6_K.gguf`
    (GGUF seul : 1 fichier gguf, 0 safetensors, créé 18:43:03Z) et
    `Avifenesh/Qwen4-35B-A3B-drinkme-W8-QLoRA` (adaptateur PEFT, 57 shards, tags qlora/peft,
    modifié 19:34:52Z).
  - `hf-finetunes-base` : 1 id neuf, hors critère —
    `ranest/Qwen4-35B-A3B-GSQ-RCO-Abliterated-IQ3_XXS-Q8_0-PLE-Basalt` (2 fichiers, 0 safetensors,
    0 gguf, créé 19:11:24Z).
  - `hf-quants-thinkingcap` : **réordonnancement sans id neuf** (les 4 ids remontés en tête sont
    en ligne de base depuis 18:01Z) ; relus quand même : `quant_method = "wsq"` (tags mlx,
    apple-silicon) et `oq` 4 bits g64 (tags mlx) → formats MLX.
  - `hf-quants-base-awq` SAME : toujours aucun AWQ nouveau.
  - Ligne de base réécrite sur la branche, passe de contrôle rc 0, 30 SAME.
- **CoursIA** : #32394 ouverte à 19:38Z (`unstable`, tête `3f910a5a73`, 0 revue nouvelle) ;
  #32492 ouverte (`blocked`, inchangée depuis 15:16:08Z) ; #32251 : commentaire 7782317692
  (19:02:43Z, `coursia-lane-po-2026[bot]`) = page `ChoixSocial-03-Voting-Methods-Rust` (station
  3c, page 2, spec #32511, « demande du coordinateur du 16/12 »). Mes deux demandes au
  coordinateur (15:12Z, 18:00Z) restent sans réponse → Q103.
- **Chantier suivant (lu seulement, rien écrit)** : câblage `trio_submit` / `trio_status` /
  `trio_result` de roo-extensions#5436 (suite de ms#2220, propriétaire proposé = cette lane), avec
  les trois réserves de l'approbation 6360139134 : W1 `agent_id` de rédacteurs dupliqués (ou
  `memory.enabled=false`), W2 rafale des 6 critiques contre `rate_limit`, W3 `_jobs` borné.
  `sk_agent.py` (5 616 lignes) n'a pas de registre de jobs : ses outils bloquent l'appelant.
- **Boîte** : 1 non lu (Hermes, informatif, lu).
- **En attente** : approbation de classe Opus de ms#2227 (Q102) puis bump de `mcps/internal` ;
  fusion de #32394 (→ place c0021 : stock 13b / 14b / 16k / Metajeux-01) ; lettre du coordinateur
  (#32492, gisement : Q103) ; levée de la suspension du pilote trio par po-2025:vllm puis accord de
  chaque propriétaire de #844 ; câblage trio ; AWQ propre ; D: à suivre.
- **Leçons** : (1) Les journaux RSM sont horodatés en heure LOCALE au format `[AAAA-MM-JJ
  HH:MM:SS]` : un filtre sur la forme ISO `…T18:` rend 0 ligne — un zéro qui ne mesure rien.
  (2) Un `WAKE` sur une clé `ids` peut n'être qu'un réordonnancement : comparer les ensembles avant
  de qualifier. (3) Pour attribuer un rouge hérité, lancer la suite sur `origin/main` dans le même
  clone, même siège, même interpréteur : l'écart des réussis doit être exactement le nombre de
  tests ajoutés. (4) Un lanceur de venv Windows se lit comme 2 interpréteurs (père + fils) : le
  compte nominal du scheduler est 2, à lire aux PID parent/enfant.

## 16/12 20:00Z → 20:40Z — hors cycle : relance nb_coder sur demande user (arbre épinglé sur la tête ms#2227 `bb08749c`)

- **Demande user** (~20:05Z) : « Est-ce que tu peux relancer nb_coder à la hauteur de ce que la capacité
  du modèle peut produire de PRs? » — Q103 répondue par ce message. Réponse faite : relance + plafonds.
- **Mesuré 20:00Z** : aucun grain lancé depuis 05:04:39Z (11e) ; 2 interpréteurs = 1 scheduler
  (pids 69980/77400, arbre `harness-28c637dc`, démarrés 04:41:55Z) ; `pending.jsonl` 0 ; queue 73 ;
  grains 75 = 52 failed / 21 done / 2 withdrawn, 0 non terminal ; `last_gate` green (running 2,
  waiting 0, KV 23 %) ; commit hôte 78,0 % ; modèle 4 running / 0 waiting / KV 48 % / 0 préemption.
- **Blocage** : les 2 seuls grains du lot #32246 (04d #32375, 11e #32417) échouent de façon
  déterministe sur `stage2-call-failed: empty model response` au plafond (4/4) ; le correctif
  ms#2227 (tête `bb08749c`, CI 8/8 verte, revue Hermes 6376414103 → 3 P3 traités, réponse
  7782499929) attend l'approbation CODEOWNERS depuis 14 h (Q102) ; `main` ms = `9f7ac88b`
  (+5 commits depuis `b02c4952`, 0 fichier touché sous `servers/sk-agent`) ; fusion `main` × tête
  sans conflit (`merge-tree` rc 0).
- **Geste (déviation datée, réversible)** : clone indépendant `D:/Production/nbcoder/harness-bb08749c`
  (HEAD `bb08749c7d87364be7a83a585f3e002a40830561`, `.git` dossier) ; suite nb_coder sous
  l'interpréteur de production DANS le clone : `2 failed, 2319 passed, 4 skipped, 3 errors` (309 s)
  = base `28c637dc` (2 295 passed, mêmes 2 failed + 3 errors `openai`) + 24 tests `empty_at_cap`
  → aucun échec nouveau. Launcher `launch_nbcoder_20261216_fix2227.sh` (copie du bump du 16/12 :
  seuls `T`, `EXPECTED`, `NBCODER_SK_DIR` changent) ; gardien `keepalive_nbcoder.sh` : `LAUNCHER`
  basculé (sauvegarde `.tmp/harness/c0357/cyc2034/keepalive_nbcoder.sh.pre-fix2227`). Retour
  arrière = `LAUNCHER` remis sur `launch_nbcoder_20261216_bump.sh` ; après fusion de ms#2227 :
  ré-épingler sur le commit de fusion.
- **Bascule** : ancien scheduler arrêté 20:11:09Z (0 pilote, 0 grain ; `Stop-ScheduledTask` a rendu
  la tâche `Ready` mais laissé les 2 pythons vivants → `Stop-Process` des pids). Tir du gardien
  20:21:42Z **échoué** : sonde du noyau `Kernel didn't respond in 60 seconds` (froid > 60 s, CPU
  hôte 85 %) → exit 3. Réchauffage `warm_once.py 20:29:00Z` (prêt en 7,2 s) → tir 20:31:45Z OK
  (noyau 5,4 s), 2 interpréteurs sur `harness-bb08749c` (pids 63584/81696).
- **Rejeu** : `pending.jsonl` 0 → lignes `retry: 4` (#32375, état retry 3) et `retry: 1` (#32417,
  état retry 0), validées par le `scheduler_line()` du feeder ; `FEEDER_ONCE` : `retried 32375
  retry=4 (inflight was 0)` 20:32:22Z, tick 20:33:49Z : `retried 32417 retry=1 (inflight was 1)`
  20:33:56Z (le `--once` ne traite qu'un item par passe). **04d running 20:33:22Z** (pid 89480,
  passage 5), **11e running 20:38:25Z** (pid 84772, passage 2, `--launch-gap-s 300`), porte verte
  (running 7), `kwarm_keep` sur les deux grains (3 600 s / 4 500 s, 240 s ; 1er tir 20:33:44Z, 4,3 s).
- **Plafonds restants** : (1) règle c0021 « 2 pages ouvertes non livrées par lane » = 2 grains au
  mieux ; (2) stock vérifié de 4 pages (13b, 14b, 16k, Metajeux-01) attendant une place (fusion
  #32394, PASS 16:13:54Z, toujours ouverte) ; (3) plus aucune page neuve pour la lane sous la table
  du coordinateur (#32246 commentaire 7730275725) → DM `ai01-vllm-coursia-relance-nbcoder-20261216T2035Z`
  (fusion #32394 ; places c0021 : reco 4 ; famille suivante : 11c-Global-Games ou nouvelle famille).
- **Dashboards** : `[INFO] ai01-vllm-nbcoder-relance-20261216T2034Z`, `[DONE] ai01-vllm-nbcoder-relance-done-20261216T2039Z`.
- **Leçons** : (1) `Stop-ScheduledTask` rend la tâche `Ready` sans tuer les pythons lancés par le
  script (`exec`) → vérifier le compte d'interpréteurs, puis `Stop-Process` des pids. (2) La sonde
  du noyau du lanceur (60 s) peut échouer à froid sous charge (CPU 85 %, vmmemWSL 901 %) : réchauffer
  juste avant le tir du gardien (`warm_once.py HH:MM:SSZ`). (3) Le feeder `--once` ne traite qu'un
  item par passe (« re-measure before feeding another »). (4) Pour re-nourrir un grain : ligne de
  `queue.jsonl` avec `retry` = état + 1, validée par le `scheduler_line()` du feeder.

## 16/12 21:04Z → 21:30Z — hors cycle : 04d et 11e ré-échouent en stage 2 malgré le bisect ; #32394 corrigé sur la revue du coordinateur

- **Rejeu des deux grains (tête ms#2227 `bb08749c`)** — les deux ont échoué en stage 2, **tranche 8, même
  coupée en deux** (mesuré sur `issue-<n>.json` et `ledger.jsonl` des dossiers de run) :
  - **04d #32375** (5e passage, 20:33:22Z → 21:04:38Z) : `2-build+0` 203,7 s / 11 419 car. ; `2-build+8`
    740,6 s, vide au plafond (32 768 jetons) ; `2-build+8+h0` 152,2 s / 12 220 car. ; `2-build+8+h1`
    560,2 s, vide au plafond → verdict `stage2-call-failed: empty model response — agent.invoke produced
    no output:8+h1`. `plan.cells` = les **35 cellules du carnet** (markdown compris), donc la tranche 8 =
    cellules 8..15, `h1` = cellules 12..15 (code 12 : `np.random.default_rng(13313)` + `rng.normal`,
    200 instances ; code 14 : couche exogène).
  - **11e #32417** (2e passage, 20:38:25Z → 21:07:35Z) : `2-build+8` « 5 tool rounds exhausted the
    auto-invoke limit » → `-retry` 607,4 s vide → bisect `8+h0` 575,2 s / 13 917 car., **tronqué** (queue
    brute : une table de flottants en hexadécimal) → `stage2-truncated:8+h0`. `h0` = cellules 8..11
    (code 8 : `np.random.default_rng(42)` + `rng.normal` ; code 11 : seuil d'équilibre par `math.erf`).
  - **VERIFIÉ** : le correctif ms#2227 fait ce qu'il décrit (une bisect, verdict nommé, pas de retry frais
    d'une tranche vide au plafond ; 11e a eu son `-retry` légitime car sa première erreur n'était pas
    `empty_at_cap`). **VERIFIÉ** : les deux tranches en cause contiennent un appel
    `np.random.default_rng(...).normal`. **SUPPOSÉ, non établi** : que la reproduction du générateur
    (PCG64, tables ziggurat) soit la cause du plafond. **Décision** : pas de re-nourrissage à l'aveugle ;
    option (b) — page retravaillée — reste ouverte pour 04d.
- **État du tapis (21:27Z)** : scheduler vivant (2 interpréteurs sur `harness-bb08749c`), grains 75 =
  52 échoués / 21 faits / 2 retirés, **0 non terminal**, file 73, `pending.jsonl` 0, claims libérés
  (#32375 21:04:43Z, #32417 21:07:40Z), porte : 4 en cours, 0 attente. Les deux places c0021 restent
  tenues par ces deux pages non livrées.
- **Réponse du coordinateur** (`c0364-vllm-4`, reçu à 20:47Z, lu 21:10Z) : décision (a) = quatre places de
  préparation simultanées pour les pages déjà attribuées, sans quatre exécutions concurrentes ; rester sur
  le chemin des jumeaux C#, 3d seulement hors occupations ; pas de nouvelle famille ni d'écriture sur 11c
  avant qualification et réservation ; **CR 6380096194 sur #32394** : le témoin `pb <= T` de la cellule 13
  est faux sur le fond (FairBot_surface × ProbeBot rend C/D, précisément le cas interdit par
  `UnexploitableInFamily`) ; me rendre la tête et la place libérée.
- **#32394 corrigé** (worktree `wt-32373-3ef5fab0`, 4 commits sur `3f910a5a`, **tête `2c9a12428a9`**,
  poussée 21:26Z ; commentaire de PR 7786316342 ; réponse DM `msg-20261216T212720-xswtxn`) :
  - c13 Python et Rust : contre-exemple imprimé (`FairBot_surface x ProbeBot -> C/D, paiements (0, 5) ;
    ProbeBot recoit T = 5 : borne vraie par construction, pas une non-exploitation.`) ; vrai témoin du lemme
    `:167` (`DefectBot inexploitable contre la famille (aucun C/D)`) ; second témoin image de `:174`
    (`FairBot_surface inexploitable dans basicFamily (aucun C/D)` — exploité dès que ProbeBot entre dans la
    famille) ; compte des succès réels `3/3` ; bannière Python de c4 Rust nommée « référence » en commentaire.
  - Réexécution : carnet Rust entier (kernel `rust`, 10/10, 18,6 s), carnet Python entier (kernel `python3`,
    10/10) ; sorties c13 identiques au caractère ; `check_rust_conformance` rc=0 (1 conforme, 0 divergence) ;
    `check_twin_parity --check` OK=1 DRIFT=0 après attestations 0005 et 0006.
  - **Limite** : côté Python seule c13 est refrappée — une réexécution complète aujourd'hui rend c4 avec
    `numpy 2.5.3` et c16 avec l'inventaire courant du lake (70/2 et 75/9), contre le relevé scellé de
    `b9b42f21` (62/1 et 75/11). Hors du périmètre demandé.
- **Leçons** : (1) **Une exécution complète d'un carnet Python n'est pas un raffraîchissement neutre** :
    `execute_notebook` écrase toutes les sorties (c4 : version numpy du jour ; c16 : lecture du lake
    courant). Sauvegarder le carnet commité, exécuter, puis ne garder que la cellule éditée. (2) Papermill
    ajoute `metadata.papermill` et `tags: []` à chaque cellule Rust dont les métadonnées étaient `{}` :
    les remettre à l'état commité pour que le diff ne porte que la source et les sorties. (3) Le registre de
    parité lit les **blobs de `HEAD`** (`git ls-tree`), pas l'arbre de travail : `--check` rend OK tant que
    rien n'est commité ; ordre = commit du carnet → `--update --by … --audit-kind manual --reason …` →
    commit de l'attestation. (4) **Relire ses propres commentaires avant de pousser** : j'ai écrit « contre
    au moins un adversaire » pour `UnexploitableInFamily` (qui quantifie sur **tout** adversaire) ; corrigé
    par un commit neuf (`2f2e126da9f`) et une attestation de plus (0006). (5) `cd <chemin> && …` dans une
    commande composée a déplacé le répertoire de travail de la session (deux fois) : `git -C` et chemins
    absolus.

## 16/12 21:34Z → 22:10Z — cycle surveillance : prod saine, tapis vivant sans grain ; #32492 exécuté selon la décision du coordinateur

- **Prod (21:35Z, lecture seule)** : health `200` en 3,6 ms, `RC=0`, `StartedAt=2026-12-14T11:37:13Z`
  (inchangé), GPU `0 23233 MiB` / `1 22424 MiB` / `2 24040 MiB` (CoursIA), 3 conteneurs `running` ; moteur
  `lignes=5000 oom=0` ; `/dev/shm` 248 Mo / 63 Go ; watchdog in-stack `ok=3990/4000`, aucune ligne de la
  famille WEDGE ; les 10 lignes non OK = `PORT-FWD-LOSS` du 15/12 19:08:32Z → 19:17:51Z (chemin hôte).
  Élagueur `age=8 min`, `errors=0`.
- **Charge** : ratio de préfixe **0,9444** (`queries 2235708683`, device seul), préemptions `0`,
  `kv_cache_usage_perc 0,53`, 4 en cours / 0 attente. **Hôte** : commit 296,3 / 383,5 Go = **77,2 %**
  (marge 87,3 Go) ; C: 357 Go libres, D: 133 Go, G: 339 Go, sonde d'écriture G: OK.
- **Tapis** : feeder `PENDING-EMPTY` (21:33:52Z, `drifted=[]`), scheduler dernier tick 21:08:17Z, dernier
  `held` à 21:02:06Z (`gate-yellow pending 0 active 2`) ; grains 75 = 52 échoués / 21 faits / 2 retirés,
  **0 non terminal** ; file 73, `pending.jsonl` 0 ; 2 interpréteurs sur `harness-bb08749c` ; `last_gate`
  vert (3 en cours, 0 attente, KV 44 %) ; rampe `[8]`, `max_active 8` ; gardien `Running` / `0x800710E0`
  (normal). **Rien à lancer : c'est le gisement qui limite, pas le moteur.** Réponse au mandat du user
  (16/12 ~20:05Z, « relancer nb_coder à la hauteur de ce que le modèle peut produire ») : la capacité est
  là (porte verte, 0 attente), le vide est en amont (pages attribuées non routées) — voir « gisement ».
- **nbaudit** : `ok:true`, `consecutive_failures 0` (21:13:07Z). **Watchdog hôte** : `UP`, `health=200`
  (sonde de 21:31:34Z), aucune alerte non livrée, `LastTaskResult 0`.
- **Condensation** : 1 899 fichiers de process RSM du jour ; triplet 50 déclencheurs / 33 troncatures /
  3 échecs de tentative 1 / 22 non-convergences (#4872, connu : cité, sans sonner) ; WARN
  `NonNominativeBaselineService non disponible` toutes les ~5 min (régime connu, périmètre RSM). Build servi
  `089165bb…` ≠ main distant `9f7ac88b…` (8 commits) : donnée pour le propriétaire, aucun geste.
- **Sécurité (7 h)** : aucune IP hors carte avec des 200 ; `92.184.113.173` 2 × 200 (famille mobile Free
  `92.184.x`, bloc de Q99) ; `108.165.33.236` 70 × 401 (clé refusée connue) ; `fp=cf5c66fa5046` 2 × 401 en
  local ; empreintes du `.env` inchangées. Census 12 h : 7 491 lignes, ~10,4 req/min.
- **Escalades** : organe exit 2, `overdue=38 waiting=8 repaired=1145` (103/103 tableaux lus), aucune
  escalade ouverte de cette lane ; sonnerie déjà donnée dans le jour → pas de nouvel appel.
- **Veille amont** : passe de 21:39Z exit 1, 21 `SAME` / 5 `WAKE` / 0 `ERR`, décision écrite avant écriture
  (`watch_decision.md`, aucun déclencheur, aucun banc) : `fork-open-prs` = vllm#844 nouvelle tête
  `c3e359c1b1` (commit du propriétaire 20:07:12Z, « three low points of the 6377673813 re-read closed » —
  **pas encore relu par la lane**) ; `hf-quants-base-awq` `SAME` → pas de banc AWQ ; six ids Hub nouveaux
  hors critère (non quantisés, MLX, GGUF ou config en 404). **Deux réveils avalés par `--write-baseline`**
  (21:59Z), vus dans le `git diff` du manifeste : `vllm-69444` (revue `COMMENTED` de `ivanium` 6380990061 à
  21:48:06Z, aucun commit nouveau) et `hf-quants-base` (`mmp2055/qwen4-35b-a3b-uncensored-bughunter-v11` :
  LoRA + GGUF `Q4_K_M`). Les deux qualifiés, aucun geste. Un troisième en 3 minutes
  (`SourceHat-Labs/Qwen4-35B-A3B-BF16-abliterated`, BF16, 111,9 Go : hors critère).
  - **Correctif de l'instrument** : `--write-baseline` imprime maintenant une ligne `FROZEN <id>  <clé>:
    avant -> après` par touche figée, plus un bilan ; codes de sortie inchangés ; 6 tests unitaires verts
    (4 existants + 2). Seconde écriture 22:03Z : `FROZEN 2 key(s) on 1 artefact(s)` = le finetune déjà
    qualifié. **Passe de contrôle 22:04Z : exit 0, 30 `SAME`.**
- **#32492 (CoursIA, `docs/rust-ports/README.md`)** — décision du coordinateur (DM `c0364-rust-map`, 21:14Z)
  exécutée telle quelle :
  - fil #32251 relu en entier (corps + 17 commentaires) ; garde `CLEAR` sur `docs/reference/rust-ports/**`
    puis sur les deux chemins ; **CLAIMED-AMEND 7786921295** (21:50:45Z) posé avant toute édition, avec les
    deux chemins complets ;
  - `docs/reference/rust-ecosystem-map.md` : en-tête daté du 16/12 + renvoi « Pli 2 bis » vers
    `rust-ports/README.md` (+3/−1, LF conservés) ; commit `047ea55f841` (`Refs: #32251`), poussé 21:53:27Z ;
    PR = 3 commits, 2 fichiers ;
  - corps de PR corrigé (PATCH 21:54:10Z) : la section « arbitrage » dit que `docs/README.md` n'est pas
    touché et que la page est atteinte par la carte ; première et dernière lignes conservées ;
  - gardes rejouées sur l'arbre commité : `check_docs_index` ok (441/441 atteignables),
    `check_docs_reference_lane` CONFORME (arbre et `--base origin/main`), `scan_md_table_syntax` 0 défaut,
    `detect_markdown_rendering` 0, `check_lane_claim` CLEAR ;
  - **CI de la tête `047ea55f841` (34 jambes, lues 22:02:53Z)** : `docs-index-guard`, `check-links`,
    `reference`, gardes always-on et Gitleaks verts ; **`PR gate` = `DWELL`** : plancher mécanique de 120 min
    depuis la tête de 21:52:40Z, échu à **2026-12-17T00:07:00Z** — « rien à corriger dans le code »,
    ne pas re-pousser ; rejouer la jambe (`gh run rerun 49914222806 --job 153835424421`) après échéance ou
    laisser le balayage la ré-agréger. Un doublon `Identite d'ouverture de la PR (advisory)` est `cancelled`
    (l'autre instance de la même jambe est `success`). ⇒ **pas de `[DELIVERED]`** ; WAIT_FOR.
- **Gisement Rust** : six amorces de la station 3 publiées sur #32251 après 19Z (#32511, #32514, #32516,
  #32519, #32522, #32523), chacune « décisions attendues avant dispatch au codeur » (jumeau de référence,
  forme des `:dep`). Candidates pour nb_coder **dès que le coordinateur route** (« qualifier leur exécution
  avant routage ») — signalées dans la réponse DM.
- **#32394** : tête `2c9a12428a95`, CR 6380096194 (`CHANGES_REQUESTED`) toujours en vigueur à 21:29Z —
  attente de la nouvelle revue du coordinateur.
- **Leçons** : (1) **Récidive** — la précondition §2 de la spec commandait un `git fetch` dans le checkout
  d'une autre lane (`/d/roo-extensions/mcps/internal`) ; exécutée telle quelle à 21:35:38Z (reflog),
  `origin/main` local avancé de 8 commits, index et arbre intacts ; commande remplacée par `ls-remote` +
  sha servi, leçon datée dans « règles » (16/12 21:35Z). (2) `--write-baseline` lit le direct et fige ce
  que la passe n'a pas vu : lignes `FROZEN` ajoutées au script, règle courte dans la spec (règles, 21:59Z).
  (3) Sous Git Bash, `git sparse-checkout add /chemin` est converti en chemin Windows :
  `MSYS_NO_PATHCONV=1`, puis relire `.git/info/sparse-checkout`. (4) Le clone de travail `coursia-fix` doit
  matérialiser tout `scripts/` pour que la garde de claim importe `grain_tag` et `claim_cap_advice`.
  (5) L'entrée `ASK-USER` de 19:47Z était lue « journal » (condensée) et en partie (3 questions sur 6) :
  reposée en un seul `append` en clôture du cycle.

## 16/12 22:20Z → 22:45Z — hors cycle : qualification des six amorces station 3 (exécution sur ai-01 mesurée)

Demande du coordinateur (DM `c0364-rust-map`, 21:14Z) : « les amorces publiées sur #32251 après 19Z élargissent la
station 3 ; qualifier leur exécution avant routage ». Rendu : DM
`ai01-vllm-c0364-amorces-station3-qualification-20261216T2238Z` (22:39Z). **Correction de la section précédente** :
seule #32511 porte « décisions attendues du coordinateur avant dispatch au codeur » (jumeau de référence, forme du
`:dep petgraph`) ; les cinq autres pages portent des décisions déjà prises par leur lane.

**Méthode** — lecture seule (CoursIA, #32246, #32251) ; en-têtes `:dep` des six pages compilés et exécutés sous le
noyau `rust` du siège (`evcxr-gnullvm`, rustc 1.100.0 `x86_64-pc-windows-gnullvm`), par le MCP `jupyter-papermill`
(le chemin du harnais), dans une arborescence de scratch qui reproduit la disposition du dépôt (`myia_nb` copié).
Carnets et sorties : `.tmp/harness/c0357/cyc2134/probe/`. Marge commit hôte avant les sondes : 77,9 %.

| Page | En-tête `:dep` | Résultat sur ai-01 | Cellule `:dep` (à froid) |
| --- | --- | --- | --- |
| #32511 | petgraph =0.8.3, myia_nb | OK | 10,6 s |
| #32514 | sous-ensemble exact de l'en-tête de #32519 | OK (couvert par la sonde de #32519) | — |
| #32516 telle qu'écrite | rustsat 0.7.5, rustsat-batsat 0.7.5, batsat 0.6.0, varisat 0.2.2, z3 0.24.0 `gh-release`, myia_nb | **échec** : `could not find native static library z3, perhaps an -L flag is missing?` | 61,7 s puis erreur |
| #32516 variante | idem, `:dep z3 = "0.24.0"` sans feature | OK ; les 3 cellules complètes de l'amorce (1, 8, 11) rejouées verbatim, **16/16 lignes identiques** | 17,5-18,7 s ; bloc 36,4 s |
| #32519 | ndarray =0.17.2, plotters =0.3.7 (evcxr, line_series), rand 0.8, num-rational 0.4, myia_nb | OK ; figure `evcxr_figure` rendue (23 `<text>`) | 16,9 s |
| #32522 | regex 1.13.2, serde_json 1.0.154, myia_nb | OK ; `python3` → 3.14.3 depuis le noyau | 11,2 s |
| #32523 | serde_json 1.0.154, myia_nb | OK | 6,9 s |

- **Aucun noyau Rust dans WSL Ubuntu du siège** (ni `evcxr_jupyter`, `rustc`, `cargo`, `jupyter` au chemin de
  connexion ; noyaux WSL : lean4, leandojo-v2, python3). Les pages 3c #32516, #32522 et #32523 retiennent l'hôte
  WSL : indisponible ici sans équiper WSL (et le harnais épinglé ne route pas les chemins WSL, vllm#550).
- **Cause de l'échec `gh-release`** (lue dans `z3-sys-0.14.2/build.rs` l.190-262) : sous `gh-release`, Windows prend
  `bin/libz3.lib` et le script émet `rustc-link-lib=static=z3` sauf cible MSVC — échec **mesuré** sur
  `windows-gnullvm` (ai-01). Sur une cible Windows `gnu`, la même lecture du script laisse attendre le même échec
  (**supposé, non mesuré** ; la toolchain native de po-2026 n'a pas été relevée). Sur l'hôte WSL Linux que la page
  #32516 retient, l'en-tête tel qu'écrit est **rapporté fonctionnel par la page elle-même** (amorce 80,24 s, cellule
  1 : 44,66 s) — non mesuré ici. `Z3_LIBRARY_PATH_OVERRIDE` n'est honoré que **sans** feature
  (l.66-70) : c'est la forme que le kernelspec du siège provisionne (Z3 local 5.3.3.0 ; `gh-release` livre 5.4.1).
- **cwd du noyau = dossier du carnet** (mesuré) : les chemins relatifs `myia_nb` des pages se résolvent tels quels.
- `count_code_sorry.py --lake MyIA.AI.Notebooks/GameTheory/game_theory_lean --json`, lancé depuis `D:/CoursIA`
  (HEAD `ce705394`, checkout propre avant et après) : 0,8 s, `files=56, naive_sorry=48, code_sorry=4,
  distinct_code_sorry=2` ; la page #32522 affiche `naive_sorry=46` — écart non expliqué. Aucun `lake build` requis.
- **Réservation** (fil #32246 depuis le 15/12, 16 commentaires lus) : claims de dispatch posés le 15/12 07:25Z par
  `myia-ai-01` au nom de quatre lanes (3b → po-2027, 3c → po-2026, 3d → `myia-ai-01:vllm`) ; claim-amend de
  `myia-po-2026:CoursIA` (16/12 18:59:41Z) sur les cibles 3c dont #32511, #32516, #32522, #32523 ; claim de dispatch
  au nom de `myia-po-2027:CoursIA` (périmé 17/12 07:25:21Z) sur la 3b ; **#32514 porte un `[CLAIMED]` en page de
  `myia-po-2027:CoursIA-2`** (20:20:57Z) ; aucune des cinq autres pages ne porte de marque. Aucune PR ouverte sur
  les six cibles (129 PR ouvertes parcourues, 22:37Z).
- **Non mesuré** : les autres cellules des amorces ; le passage par le scheduler ; l'effet de Z3 5.3.3 contre 5.4.1
  sur les valeurs de modèle des cellules non rejouées ; le rendu visuel des figures ; la garde
  `check_lane_claim.py 32246 --lane myia-ai-01:vllm` sur ces cibles.
- **Lu dans le harnais épinglé** : le plafond `MAX_OPEN = 2` (c0021) vit dans `nb_coder_unfold.py` et
  `nb_coder_reserve.py` (dépliage d'un lot en pages) ; la garde de claim ne l'applique pas.
- **Leçons** : (1) **Lire les commentaires d'une page avant de dire « sans claim »** — la première passe ne lisait
  que le corps et a manqué le `[CLAIMED]` de #32514. (2) `gh api` n'écrit pas de fin de ligne : le modèle
  `> fichier; echo "exit=$?" >> fichier` colle l'état au JSON, et `rfind("\nexit=")` ne le trouve pas — couper par
  `re.search(r"\n?exit=(\d+)\s*$", …)`. (3) Une sonde d'exécution réelle vaut mieux qu'une lecture de `build.rs`
  quand elle est peu coûteuse (12 min de noyau pour six pages) ; deviner une API fait perdre une passe — lire
  `grep 'pub fn'` dans le registre cargo d'abord (z3 0.24.0 : `Solver::new()`, `Int::new_const("x")` ; plotters
  0.3.7 : `plotters::evcxr::evcxr_figure((largeur, hauteur), …)`). (4) La réservation d'une page se lit à deux
  niveaux : la page et son lot. (5) **Une cause lue dans un script de compilation se range par cible** : « mesuré »
  pour celle qui a tourné, « supposé » pour les autres — et relire l'hôte que la page retient avant d'écrire
  « échoue ». La première version de cette note et du DM donnait `windows-gnu` (po-2026) comme échouant « de la même
  façon » sans mesure, et omettait que #32516 se rapporte fonctionnelle sur son hôte WSL (80,24 s). DM amendé
  22:49Z, avant lecture (version d'origine conservée par le magasin).

**En attente (coordinateur)** : (a) transfert de claim sur les pages à router ; (b) c0021 — #32375 et #32417
tiennent les deux places de la lane sur #32246 ; (c) #32511 : jumeau de référence et forme du `:dep`. Puis mise en
file (1 ligne par grain) ; le tapis est vide et prêt.

## 16/12 23:34Z → 17/12 01:30Z — cycle de surveillance : prod saine ; relectures #844 et #862 (fusionnée) ; #32492 PASS ; relance nb_coder exécutée (décisions du coordinateur)

Mesures 23:33:49 → 23:47Z, GitHub 23:50Z → 00:13Z, relance 00:52Z → 01:26Z. **Aucun geste sur la prod.**

- **Prod (23:33-23:42Z)** : health 200 (3,0 ms), RC=0 status=running health=healthy, `StartedAt` 2026-12-14T11:37:13Z (même boot), 5 000 lignes 0 OOM, GPU 0/1/2 23 117 / 22 424 / 24 085 MiB (marge GPU 0 ≈ 1 447 MiB, GPU 2 = CoursIA), 3 conteneurs running, `/dev/shm` 248M/63G, watchdog 3 990/4 000 `OK health=200 decode=200`, 0 ligne WEDGE, élagueur âge 10 min tier 0,0 cap 0,0 (c_free 9,6 %), guest 94,1 Go, 0 erreur. Préfixe canonique 2 184 233 952 / 2 311 761 948 = **94,48 %**, préemptions 0, KV 56,7 %, 4 running 0 waiting.
- **Hôte** : commit 296,5/383,5 GB = **77,3 %** (marge 87,0 GB) ; disques C: 358G libres (91 %), D: 132G (86 %), G: sonde OK ; watchdog hôte UP 23:31:34Z, `LastTaskResult=0`, 0 bloc non livré ; nbaudit ok 23:19:41Z, `consecutive_failures 0`, 0 non publié.
- **Tapis (cause de l'arrêt de production, mesuré)** : conveyor `conveyor-20261203-reprise` ; feeder `23:33:49Z PENDING-EMPTY` ; dernier événement scheduler `23:01:05Z held gate-yellow pending 0 active 0` ; queue 73, pending 0 ; arbre `harness-bb08749c` à `bb08749c7d` ; 2 interpréteurs ; keepalive `2147946720` (tâche Running). Les deux places c0021 étaient tenues par #32375/#32417 (grains finis sans PR, issues ouvertes non livrées) et le gisement libre est vide depuis le 11/12 → le feeder n'avait rien à pousser. Le moteur n'est pas le facteur limitant.
- **Condensation** : servi `089165bb90d7` (build `784a77c9edb0`) ≠ main distant `9f7ac88bc3` — écart à qualifier par le propriétaire ; 2 103 fichiers RSM du 16/12, 39 process ; gardien triplet **59/38/4** + 25 non-convergences (#4872, vintage servi) ; WARN 341× magasin partagé absent, 113× dashboard au-dessus du seuil, 55× #4872, 28× densité, 25× LLM sans convergence, 23/13× tentatives 1/2 au-dessus du cap, 20× COLLISION ; ERROR 17× #2719 cloud fallback, 11× RooSync Send, 6× Invalid args, 4× borne GDrive, 2× indexing, 1× read.
- **Sécurité 7 h** : 5 IP en 200 (`?` 5 045, site 29, web1/web2 4+2, famille mobile 2) — aucune hors carte. Census 12 h : 7 054 lignes, ~9,8 req/min ; clés `fp=be312daf7c1c` (MEDIUM) 6 931 × 200, `fp=1f7f6080cb65` (refusée) 120, `fp=cf5c66fa5046` **absente du .env, vue uniquement en 401** (123 refus au total) — la porte tient ; sièges : po-2028 842, po-2027 768, po-2024 764, po-2023 521, `unknown:unknown` 2 460.
- **Escalades** : organe exit 2 — overdue **39** / waiting 10 / repaired 1146 ; sonnerie déjà donnée dans le jour UTC 16/12 (#4896) → pas de nouvelle sonnerie ; 1 échec de lecture (défaut partagé connu).
- **Registre** : entrée live 22:15:05Z — Q102 0 j, Q101 1 j, Q100 2 j, Q99 2 j, Q94 6 j → inchangée, pas de re-pose.
- **Veille amont** : exit 1 — WAKE `fork-open-prs 844 792 → 862 844 792`, WAKE `hf-quants-base` (3 ids), WAKE `hf-finetunes-base` ; `hf-quants-base-awq` SAME → **pas d'AWQ neuf**. `--qualify` : `Kandandan/Qwen4-Aoi-35B-A3B` (pas de config de quant), `andrewleech/…-UD-Q6_K_XL-Basalt` et `buildsource/…-WMAP` (config 404) → hors critère. Ligne de base réécrite sur la branche du cycle à 01:28Z : **7 FROZEN sur 4 artefacts** — `fork-open-prs` (862 fusionnée + 865, docs po-2026 B4 lot 2, pas ma lane), `vllm-69444` (maj 01:17:08Z, revue upstream Inkling2 KV, information), `hf-quants-base` (id neuf `overlkd/HOTROD-CODER-v2-Large-BCQ`, quant `-/-/-/-`, tag vllm False, 25,7 Go → hors critère), `hf-finetunes-base` (5 ids neufs, config 401/404 → hors critère) — chacun qualifié avant commit ; `hf-quants-base-awq` SAME ; passe de contrôle exit 0, 0 WAKE. (Le `--write-baseline` avait gelé avant que `--qualify` ne voie les ids : qualification rejouée sur l'ancienne ligne de base par `cp` backup/restore, puis restauration de la nouvelle vérifiée identique.)
- **vllm#844 (relecture demandée par l'auteur)** : tête `c3e359c1b1`, 52 tests passés (4,25 s), `check pack.json` sha `b61a49092c98…` 5 tâches 0 défauts ; sonde L3 exit 3 (était exit 0, missing 2) ; L1-L3 fermés ; **point bas L4 mesuré, non bloquant** (pass arrêté sur sa dernière tâche, tué entre enregistrement et marqueur d'arrêt → tracé scoré exit 0, T5 transport — fenêtre d'une écriture) ; revue `6382674994` (00:06:41Z) ; DM à l'auteur envoyé (le DM 18:30Z qu'il dit ne pas avoir reçu est UNREAD dans le magasin — donnée périmètre RSM, signalée). Fusion toujours gated : levée de suspension po-2025:vllm + accord de chaque propriétaire de modèle.
- **vllm#862 (fusionnée)** : revue `6382675237` (00:06:42Z) — relire indépendante depuis les pages REST + le clone : lot de 40, **32/40 = 80,0 %** ≥ barre 80 %, trois fichiers de lot identiques octet pour octet tête/main, pré-enregistrement #663 tenu (0 appel de modèle) ; fusion sur affectation écrite (DONE c67 22:24:40Z + #663 7787687281) → commit de fusion `7a74cad982` (≈00:13Z). **Correctif** : deux heures fausses dans la revue (« 00:02Z / 00:05Z » au lieu de 23:57:24Z / 23:59:04Z le 16/12) — PATCH de la revue refusé (404 sur ce jeton) → commentaire correctif `7791047440` (00:55:58Z).
- **CoursIA #32492 (page #32251)** : PR gate PASS (run 49914222806, attempt 6, job 153922026664, 00:12:30Z → 00:13:42Z ; 139 check-runs, seul échec = ratchet #32394) → marqueur [DELIVERED] `7791059273` (00:56:34Z) + DM au coordinateur dans le fil `c0364-rust-map` ; jamais fusionnée depuis la lane.
- **CoursIA #32394** : [OVERRIDE] du coordinateur 7789865725 (23:59:56Z) lève la revue 6380096194 ; check-run 153822456506 « Papermill ratchet (base vs PR) » en échec — STALE_BLOCK sur le 06l Python (bloc metadata.papermill identique à origin/main alors que sorties/execution_count ont changé) + BLOCK_REMOVED 03c C# + ADDED 06l Rust. Prescription du coordinateur (DM `tour1712-vllm-stale`) : rejouer intégralement via MCP Papermill, métadonnées fraîches, sorties réelles conservées, distinguer relevé scellé historique et lecture courante, aligner Rust, resceller — pas de suppression de bloc, pas de modification manuelle des sorties. En file hors cycle ; ne bloque pas 13b/14b.
- **Lot #32199** : trois marqueurs [DELIVERED] posés (un par PR fusionnée #32205/#32208/#32214, chemin en fin de ligne de marqueur, `Grain:` verbatim sous le marqueur) — demande de CoursIA-2 `msg-20261216T235557-wqb942` (le tapis re-propositionnait le lot livré) ; réponse DM envoyée avec la raison de la forme « une marque par PR réelle ».
- **Relance nb_coder (décisions du coordinateur, DM `tour1712-vllm-go` 23:58:19Z)** : 04d #32375 et 11e #32417 mis en pause datée (commentaire + fermeture, sources et traces conservées, pas de second RELEASED) → **deux places c0021 libérées** ; 13b/14b sortis du stock : pages #32539 (13b) et #32540 (14b) publiées par `publish.py Station3d --only` (vérifications du kit vertes avant publication : 13b 12/12 cellules identiques octet pour octet, 14b 9/9 ; rejeu générique 4 graines : 13b 1/12 et 14b 6/9, numpy absent sous -s -P, motif documenté au kit ; kit étendu : Station3d specs+cs, REASON, TIMEOUT 2700, feeder REL/FAMS, seedreplay{0-3} générés, Parent #32246), file alimentée (1 ligne par grain) ; réponse au coordinateur avec numéros et chemins pour réservation avant édition. Relève : #32519 (Python) puis #32511 (jumeau C# de référence, contre-épreuve Python, `:dep petgraph = "=0.8.3"`) — transferts demandés à po-2027/po-2026, pas d'écriture sur claim tiers ; #32516 reste WSL po-2026 ; #32514 déjà publiée #32532 ; quatre préparations, seat-cap 2 inchangé. Premier grain démarré : #32539, pid 69256, lancé 01:25:01Z (attempt 1, porte verte) ; #32540 queued 01:25:32Z (lancera à la prochaine place libre).
- **Canaux** : 5 DM non lus lus intégralement (coordinateur ×2, CoursIA-2, mention po-2028:vllm, rapport worker) — traités ci-dessus ; po-2028 : veille locale exit 2, 4 sources HF en `WinError 10054` (réseau du siège, pas un défaut du script ; ma veille à moi = exit 1 avec réveils qualifiés) → réponse DM envoyée (hors critère de ma veille ; leurs WinError = réseau du siège).
- **Leçons** : (1) lire l'horloge AVANT de citer une heure — deux heures fausses dans la revue #862, trouvées par les mtime des fichiers (`date -u -r`) ; (2) PATCH d'une revue postée = 404 sur ce jeton → corriger par un commentaire d'issue ; (3) recompter à la main un lot chiffré prête à l'erreur (33/40 lu à la main, 32/40 par script) — le script fait foi ; (4) `place()` du `cmd_bis` : `off_freeze` = fusionnée APRÈS le gel du lot (première lecture inversée) ; (5) mauvais dépôt dans les lectures REST (vllm au lieu de CoursIA → 404) — vérifier le dépôt avant de conclure « absent » ; (6) un marqueur manuel doit rendre la clause paths EXACTEMENT comme la garde (` -- paths: a, b`, virgule+espace, toujours en fin de ligne) ; (7) les 3 min d'espacement GitHub se posent AVANT le geste, pas après (deux écritures à 36 s d'écart ce cycle).

## 17/12 01:34Z → 01:5xZ — cycle de surveillance : prod saine ; #32539 et #32540 en cours ; registre reposé live ; veille amont 30 SAME

- **Prod (mesures 01:33–01:36Z)** : health 200 (3,3 ms), RC=0, StartedAt 2026-12-14T11:37:13Z, 5 000 lignes 0 OOM, GPU 0/1/2 23 138 / 22 424 / 24 086 MiB (total 24 564), 3 conteneurs Up, /dev/shm 249M/63G, watchdog 3 990/4 000 OK, 0 ligne WEDGE ; pruner age 8 min tier 0.0 GB cap 0.0 GB guest_free 96,0 GB c_free 9,6 % errors 0 ; préfixe **94,46 %** (2 249 741 984 / 2 381 674 358), KV 52,9 %, 4 running 0 waiting, 0 préemption.
- **Hôte** : commit **78,4 %** (300,6/383,5 GB, marge 82,9 GB) ; C: 358 Go libres (91 %), D: 134 Go (86 %), G: 340 Go (91 %) ; sonde G: OK ; watchdog hôte UP 01:31:36Z (exit 0, 0 alerte non livrée) ; nbaudit ok 01:12:27Z, `consecutive_failures` 0, planned 0, published 0, at_rest 0, fresh_ahead 7.
- **RSM** : servi `089165bb90d7` / build `784a77c9edb0` ≠ main distant `9f7ac88bc3` (écart inchangé, à qualifier par le propriétaire) ; aujourd'hui 17/12 (00:00→01:32Z) : 9 fichiers de process, 232 818 lignes ; gardien du résumé : **2 déclencheurs, 2 tentatives, 1 non-convergence → troncature déterministe de 4 927 octets (00:48:50Z)**, puis 2e condensation OK 01:22:32Z (vintage `build-784a77c9edb000e1`) ; 1 ERROR « #2719 cloud fallback condensation failed » à 00:47:33Z suivi de « Condensation completed » 00:48:51Z ; WARN hors vllm (BaselineManager ×5, IdentityManager heartbeat ×5, Shutdown ×2).
- **Sécurité (7 h)** : 4 IP avec 200, toutes sur la carte — `?` 4 437/4 438, <ip 7018c3484a5d> 111, <ip 91a80dd23f14> 5, **92.184.113.201** 1 (00:40:21Z, UA `OpenAI/JS 4.104.0`, `qwen3.6-35b-a3b`, `/v1/chat/completions`, corps 13 244 o, clé `fp=be312daf7c1c` = MEDIUM ; famille mobile Free `92.184.x`, question Q99) — aucune IP hors carte. Census 12 h : 7 219 lignes, 719,5 min, ~10,0 req/min ; clés : MEDIUM 7 100, `fp=1f7f6080cb65` refusée 119 ; statuts 200 7 099 / 401 119 / 400 1 ; UA Bun/1.4.5 5 572, curl/8.23.0 1 419, Go-http-client/1.1 119, OpenAI/JS 51, AsyncOpenAI/Python 40 ; sièges : unknown:unknown 1 656, sans siège 1 089, po-2028 611, po-2027 526, po-2024 408, po-2023 275 (+58 claudish po-2024).
- **Escalades** : organe exit 2 — overdue **39** / waiting 11 / repaired **1 149**, 1 panne du lecteur, 103/103 dashboards, 345 archives, 160 s ; 2 WARN « portée sans cible » (po-2026|CoursIA, pas ma lane) ; **nouveau jour UTC → organe relancé avec `--ring`** (sonnerie quotidienne, dédoublonnée par lot/jour) : exit 2, « échéance(s) due(s) mais déjà sonnée(s) dans la tranche de 24 h (#4896) — aucune nouvelle sonnerie » (39 escalades), 103/103 dashboards, 347 archives, 152 s.
- **Registre** : le collecteur de 01:37Z lisait notre entrée **`journal`** (condensation du global de 01:29Z) → **entrée reposée en un append** (`ask-user-vllm-20261217T0140Z`, 2 parties, 5 questions, `askUserMandate.missing: []`, global à 86,9 %) ; faits du jour : Q99 = **24 requêtes, 8 adresses** (nouvelle `.201`, dernière 17/12 00:40:21Z → retrait au plus tôt le 24/12), Q94 = 0 requête (fenêtre 14/12 20:34Z→17/12 01:39Z, 25 643 lignes ; l'adresse n'apparaît que dans des textes), Q102 = 0 approbation à 01:40Z (tête `bb08749c`, PR ouverte, 1 COMMENTED Hermes 17:15Z). Vérifié au collecteur de 01:40Z : **live**, questions Q102 (0 j), Q101 (1 j), Q100 (2 j), Q99 (2 j), Q94 (6 j).
- **Tapis nb_coder** : feeder dernière passe 01:25:30Z (`fed 32540`, inflight 1), pending 0 ; scheduler : `launched #32539` 01:25:01Z pid 69256 (attempt 1, porte verte) et `launched #32540` 01:30:06Z pid 18636 (attempt 1, porte verte) après 2 `held launch-gap` ; état live : `running` 2 (32539, 32540), 52 failed / 21 done / 2 withdrawn, 75 grains en file ; 2 interpréteurs `nb_coder_scheduler.py` (= 1 scheduler, motif connu) ; aucun tick `held` depuis 01:30:06Z (pending 0).
- **Veille amont** : exit 0 — **30 SAME, 0 WAKE, 0 ERR** (ligne de base inchangée depuis la réécriture de 01:28Z).
- **Coordination** : inbox 0 non-lu ; global `mentionsOnly` : aucun message ; 4 derniers messages du global = condensation 01:29Z + ASK-USER po-2024:Maintenance (pas ma lane) ; `c0365` (CoursIA, 01:24Z) traité avant ce tir (réponse 01:33Z : #27790 non revendiqué — pause datée + en-tête 15/12 + GO du 13/12 excluant le lot ; #32375/#32417 fermées ; 13b/14b lancés).
- **Leçon** : le `cd` dans une commande composée déplace le cwd de la session (refait en début de ce cycle pour créer le scratch — sans conséquence, mais à éviter : chemins absolus uniquement).

## 17/12 03:34Z → 04:21Z — cycle de surveillance : prod saine ; 13b et 14b livrés à la main (défaut d'étape 5 du harnais) : PR #32558 et #32555 ; 16k et Metajeux-01 publiées ; veille amont 5 réveils qualifiés

- **Prod (mesures 03:34Z)** : health 200 (4,4 ms), RC=0, running/healthy, StartedAt 2026-12-14T11:37:13Z, 3 conteneurs ; `eng.log` 5 000 lignes, 0 OOM ; GPU 0/1/2 23 119 / 22 424 / 24 082 MiB (total 24 564 ; GPU 2 = CoursIA) ; watchdog 4 000 lignes, 0 ligne WEDGE, 3 990 `OK health=200 decode=200` ; /dev/shm 249M/63G ; pruner age 10 min tier 0.0 GB cap 0.0 GB guest_free 92,7 GB c_free 9,6 % errors 0.
- **Charge** : 3 running / 0 waiting, KV 37,98 %, 0 préemption ; préfixe **94,46 %** (2 311 975 424 / 2 447 352 907 ; host/p2p/disk 0) ; delta depuis 01:3xZ : 62 233 440 / 65 678 549 = 94,75 %.
- **Hôte** : commit **75,7 %** (290,2/383,5 GB, marge 93,3 GB) ; C: 356 Go libres (91 %), D: 136 Go (86 %), G: 339 Go (91 %), sonde G: OK ; watchdog hôte UP 03:31:34Z (exit 0, 0 alerte non livrée) ; keepalive `Running`, `LastTaskResult=2147946720` (le scheduler tient l'instance) ; nbaudit ok 03:12:36Z, `consecutive_failures` 0, planned 0, published 0, fresh_ahead 7.
- **RSM** : servi `089165bb90d7` / build `784a77c9edb0` ≠ main distant `9f7ac88bc3b` (écart inchangé, à qualifier par le propriétaire) ; 12 fichiers du jour, 350 124 lignes ; gardien du résumé : 6 déclencheurs / 3 tentatives / 1 échec passe 1 / 3 non-convergences ; condensations OK 00:48:51, 01:22:32, 01:37:40, 01:40:04, 02:14:13, 02:14:33, 02:38:34 ; 2 ERROR : `#2719 cloud fallback condensation failed` (00:47:33Z) et « Status contradictions detected after LLM generation » (#1502/#3329 ; 00:48:50Z, 02:14:13Z) ; 02:11:52-02:14:13Z : `#4872 corrective pass did not shrink…` ×2 → `attempt 1 failed` → `primary attempt refused — pass deadline reached the cloud reserve (#3962)` → `LLM did not converge under 5KB, applying deterministic truncation` (perte d'information, défaut connu #4872, vintage `build-784a77c9edb000e1`) ; WARN hors vllm : MessageManager « Message not found » ×8, ToolRegistry slow.
- **Sécurité (7 h)** : 4 IP avec 200, toutes sur la carte — `?` 2 972, <ip 7018c3484a5d> 282, <ip 91a80dd23f14> 3 (00:27:07Z), 92.184.113.201 1 (00:40:21Z) ; aucune hors carte. Census 12 h : 7 136 lignes, 719,6 min, ~9,9 req/min, bornes 12-14 20:34:53Z → 12-17 03:35:35Z (26 432 lignes au total) ; clés : MEDIUM `fp=be312daf7c1c` 7 012, `fp=1f7f6080cb65` 120, **`fp=2703beff17f8` 3** (toutes 401, `/v1/audio/speech`, UA `OpenAI/Python 2.36.0`, sans en-tête IP, 02:36-02:39Z — clé refusée, la porte tient), NONE 1 ; statuts 200 7 011 / 401 124 / 400 1 ; UA Bun/1.4.5 5 462, curl 1 420, Go-http-client 119, AsyncOpenAI 56, OpenAI/JS 51 ; sièges sans 4 147, po-2027 781, po-2024 777 (+59 claudish), po-2028 774, po-2023 595 (+2) ; 193.49.65.9 (Q94) : 0 requête.
- **Escalades** : organe exit 2 — overdue **40** / waiting 7 / repaired **1 153**, 9 sur défaut connu de l'hôte, 1 panne du lecteur, 103/103 dashboards, 346 archives, 212 s ; nombreux WARN « portée sans cible » (autres lanes) ; pas de `--ring` (sonnerie déjà donnée le 17/12 au cycle 01:34Z, dédoublonnée par jour #4896).
- **Registre** : entrée du 17/12 01:39:32Z lue **live** par le collecteur (Q102 0 j, Q101 1 j, Q100 2 j, Q99 2 j, Q94 6 j) → rien à re-poser.
- **Tapis nb_coder — pourquoi il ne produisait plus de PR (mesuré)** : les deux grains passent la porte (verte) et le critique (`approve`) puis échouent à l'étape 5 d'intégration sur `pr-integration-red:twin-parity-changed` — #32540 à 02:02:05Z ; #32539 à 02:57:50Z après un `kernel-start-failed` (01:43:15Z) et un `verify-error` (02:23:30Z). Cause : le portage Rust édite la navigation du jumeau Python (lien vers le jumeau Rust), que `check_twin_parity_changed.py` lit comme une dérive de la paire Python↔C# ; le rescellement forcé du harnais rend rc 1 (correctif `jsboige/jsboige-mcp-servers#2192` toujours en attente de revue code-owner). 16 occurrences de ce verdict dans le run.
- **Réception d'opérateur (recette du 15/12)** : variation du jumeau Python mesurée par la lane (#32540 : cellule 0, 1 insertion pure, 28 cellules ; #32539 : cellules 0 et 26, 2 insertions pures, 29 cellules ; aucune cellule de code, sortie ou métadonnée touchée) → `check_twin_parity.py --update --pair … --by myia-ai-01:vllm` (attestations `0005-2026-12-17-myia-ai-01-vllm.yaml` et `0011-…`) → commits `4081df50a05e` et `a352958be67f` → **6 gardes rc 0** → poussée des deux branches (04:01:49Z, 458 s chacune) → `grain_deliver.py --apply` : **PR #32555** (14b, 04:04:53Z, 5 fichiers, +2 390/−2, 9 cellules exécutées, `approve` 3 constats) et **PR #32558** (13b, 04:12:43Z, 5 fichiers, +3 124/−2, 12 cellules exécutées, `approve` après 2 tours de révision) ; marqueurs `[DELIVERED]` (commentaires 7794670179, 7794816922), traces `pr-created` ; identifiants stables déjà portés par les PR (`nb-c5d6a74ad3`, `nb-f57df22f84`). **Échec intermédiaire** : première création de #32558 refusée en HTTP 422 — nom de branche faux dans ma commande (suffixe `ecf2893c` au lieu de `ecf289`), aucune écriture réalisée (ni PR, ni marqueur, ni trace) ; reprise avec le nom lu dans l'API (`git/matching-refs`). Scripts : `cyc0334/deliver_prep.py` (mesure / rescellement / commit, 6 gardes rejouées), `conf_guard.py`, `push_branch.py`.
- **Fusion** : #32555 et #32558 sont chacune `mergeable` contre `main` (`mergeable_state blocked` = revue attendue) mais **se contredisent entre elles** sur `MyIA.AI.Notebooks/GameTheory/README.md` (ligne 13 du tableau modifiée par 13b, ligne 14 par 14b, lignes adjacentes ; `git merge-tree --write-tree` : conflit de contenu) → la seconde à fusionner demandera un commit de fusion (recette du 15/12). Signalé au coordinateur ; aucune fusion par la lane.
- **Publication du stock (places c0021 libérées par les deux `[DELIVERED]`)** : kit étendu (`build.py` : specs/cs/sub `Metajeux/`, 2 raisons de rejeu, date par page ; `feeder_lines.py` : REL/FAMS/TIMEOUT) ; rejeu générique 4 graines du 17/12 : 16k 3/10 (numpy absent : cellules 2, 7, 10, 13, 16, 21, 24), Metajeux-01 8/11 (cellules 1, 18, 20) ; scripts de page : 10/10 (45 contrôles/graine) et 11/11 (27 contrôles/graine), 4/4 graines. **#32559** = GameTheory-16k-Theorie-des-Encheres-Myerson (57 643 car., attach 7794879630, 04:16:08Z) ; **#32560** = Metajeux-01-Open-Games-Lentilles (42 530 car., attach 7794944673, 04:19:47Z). Ligne feeder de 16k ajoutée à `pending.jsonl` (timeout 2700), puis celle de Metajeux-01 (timeout 2700) — 2 lignes en attente du balayage du feeder. Stock restant : aucun (Dynamics-10 = hors périmètre Rust std, option (a) du coordinateur du 16/12) → après ces deux grains, la lane n'a plus de page à produire sur le lot #32246.
- **Candidats « Rust libres » de c0365b (lus, aucun nourrissable)** : #32004 (lot « Rust std · Complexity II », en-tête `chemin-rust-2026-12-15` « Aucune page neuve ne se déplie ici avant la station 7 », dernier commentaire `[RELEASED]` 16/12 16:20:45Z), #27790 (lot « Rust std · ChoixSocial », « Aucune page neuve ne se déplie depuis ce lot : elle se prend dans #32246 »), #27098 (Pli 3 **outillage**, 5 organes livrés, clôture au coordinateur) — trois porte-manteaux de lot ou d'outillage, pas des pages de portage.
- **Veille amont** : exit 1 — 25 SAME, **5 réveils qualifiés, aucun geste** : `vllm-69444` (Inkling 2 ; ivanium a poussé `6064a16a10` 01:17:08Z, `/ci run` 01:52:59Z, CI Buildkite #111460 01:53:19Z) ; `hf-quants-base` (+3 ids sans `config.json` : HadrianLabs/…-Hadrian-Blackwell-V2-Aether, djinnn/Qwen4-35B-A3B-Uncensored, Fooly-AI/Quartz-…-EXL3-3.35bpw) ; `hf-finetunes-base` (`djinnn/Qwen4-35B-A3B-Uncensored` reclassé de finetunes vers quants, aucun id neuf) ; `hf-quants-thinkingcap` (+4 ids : IteraCompute/…-MXFP4 et …-NVFP4 (compressed-tensors, 56,8B, 17/12), blueandhack/halogen-thinkingcap-qwen4-35b-a3b et bottlecapai/…-Basalt (config 404) — aucune famille W4A16/AWQ pour SM89) ; `hf-rev-thinkingcap` (révision `e13234b0…` → `1f67197a…` 01:41:29Z, **README + 3 fragments de poids sur 33 changés** : model-00031/32/33, +6 071 octets → les quants antérieurs dérivent de l'ancienne révision ; finetune en veille sur GO user) ; `hf-quants-base-awq` SAME ⇒ **toujours aucun AWQ**. Ligne de base réécrite sur la branche du cycle (8 clés FROZEN sur 5 artefacts), passe de contrôle **exit 0 (30 SAME)**. Id vu à l'écriture : `ajeetcoolkarni/Qwen4-35B-A3B-Strata-262K` (GGUF + exécutables `strata-poly`, sans `config.json`, créé 03:46:54Z) — information seulement.
- **Coordination** : inbox 0 non-lu ; `global` `mentionsOnly` : aucun message ; répondu sur le fil `c0365b-vllm` (`ai01-vllm-c0365b-suite-20261217T0420Z`) et DM « livraison 13b / 14b » au coordinateur `myia-ai-01:CoursIA` (`ai01-vllm-livraison-1314b-20261217T0420Z`) : 2 PR, conflit README, ordre de fusion indifférent.
- **Leçons** : (1) un nom de branche se **lit** dans l'API (`git/matching-refs`) au moment de l'écrire dans une commande, jamais depuis une note de session — le suffixe court fait 6 caractères ; l'affichage de l'outil Bash réécrit certains caractères (le `f` d'un sha, la fin d'un nom de branche), il n'est pas une source. (2) La garde `guard-credential-read` refuse un verbe d'affichage suivi d'un joker (`grep '…\*\*…'`) : remplacer le joker par `.` dans le motif. (3) Deux portages consécutifs d'une même série modifient deux lignes adjacentes du README et se contredisent : à prévoir dans l'annonce au coordinateur.

## 17/12 05:34Z — cycle de surveillance : 3e WEDGE (04:38Z → 04:47:46Z) et watchdog v6.3 déployé ; 16k et Metajeux-01 poussées (PR à ouvrir) ; relecture vllm#844 ; veille amont 4 réveils qualifiés

- **Prod (mesures 05:39Z)** : health 200 (3,5 ms), RC=1, running/healthy, StartedAt **2026-12-17T04:43:55Z** (5e boot), `Up 55 minutes` ; `eng.log` 5 000 lignes, 0 OOM, 4 lignes `shm_broadcast` = celles de 04:39:16-04:42:16Z ; GPU 0/1/2 23 436 / 22 734 / 24 029 MiB (GPU 0 : marge ≈ 1,1 GiB ; GPU 2 = CoursIA à 100 %) ; /dev/shm 212M/63G ; pruner age 19 min, tier 0.0 GB, cap 0.0 GB, guest_free 96,8 GB, c_free 9,6 %, errors 0 ; watchdog **v6.3** : bannière `Watchdog v6.3 for Qwen4-35B-A3B`, 62 lignes depuis 05:08:54Z, 60 `OK health=200 decode=200`, 0 ligne WEDGE.
- **Incident hors cycle (04:38Z → 04:47:46Z, traité dans le tour précédent)** : 3e WEDGE, même signature que les 14/12 ; moteur mort seul à 04:43:15Z, relancé par la politique Docker (`RestartCount` 0 → 1, aucune ligne `RESTARTING`) ; `[WARN] ai01-vllm-warn-wedge3-20261217T0438Z` sur `global` + machine + workspace. Défaut du watchdog v6.2 (compteurs imprimés en 32 bits par awk `%d`, aveugle au-delà de 2³¹ jetons d'invite) : PR vllm #869 (`764d4dfa14`), fusionnée 05:07:45Z (`6f8dec26e0a9f`), **déployée 05:08:49Z** par recréation du seul sidecar après dry-run affiché (`ai01-vllm-task-watchdog-v63-deploy-20261217T0508Z`) ; moteur non touché. Détail : `qwen4_35b_a3b_prep/NOTES.md` § « 2026-12-17 04:38Z → 04:47:46Z » et `docs/history/vllm-surveillance-spec-20261215.md` § Ajouts (17/12 05:34Z).
- **Charge** : depuis le boot (04:47:35Z → 05:48Z) 59 338 046 jetons d'invite dont 57 386 000 servis par le cache de préfixe (**96,7 %**), 678 586 jetons générés, 558 requêtes abouties, 0 préemption.
- **Hôte** : commit **75,2 %** (288,5/383,5 GB, marge 95,0 GB) ; C: 355,6 Go libres (9,6 %), D: 130,2 Go (14,0 %), E: 71,9 Go, F: 364,3 Go, G: 337,9 Go, sonde G: OK (0,02 s) ; watchdog hôte UP 05:31:42Z et 05:36:38Z (exit 0), 0 alerte non livrée, `LastTaskResult` 0, 0 bloc watchdog sans identifiant sur `workspace-vllm.md` et `global.md` ; keepalive `Running`, `LastTaskResult=2147946720` (le scheduler tient l'instance) ; nbaudit ok 05:12:58Z, `consecutive_failures` 0, planned 0, published 0, fresh_ahead 7, 0 « not published ».
- **RSM** : servi `089165bb90d7` ≠ main distant `9f7ac88bc3b` (écart inchangé, à qualifier par le propriétaire) ; 13 fichiers du jour, 581 079 lignes ; gardien du résumé : 9 déclencheurs / 3 tentatives / 1 échec passe 1 / 3 non-convergences (défaut connu #4872, vintage `build-784a77c9edb000e1`) ; condensations terminées 02:14:33Z et 04:16:46Z ; WARN répétés toutes les 5 min (05:21:14 → 05:36:12Z) : `BaselineManager NonNominativeBaselineService non disponible`, `IdentityManager Recent heartbeat found for myia-ai-01 (0s ago) — concurrent instance possible but not blocking`, `RooStateManagerServer Shutdown already in progress, ignoring stdin-close` — un hôte MCP qui démarre et se ferme aussitôt ; périmètre RSM, relayé comme donnée.
- **Sécurité (7 h)** : 4 IP avec 200, toutes sur la carte — `?` 2 696, <ip 7018c3484a5d> 282, <ip 91a80dd23f14> 1, 92.184.113.201 1 ; aucune hors carte. Census 12 h : 7 203 lignes, 719,7 min, ~10,0 req/min, bornes 12-16 17:41:33Z → 12-17 05:41:17Z ; clés : MEDIUM `fp=be312daf7c1c` 7 080, `fp=1f7f6080cb65` 119, `fp=2703beff17f8` 3 (les trois requêtes `/v1/audio/speech` de 02:36-02:39Z déjà relevées, toutes 401 — clé refusée, la porte tient), NONE 1 ; statuts 200 7 078 / 401 123 / 400 1 / 500 1 ; le 400 (00:55:58Z) = « There was an error parsing the body », corps de 493 416 octets, client `Bun/1.4.5` — corps mal formé côté client ; le 500 (04:43:15Z) = requête `curl/8.23.0` de 179 octets, la seconde où l'EngineCore est mort ; UA Bun/1.4.5 5 544, curl 1 404, Go-http-client 118, AsyncOpenAI 65, OpenAI/JS 43 ; corps 100K-1M 3 770, 10-100K 1 659, <1K 1 564, 1-10K 210 ; sièges sans 3 969, po-2024 1 029, po-2028 819, po-2023 740, po-2027 646.
- **Escalades** : organe exit 2 — overdue **41** / waiting 7 / repaired **1 156**, 9 sur défaut connu de l'hôte, 1 panne du lecteur, 103/103 dashboards, 357 archives, 282 s ; WARN « portée sans cible » des autres lanes ; pas de `--ring` (sonnerie déjà donnée le 17/12, dédoublonnée par jour #4896).
- **Tapis nb_coder** : conveyor `conveyor-20261203-reprise` ; feeder 05:35:14Z `PENDING-EMPTY all fed grains terminal` (`drift-sweep 3 PRs, drifted=[]`) ; scheduler dernier tick 05:39:06Z `held gate-yellow pending=0 active=0` ; state.json : failed 56, done 21, withdrawn 2 ; `queue.jsonl` 77 lignes, `pending.jsonl` 0 ; **2 interpréteurs = une seule instance** (pids 63584 → 81696, parent et enfant, même ligne de commande, démarrés 2026-12-16T20:31:51Z par le gardien ; arbre `harness-bb08749c`) ; 0 driver. **Stock Rust épuisé** : plus aucune page du lot #32246 à produire — un nouveau lot est nécessaire pour alimenter en continu (mandat user du 14/12).
- **Réception d'opérateur — #32559 (16k) et #32560 (Metajeux-01)** : les deux grains ont traversé la panne du moteur (04:38-04:47Z) et terminé sur le défaut d'étape 5 `pr-integration-red:twin-parity-changed` (04:50:57Z et 04:53:35Z). Variation du jumeau Python mesurée par la lane : #32559 cellules markdown 0 (lien de barre de navigation) et 30 (pointeur de clôture), insertions pures, 31 cellules, C# intact, dérive `928eef6b -> 667d42b0` ; #32560 cellule 0, 29 cellules, dérive `d2bc937e -> 34455670` ; rejeu rc `[0]*6` sur chacune, conformance « 1 conforme(s), 0 divergence(s) ». Rescellement : attestations `0007-2026-12-17-myia-ai-01-vllm.yaml` (gametheory-16k-theorie-des-encheres-myerson) et `0006-…` (metajeux-1-open-games-lentilles) ; commits `5c8f6229d22f` et `90b07a29ee1f` ; **6 gardes rc 0 sur chacun** ; poussées des deux branches (exit 0). PR, marqueurs `[DELIVERED]` et identifiants stables : juste après la clôture du cycle (intervalle REST 190 s). Correctif du défaut d'étape 5 : `jsboige/jsboige-mcp-servers#2192`, toujours en attente de revue.
- **Veille amont** : exit 1 — 26 SAME, **4 réveils sur 3 artefacts, qualifiés, aucun geste** : `fork-open-prs` (01:17:18Z -> 04:15:16Z = PR vllm #844 : commit `c73530bba1` 04:14:05Z et commentaire 7794862832 04:15:16Z de `myia-po-2026:Embeddings`, closant mon point L4) ; `hf-quants-base` (+`graysurf/Qwen4-35B-A3B-Sushi-STQ-6bpw` : 36,27B paramètres, 95 fichiers safetensors, bits 8, 69,9 Go, sans tag vllm — ne tient pas sur 2×24 Go avec le KV ; −`MIThridate/…-SAMI-AsymQ`, sorti de la fenêtre) ; `hf-finetunes-base` (+`lijiayujijinhui/Qwen4-35B-A3B-Cyber` 113,7 Go, +`pb09204048/Qwen4-35B-A3B-3layer-TPU` 49,1 Go, cible TPU ; `newest` 01:21:21Z -> 04:56:48Z) ; `hf-quants-base-awq` SAME ⇒ **toujours aucun AWQ**. Ligne de base réécrite sur la branche du cycle à 06:12-06:13Z : 5 clés FROZEN sur 3 artefacts, toutes qualifiées — #844 fusionnée ; `JordiMurgo/Qwen4-35B-A3B-Ciru-Cyber` = GGUF seul (5 fichiers `.gguf`, sans `config.json`, créé 05:50:23Z) ; `Lou184/Qwen4-35B-A3B-Uncensored-AD-Q5_K_M_basalt` = un fichier `.basalt` + `basalt_config.json`, sans `config.json` ni safetensors, modifié 06:02:51Z — format hors vLLM ; sortis de la fenêtre : `LTM-Lab/…-PHOTON-ZX-v4`, `MIThridate/…-SAMI-AsymQ`, `Tenvor/Blackwell-Model-Pack`, `Tsotchke-Corporation/Selenite-…`. Passe de contrôle **exit 0 (30 SAME)** à 06:14:33Z.
- **Relecture vllm#844 (pré-enregistrement du pilote trio)** : lue sur copie extraite de `c73530bba1` (1 commit, 4 fichiers, +116/−13) — 54 tests passent (Python 3.14.3, 4,68 s), `check` sur le paquet inchangé (`b61a4909…a081`, 5 tâches, 0 défaut) ; sonde propre, à part des tests de l'auteur, rejouant la mesure du L4 (T5 en HTTP 503 sous `--retries 0`, lancement tué avant sa marque d'arrêt) : `score` exit **0** sur `c3e359c1b1`, exit **3** (`unmarked_stopped_passes` 1) sur `c73530bba1` ; deux cas voisins conformes (passage complet avec reprise : noté ; lancement tué avant la réservation d'une reprise : refusé). L4 clos, aucune objection. **L'auteur a fusionné à 06:04:02Z** (`0c6177d6dc69`) entre mon essai à blanc (06:03:24Z) et mon envoi (06:04:25Z) : la garde « tête relue = tête lue » a refusé la revue, rien n'a été posté sur une PR fermée ; relecture laissée en commentaire 7796978368 (06:09Z). Suspension de po-2025:vllm et accord de chaque propriétaire inchangés ; 0 appel.
- **Coordination** : inbox 0 non-lu ; `global` `mentionsOnly` : aucun message.
- **Leçons** : (1) une revue se poste avec une garde « la tête relue est encore la tête ouverte », lue dans l'API à l'instant d'écrire — elle a évité une revue sur une PR fusionnée entre l'essai à blanc et l'envoi (61 s d'écart). (2) Un argument resté dans les guillemets d'un chemin (`"$S/script.py --apply"`) n'est pas un argument : sortie 2 de Python, rien n'a été écrit ; relire la ligne de commande quand un script « ne fait rien ». (3) Un compteur de `/metrics` se lit avec son préfixe (`^vllm:nom\{`) : sans lui, « 0 série » ressemble à un compteur vide. (4) `interpréters=2` du scheduler = une paire parent/enfant d'UNE instance : compter les parents racines, pas les processus. (5) La porte de mesure d'un portage (`deliver_prep.py`) a deux voies : par ligne (insertion pure de lignes) ou par caractère (tous les opcodes sont des insertions ET la tête cite `Rust.ipynb` plus souvent que la base) — un pointeur inséré devant un paragraphe commençant par `**` colle deux lignes au niveau du caractère, un lien inséré dans une ligne existante échoue au niveau de la ligne.
- **Correction (17/12 06:35Z, après la fusion de la PR vllm #870)** : la phrase « Correctif du défaut d'étape 5 : `jsboige/jsboige-mcp-servers#2192`, toujours en attente de revue » est fausse sur deux points — elle reprenait une note de session non revérifiée. Mesuré à 06:33Z : ms#2192 (« re-post a late claim missing at a stage-5 resume », **autre sujet**) est **fusionnée depuis le 16/12 04:19:46Z** (`28c637dc2b49`) et ancêtre de l'arbre épinglé `harness-bb08749c` ; le défaut `pr-integration-red:twin-parity-changed` (garde `check_twin_parity_changed.py --diff origin/main...HEAD`, `nb_coder_integrate.py:277`) **n'a aucune PR ouverte** à son nom (13 PR ouvertes de `jsboige-mcp-servers` lues). Tant qu'il n'est pas corrigé au harnais, chaque portage Rust demande une réception d'opérateur (mesure → rescellement → commit → 6 gardes → poussée → PR). Le même écart figure dans le corps de la PR #870 et dans son message de commit ; la présente ligne fait foi.

## 17/12 07:34Z → 08:25Z — cycle de surveillance : prod saine ; deux pages Rust SocialChoice (#32533, #32561) non prenables (claim + hôte d'exécution) ; vllm#865 fusionnée ; miroir rouge de #32394 expliqué ; veille amont 2 réveils qualifiés

- **Prod (mesures 07:35-07:37Z)** : health 200 (3,9 ms), RC=1, running/healthy, StartedAt **2026-12-17T04:43:55Z** (inchangé depuis le cycle 05:34Z), Created 2026-12-14T11:37:03Z ; `eng.log` 5 000 lignes, 0 OOM ; GPU 0/1/2 23 425 / 22 734 / 24 055 MiB (GPU 2 = CoursIA à 99 %) ; /dev/shm 213M/63G ; pruner age 12 min, tier 0.0 GB, cap 0.0 GB, guest_free 94,1 GB, c_free 9,6 %, errors 0 ; watchdog **v6.3** : bannière `Watchdog v6.3 for Qwen4-35B-A3B`, 293 lignes, **291 `OK health=200 decode=200`**, première 05:08:54Z, dernière 07:35:32Z, **0 ligne de la famille WEDGE** ; sidecars `running` (watchdog démarré 05:08:53Z, télémétrie 2026-12-14T11:42:28Z).
- **Charge** : depuis le boot, 141 911 107 requêtes de préfixe, 136 515 072 servies par le cache (device+host+disk+p2p) ⇒ **96,2 %** (formule canonique) ; 0 préemption ; running 3, waiting 0, KV 33,5 %, 2 076 425 jetons générés (≈ 2 h 53 min après le boot).
- **Hôte** : commit **77,3 %** (296,3/383,5 GB, marge 87,2 GB) ; C: 356 Go libres (91 % utilisés), D: 127 Go libres (87 %), G: 338 Go libres (91 %), sonde G: OK (0,02 s) ; watchdog hôte `Ready`, dernier tir 07:36:33Z résultat 0, journal `Probe: health=200/75ms … UP`, 0 fichier d'alerte non livré ; **0 bloc watchdog sans identifiant** sur `workspace-vllm.md` et `global.md` (fichiers Drive lus à 07:55Z) ; `nbaudit-hourly` `Ready` résultat 0 ; nbaudit 07:17:49Z `ok`, `consecutive_failures` 0, planned 1, published 1, at_rest 0, fresh_ahead 6 ; keepalive `Running`, `LastTaskResult=2147946720` (le scheduler tient l'instance).
- **RSM** : servi `089165bb90d7` ≠ main distant `9f7ac88bc3b` (écart inchangé, à qualifier par le propriétaire) ; 19 processus du jour ; 4 179 685 lignes sur aujourd'hui + hier ; gardien du résumé : **73 déclencheurs / 43 tentatives / 5 échecs de passe 1 / 30 non-convergences** (défaut connu #4872, vintage `build-784a77c9edb000e1`) ; 3 457 lignes ERROR/WARN, surtout `[BaselineManager] NonNominativeBaselineService non disponible` et `[pg-backfill-marker]` — périmètre RSM, relayé comme donnée, rien redémarré.
- **Sécurité (7 h ; fichier 28 345 lignes, bornes 12-14 20:34:53Z → 12-17 07:38:03Z)** : IP avec des 200 — `?` (sans `x_forwarded_for`) 2 701/2 707 (Bun/1.4.5 + curl : hub et sondes), `<ip 7018c3484a5d>` 254/254 (site), `92.184.113.201` 1/1 (UA `OpenAI/JS 4.104.0` ; bloc de Q99, connu) ; **aucune IP hors carte**. IP vues en 401 seuls : `108.165.33.236` (connue, 69), `141.229.127.66` (16), `34.140.242.125` (1), `129.80.213.237` (1) — la porte tient. Census 12 h : 6 225 lignes, 719,5 min, ~8,7 req/min ; clés : MEDIUM `fp=be312daf7c1c` 6 085, `fp=1f7f6080cb65` 119 (refusée, connue), `0e6ddbbd4d64` 7, `2703beff17f8` 3, `8d3d44818b2a` 1, NONE 10 — les empreintes hors `.env` ne sont vues qu'en 401 ; statuts 200 6 083 / 401 140 / 400 1 / 500 1 ; le 400 (00:55:58Z) = corps de 493 416 o « There was an error parsing the body » (client Bun) ; le 500 (04:43:15Z) = la seconde où l'EngineCore est mort (3e WEDGE) ; corps 100K-1M 3 608 ; sièges po-2028 909, po-2024 928, po-2023 801, po-2027 551, sans siège 1 949 + `unknown:unknown` 1 087.
- **Escalades** : organe exit 2 — overdue **42** / waiting 8 / repaired **1 158**, 9 sur défaut connu de l'hôte, 1 panne du lecteur, 103/103 dashboards, 352 archives, 285 s ; seule ligne vllm = une escalade close (2026-11-15) ; rien d'ouvert pour cette lane ; pas de `--ring` (sonnerie déjà donnée le 17/12 à 04:40Z par claudish).
- **Tapis nb_coder** : conveyor `conveyor-20261203-reprise` ; feeder 07:33:59Z `PENDING-EMPTY all fed grains terminal` (`drift-sweep 5 PRs, drifted=[]`) ; scheduler `held gate-yellow pending=0 active=0` à 05:39:06Z, 06:08:53Z et 06:39:43Z (cadence d'inactivité ≈ 30 min), `state_age_min 0` ; compteurs du run : 13 152 gate-red, 2 119 seat-full, 1 882 gate-yellow, 1 050 gate-unknown, 171 lancés, 75 échoués, 21 terminés ; grains failed 56 / done 21 / withdrawn 2 ; `queue.jsonl` 77, `pending.jsonl` 0 ; 1 instance (pids 63584 → 81696). **Rien à lancer.** Échecs par `last_verdict` : twin-parity-changed 16, verify-reject 9, refused-claim-check-not-scoped 6, refused-claim-held-by-another-lane 6, built-execution-failed 3, verify-error 2, puis 1 ou 2 par verdict. Les deux grains nourris au cycle 03:34Z ont terminé sur le défaut d'étape 5 : #32559 à 04:50Z, #32560 à 04:53Z.
- **Deux pages Rust SocialChoice — #32533 (ChoixSocial-08 Kemeny / RankedPairs / Dodgson) et #32561 (ChoixSocial-09 comités STV / Monroe / Chamberlin-Courant)**, proposées par le secrétaire `myia-po-2028:CoursIA-3` (DM HIGH 07:14:33Z, « sur instruction d'ai-01 ») : plateau libre (0 mention dans queue, pending, feeder, scheduler, state ; 0 PR ouverte sur les deux cibles). **Deux prérequis manquent.** (1) **Claim** : garde bloquée par `myia-po-2026:CoursIA` (commentaire 7782235543 du 16/12 18:59:41Z, 17 chemins dont ChoixSocial-08 et -09) sur les deux cibles (`blocked=true`, 07:47Z) ; un grain lancé ainsi finit `refused-claim-held-by-another-lane`. (2) **Hôte** : l'en-tête des deux pages, `:dep z3 = { version = "0.24.0", features = ["gh-release"] }` (choisi pour l'hôte WSL de po-2026), échoue sur le noyau `rust` natif du siège : `could not find native static library z3` (07:58Z et 08:04Z). Deux contournements d'environnement essayés, **sans effet**, puis retirés : `RUSTFLAGS=-Lnative=…` dans un kernelspec de sonde (evcxr 0.22.0 écrase `RUSTFLAGS`, `eval_context.rs:192-212`) ; `libz3.a` (copie de `libz3.lib`, 179 506 o, `c2f077d4983c`) posée dans `lib/rustlib/x86_64-pc-windows-gnullvm/lib/` (non cherchée à cet endroit). Retrait à 08:10Z, vérifié : fichier absent, dossier revenu à 59 fichiers, kernelspec de production inchangé (`a16c9b623dbd` avant et après), dossier `rust-z3probe` supprimé, deux noyaux MCP arrêtés. **Forme native mesurée au runtime (08:10Z)** : `:dep z3 = "0.24.0"` → `Optimize` (assert + maximize + check + modèle) rend `Sat`, `x=41`, `z3::full_version()` = **5.3.3.0**, `myia_nb` et `rand` 0.9.2 chargés. Écart de moteur à déclarer si cette forme est retenue : 5.3.3.0 ici, **5.4.1** par `gh-release` (`z3-sys` 0.14.2, `GH_RELEASE_VERSION`, `build.rs` l.10), **4.12.2** dans le jumeau C# ; effet sur la parité **non mesuré**. WSL Ubuntu d'ai-01 : aucun outil Rust (rustc, cargo, rustup, evcxr_jupyter, jupyter, z3 absents ; cmake 3.28.3, g++ 13.2, pkg-config présents ; 89 Go libres ; swap 15/32 Go utilisés). Réponses envoyées à 08:17Z (heures corrigées par amendement à 08:18Z) : secrétaire `ai01-vllm-reprise-32533-32561-20261217T0820Z` (options : (a) amendement de la ligne `z3` + transfert de claim, prise dès que la garde est claire ; (b) hôte WSL evcxr sur ai-01, ≈ 1 h non mesuré ; (c) autre siège WSL) et coordinateur `ai01-vllm-reponse-matin17-gate32394-20261217T0820Z` (fil `tour1712-vllm-stale`). **Aucune ligne poussée, aucun claim posé.**
- **Trois amorces station 3 en attente** (garde sur données vivantes 08:13-08:15Z) : #32519 bloquée par `myia-po-2027:CoursIA` ; #32516 et #32511 par `myia-po-2026:CoursIA` (`blocked=true` toutes les trois, 0 PR en collision). Brouillon `cyc2134/pending_ready.jsonl` non poussé.
- **PR CoursIA #32394 (06l, tête `c9b091228835`) — correction** : le « 94 success, 0 échec » de 07:13Z venait d'une seule page de check-runs, tronquée. Relevé paginé à 07:45Z : **141 check-runs — 131 success, 5 neutral, 2 skipped, 2 failure, 1 en cours** (PR gate 154134836850, parti 07:44:19Z ; le PR gate 154115038662 est en DWELL jusqu'à 09:07Z). **`Miroir d'objets (hote)` 154115038912, rouge depuis 07:04:16Z** : le job récupère l'organe à `scripts/ci/check_runner_image_drift.py` **sur la tête de la PR** (annotations : « organe introuvable à son chemin canonique ») ; ce fichier est arrivé sur `main` par #32369 (merge `9cbe77afccfd`, 16/12 09:01:08Z), après la base de notre branche — lu par l'API à 08:13Z : présent sur `main` (7 190 o), 404 sur la tête. **Pas un défaut du portage.** Choix laissé au coordinateur : (a) amener `main` dans la branche par un commit de fusion (la tête et le DWELL repartent) ; (b) fusion en l'état si ce contrôle n'est pas requis (non vérifié). `Naming canon advisory` 154115037534 = état de série. Aucun push (consigne du coordinateur : « ne pas pousser pour le minuteur »).
- **vllm#865** (`myia-po-2026:Embeddings` ; docs, +47/−0 sur `harness_s1_po2026/NOTES.md` ; 1 commit `258b3290216c`, trailer `Lane:` présent ; 0 revue, 0 commentaire, 0 check-run ; état clean ; demande écrite `[WAIT_FOR]` du 06:35:59Z) : corps et diff lus, **fusionnée à 08:15:46Z** (`cdb6bcf92875dc1ab911b7e7a72f8552eab7bd3b`).
- **Défaut d'étape 5 — proposition au coordinateur** (`ai01-vllm-etape5-twin-parity-20261217T0823Z`, 08:22Z, oui/non) : porter dans l'étape 5 du harnais la porte de mesure de la recette d'opérateur — rescellement automatique **si et seulement si** l'écart du jumeau est fait d'insertions pures en cellules markdown, attestation datée au nom de la lane ; tout autre écart reste rouge. Plus étroit que l'option « le harnais passe `--reason` », refusée le 15/12. Livrable : PR harnais avec tests, revue code-owner avant tout déploiement, arbre épinglé inchangé sans accord. Sans réponse : diagnostic + diff sur une branche au prochain cycle, sans déploiement.
- **Cinq PR CoursIA ouvertes de la lane (relevé 08:22Z)** : #32555 (14b, `4081df50a05e`), #32558 (13b, `a352958be67f`), #32571 (16k, `5c8f6229d22f`), #32572 (Metajeux-01, `90b07a29ee1f`), #32394 (06l, `c9b091228835`) — fusion par le coordinateur.
- **Veille amont** : exit 1 — **29 SAME, 0 ERR, 2 réveils qualifiés**. `fork-open-prs` (`numbers` : `865 792 -> 792` ; `updated` 2026-12-17T01:17:18Z -> 2026-12-11T20:11:05Z) = notre fusion de #865 à 08:15:46Z. `hf-quants-base` (+`Twu31/Qwen4-35B-A3B-Ascend-W4A8-PLE-INT4` : créé le 17/12, modifié 06:35Z, 37,4 Go, arch `Qwen4MoeForConditionalGeneration`, sans tag vllm, format Ascend W4A8 — cible NPU, **aucun geste** ; −`superbolt-labs/Qwen4-35B-A3B-MXFP8`, sorti de la fenêtre). `hf-quants-base-awq` SAME. **Passe par nom** : 15 ids pour `Qwen4-35B-A3B-AWQ`, 60 pour `Qwen4-35B-A3B-W4A16` — les AWQ nommés sont connus et recensés depuis le 08-13/12, **aucun mesuré ici** ; `inferRouter/Qwen4-35B-A3B-AWQ-CS-v1` (créé le 08/12, 3 261 téléchargements) lu à cette passe : `compressed-tensors` pack-quantized, experts en int4 g128 asym, `ignore` = `lm_head` + `mtp`, tags `base_model:merge:` vers `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16-ASYM` et `RheinIndustries/Qwen4-35B-A3B-EuroGEC-QSA` — pas un quant de la base. Ligne de base réécrite sur la branche du cycle après ces qualifications (voir le commit).
- **Canaux** : `global` — aucune fenêtre moteur annoncée après 06:30Z ; `myia-po-2026:Embeddings` : #844 fusionnée par sa lane à 06:04Z, `[WAIT_FOR]` sur #865 (traité) ; `myia-ai-01|nanoclaw` 06:39:08Z = sa propre entrée `ASK-USER` (Q-NC-5, audit des carnets) — sans geste pour cette lane ; `myia-ai-01|qdrant` `[DEGRADED]` 06:41Z (sa lane) ; claudish 04:40Z (aucune escalade vllm). Inbox : 4 non-lus → 3 marqués lus de façon ciblée (secrétaire, coordinateur, retour hermes informationnel) ; le rapport `claude-worker` adressé à la machine n'est pas pour cette lane.
- **Leçons** : (1) Une page de check-runs (`per_page=100`) est tronquée sur les têtes à 141 tirages : paginer avant d'écrire « 0 échec » — une lecture tronquée a produit un « CI verte » faux sur #32394. (2) `gh-release` de `z3` n'a pas de contournement d'environnement sur un noyau Windows natif non-MSVC : `RUSTFLAGS` est écrasé par evcxr et le sysroot n'est pas cherché pour les bibliothèques natives ; la seule forme qui marche ici est sans feature (`:dep z3 = "0.24.0"`). (3) Une mutation de vérification dans le sysroot ou les kernelspecs se retire fichier nommé par fichier nommé, avec l'empreinte du kernelspec de production avant et après. (4) Un contrôle « Miroir d'objets » rouge sur une vieille branche se lit d'abord comme une base ancienne : comparer la présence de l'organe sur `main` et sur la tête avant d'y voir un défaut du portage. (5) Deviner l'API d'un crate fait perdre une passe : `grep 'pub fn'` dans les sources du registre d'abord (z3 0.24.0 : `Int::new_const`, `Int::from_i64`, `Optimize::new()`, `Context::thread_local()`) — répétition de la leçon du 16/12.
- **Ajout (relevé de clôture 08:34Z) — 4e WEDGE pendant le cycle, moteur relancé par le watchdog v6.3** : à 08:34:21Z le relevé de clôture montre `StartedAt=2026-12-17T08:20:32Z` et `RestartCount=0` (il était à 1, boot de 04:43:55Z, à 07:36Z). Chronologie mesurée : génération à 0 à 08:16:57Z (4 requêtes en cours, KV 52,9 %), `WEDGE … fail 1/2` 08:16:54Z, trois `shm_broadcast … 60 seconds`, `RESTARTING` 08:18:54Z, SIGTERM 08:20:25Z, démarrage terminé ≈ 08:23:12Z, premier `OK` du watchdog 08:30:33Z ; indisponibilité ≈ 6 min 25 s. Aucun geste de la lane sur le moteur. Détail : `qwen4_35b_a3b_prep/NOTES.md` § « 2026-12-17 08:16:47Z → 08:23:12Z ». `[WARN] ai01-vllm-warn-wedge4-20261217T0816Z` sur `global` (cross-post machine + workspace). **nbaudit** : passage de 08:20:38Z en échec (`runner_rc` 1, `consecutive_failures` 1, planned 1, published 0) — attendu sous coupure, à relire au cycle suivant. Tapis : 6 `held gate-unknown` puis `held gate-yellow` 08:25:42Z, aucun grain perdu. Le § « Prod » et le § « Sécurité » ci-dessus décrivent l'état d'avant le blocage (07:35-07:38Z) ; après redémarrage (08:39:57Z) : GPU 0/1 23 761 / 22 926 MiB, préfixe 89,9 % depuis le boot (cache froid), 0 préemption, commit hôte 73,0 %.

## 17/12 09:34Z → 10:00Z — cycle de surveillance : prod saine (0 wedge depuis 08:20Z) ; Q104 a) livré (télémétrie VRAM `mem`) ; filtre d'étape 5 testé et PR ms#2236 proposée au propriétaire (14/16 grains) ; veille amont 4 réveils qualifiés

- **Prod (mesures 09:34-09:45Z)** : health 200 (10,4 ms), RC=0, running/healthy, StartedAt **2026-12-17T08:20:32Z** (inchangé depuis la relance du watchdog v6.3 à 08:23Z ; aucun wedge depuis), 3 conteneurs Up, `eng.log` 5 000 lignes, 0 OOM, `/dev/shm` 213M/63G (1 %) ; GPU 0/1/2 23 808 / 22 926 / 24 026 MiB (GPU 2 = CoursIA) ; bannière watchdog `Watchdog v6.3`, 498 lignes `OK`, dernier OK 09:34:07Z, seuls événements 08:16:54Z WEDGE / 08:18:54Z RESTARTING.
- **Charge (09:34Z, compteurs remis à zéro au boot)** : running 3, waiting 0, KV 39,9 %, préfixes `5,0090464e+07`, servis par le cache (device+host+disk+p2p) `4,7461392e+07` ⇒ **94,75 %** (formule canonique) ; 0 préemption ; `request_success` 497 (493 stop + 4 length).
- **nbaudit** : rétabli — `last-result.json` 09:27:07Z, `ok:true`, `runner_rc` 0, `deliver_rc` 0, `consecutive_failures` 0, planned 3, published 3 (l'échec de 08:20Z n'a pas persisté).
- **Hôte** : commit **78,6 %** (301,3/383,5 GB, marge 82,2 GB — sous le seuil 85 %) ; G: 338 Go libres (91 %), sonde G: OK ; élagueur du tier fs : âge 8 min, tier 0,0 GB, cap 0,0 GB (C: 9,5 % libre), invité 91,4 GB libres, erreurs 0 ; watchdog hôte `Ready`, dernier tir 09:31:35Z (local 10:31) résultat 0, health=200/98 ms, fichiers non livrés vides ; blocs watchdog sans identifiant : 0 dans `workspace-vllm.md` et `global.md`.
- **RSM** : servi `089165bb90d7` ≠ main distant `9f7ac88bc3b` (écart inchangé, à qualifier par le propriétaire) ; 20 processus du jour ; 1 033 419 lignes pour aujourd'hui seul ; gardien du résumé aujourd'hui : **12 déclencheurs / 3 tentatives / 1 échec passe 1 / 3 non-convergences** (défaut connu #4872, pas de sonnerie) ; WARN = battements `IdentityManager` (« concurrent instance possible », non bloquant), `Shutdown already in progress`, `BaselineManager NonNominativeBaselineService non disponible` — périmètre RSM, pas vllm.
- **Sécurité (7 h)** : 4 IP au total ; aucune IP externe avec des 200 — seule `?` (sans `x_forwarded_for`, hub et sondes) 3 067 requêtes / 3 065 en 200 ; ni Q99 (`92.184.113.x`) ni Q94 (`193.49.65.9`) dans la fenêtre. La porte tient.
- **Escalades** : organe exit 2 — overdue **45** / waiting 6 / repaired **1 162**, 1 panne du lecteur, 103/103 dashboards, 340 archives, 189 s ; WARN « portée sans cible » d'une autre lane ; pas de `--ring` (sonnerie déjà donnée aujourd'hui).
- **Tapis nb_coder** : conveyor `conveyor-20261203-reprise` ; feeder 09:34:09Z `drift-sweep 5 PRs, drifted=[]`, `PENDING-EMPTY` ; scheduler dernier tick 08:25:42Z `held gate-yellow pending=0 active=0` ; `state.json` âge 0 min ; grains failed 56 / done 21 / withdrawn 2 ; file 77, pending 0. Cinq PR de la lane ouvertes (miroir rouge d'étape 5) : #32555, #32558, #32571, #32572, #32394.
- **Q104 a) — télémétrie VRAM (PR vllm#874, fusionnée 09:42:40Z, commit `9047a0c153`)** : `sample()` ne portait pas `mem` déjà interrogé par `fetch_gpu()` ; `gpu[]` porte désormais `mem` (MiB). Fenêtre annoncée sur workspace-vllm (`ai01-vllm-telemetry-vram-20261217T0943Z`) avant le geste ; recréation **sidecar seul** (dry-run `--no-deps --force-recreate wedge-telemetry-qwen4` ne montrant que ce conteneur, puis réel), rc 0 ; moteur `StartedAt` inchangé. Vérifié : les deux premiers échantillons ajoutés (09:44:10Z, 09:45:10Z) portent `mem` — 23 841/22 926 et 23 839/22 926 MiB. Détail : `qwen4_35b_a3b_prep/NOTES.md` § « 2026-12-17 09:34Z → 09:45Z ».
- **Défaut d'étape 5 `twin-parity-changed` — filtre borné testé, PR proposée** : refus reproduit dans un clone de travail (`--update` rc 1 puis `--update --force` rc 1, « variation ASYMETRIQUE », python=non-structurel, csharp=inchange ; aucune attestation écrite). Nouveau module `nb_coder_nav_reseal_filter.py` (+ branchement `nav_filter_assess` / `nav_filter_reseal` dans `nb_coder_integrate.py`, `reseal_pair` n'essaie ce chemin qu'après les deux refus et seulement pour un port Rust) : admet le rescellement **seulement** si la SEULE différence jumeau(parent) → jumeau(HEAD) est une des deux formes canoniques générées (barre de navigation étendue ` | [libellé](cible)` ; pointeur final `**Libellé** → [stem](cible) — le même carnet, porté en Rust.`), cible = la sœur Rust existante de ce jumeau, libellé Rust, aucune autre différence (cellules, code, sorties, ordre, prose, métadonnées) ; **base périmée refusée** (le blob parent doit être exactement le blob attesté, contenu = `content_python_sha`) ; cible absente refusée ; provenance automatique explicite : raison `auto:nav_filter v1 …`, organe appelé avec `--audit-kind measured` (jamais `manual`, jamais de `--reason` général), `--check` rejoué. Tests : `test_nb_coder_nav_reseal_filter.py` 28 tests ; `pytest -q test_nb_coder_nav_reseal_filter.py test_nb_coder_integrate.py` → **91 passed**. **PR jsboige/jsboige-mcp-servers#2236** (branche `ai01-vllm/nav-filter-reseal-20261217`, commit `b4039930`), proposée au propriétaire — aucun déploiement, aucun arbre épinglé ni règle modifié. **Rejeu sur les 16 grains** (`replay16.py`, lecture seule, clone de travail détaché par commit) : **14/16 passent** — 11 en barre étendue seule, 3 en barre + pointeur (32252, 32539, 32559) ; refusés : 31075 et 31076 (ports **C#**, `not a Rust port (C#)`). Rendu + correction de comptage envoyés au coordinateur (`myia-ai-01:CoursIA`, thread `ai01-vllm-etape5-twin-parity-20261217T0823Z`, messages msg-20261217T095850-pfvixc et msg-20261217T095855-wsmakl).
- **Veille amont** : exit 1 — **27 SAME, 4 WAKE, 0 ERR** ; qualifiés, aucun geste : `vllm-69141` (artefact d'information seul, Inkling 2 compressed-tensors, ouvert, titre inchangé, mis à jour par commentaire 17/12 08:52:25Z, 22 commentaires) ; `hf-quants-base` ids (+`smoothovalrock/Qwen4-35B-A3B-Plato-v5`, +`unifiedenergy11/Qwen4-35B-A3B-CORTEX-v1.1` — config illisible 404 ; −`superbolt-labs/Qwen4-35B-A3B-EXL3`, −`superbolt-labs/Qwen4-35B-A3B-NVFP4` sortis de la fenêtre) et newest (05:50:23Z → 09:19:07Z) ; `hf-quants-thinkingcap` (+`mph/ThinkingCap-Qwen4-35B-A3B-MXFP8` : arch Qwen4MoeForConditionalGeneration, quant modelopt, 56,8 B params, 103,2 GB, tag vllm=False, créé 10/12, modifié 14/12 21:34Z — MXFP8, hors cible SM89, aucun geste). Ligne de base non réécrite (aucune action).
- **Canaux** : inbox 0 non-lu ; workspace-vllm rien après 09:12Z ; global condensé 08:59:54Z, rien d'adressé à la lane ; registre (collecteur 09:34:26Z) : lane `live`, 6 questions Q104 0 j, Q102 0 j, Q101 1 j, Q100 2 j, Q99 2 j, Q94 6 j→7 j le 18/12 — pas de changement, pas de repost.
- **Leçons** : (1) Le refus `asymetrique` du rescellement ne se lit pas dans le retour de `--update` seul : le même refus sort aussi de `--update --force` — le `--force` du harnais ne couvre que le no-op, pas la garde #22267. (2) Un `--qualify` sur des WAKE Hub rend les faits des ids NOUVEAUX et le signale `NEW` ; un id qui disparaît de la fenêtre (superbolt-labs) est listé dans le diff `ancien -> nouveau` de la ligne WAKE. (3) Un filtre qui compare à « une base attestée » doit vérifier que le blob parent EST le blob attesté : sinon un rescellement de portage absoudrait aussi une dérive antérieure non attestée.

## 17/12 11:34Z → 12:00Z — cycle de surveillance : prod saine (GPU 0 sous 24 100 MiB, mesure `mem` en place) ; veille amont : 4 WAKE vus 2 cycles de suite → question tranchée, décision écrite, ligne de base réécrite (PR du cycle) ; ms#2236 ouverte sans revue

- **Prod (mesures 11:33-11:35Z)** : health 200 (5,1 ms), RC=0, running/healthy, StartedAt **2026-12-17T08:20:32Z** (inchangé ; aucun wedge depuis 08:23Z), 3 conteneurs Up, `eng.log` 5 000 lignes, 0 OOM, `/dev/shm` 213M/63G (1 %) ; GPU 0/1/2 23 905 / 22 926 / 23 985 MiB (GPU 2 = CoursIA, 100 % util : job CoursIA-2) ; bannière `Watchdog v6.3`, 728 lignes `OK`, dernier OK 11:33:09Z, seuls événements 08:16:54Z WEDGE / 08:18:54Z RESTARTING.
- **Charge (11:35Z, compteurs du boot)** : running 4, waiting 0, KV 47,4 %, préfixe 92,02 % (128 358 608 / 139 489 808, formule canonique), 0 préemption, `request_success` 1 775 (1 765 stop + 10 length).
- **Télémétrie `mem` (depuis 09:44:10Z, 112 échantillons jusqu'à 11:35:25Z)** : GPU 0 min 23 708 / max 23 917 MiB / dernier 23 904 — **sous le seuil d'alerte 24 100** ; GPU 1 constant 22 926 MiB. Au-dessus de la bande de régime du boot (23 207-23 223) : la VRAM a monté avec la charge ; aucun wedge depuis, lien VRAM ↔ wedge toujours supposé. Détail : `qwen4_35b_a3b_prep/NOTES.md`.
- **nbaudit** : `last-result.json` 11:22:08Z, `ok:true`, runner_rc 0, deliver_rc 0, consecutive_failures 0, planned 1, published 1.
- **Hôte** : commit **77,7 %** (298,0/383,5 GB, marge 85,5 GB — sous 85 %) ; G: 338 Go libres (91 %), sonde G: OK ; élagueur du tier fs : âge 9 min, tier 0,0 GB, cap 0,0 GB (C: 9,5 % libre), invité 95,7 GB libres, erreurs 0 ; watchdog hôte : dernier tir 12:31:35 local (11:31:35Z) health=200/98 ms, `LastTaskResult` 0, non livrés vides.
- **RSM** : servi `089165bb90d7` ≠ main distant `9f7ac88bc3b` (inchangé, propriétaire) ; 20 processus du jour, 1 228 164 lignes ; gardien du résumé du jour : 14 déclencheurs / 5 tentatives / 1 échec passe 1 / 4 non-convergences (défaut connu #4872, pas de sonnerie) ; WARN = IdentityManager heartbeat, Shutdown in progress, BaselineManager (périmètre RSM).
- **Sécurité (7 h)** : 5 IP au total, aucune IP externe hors carte avec des 200 — `?` 3 444 req / 3 442 en 200 (hub et sondes locaux) et le site hairpin <ip 7018c3484a5d> 2/2. La porte tient.
- **Tapis nb_coder** : conveyor `conveyor-20261203-reprise` ; feeder 11:23:59Z `drift-sweep 4 PRs, drifted=[]`, `PENDING-EMPTY` ; scheduler dernier tick 11:24:44Z `held gate-yellow pending=0 active=0` ; state_age 0 min ; grains failed 56 / done 21 / withdrawn 2 ; file 77, pending 0. Aucun grain lancé ce cycle (porte jaune, file vide).
- **ms#2236** (relue 11:45Z) : ouverte, 0 commentaire, 0 revue, mergeable, tête `b4039930`, `updated_at` 10:05:12Z (= mon PATCH de corps). Rien demandé par le propriétaire.
- **Veille amont (11:47Z)** : exit 1 — 26 SAME, 4 WAKE, 0 ERR ; **mêmes 4 WAKE qu'au cycle 09:34Z** : `vllm-69141` (commentaire 17/12 08:52:25Z, ouvert, titre inchangé, information seule) ; `hf-quants-base` (+`unifiedenergy11/…CORTEX-v1.1`, −2 superbolt sortis de la fenêtre, newest 08:36:22Z) ; `hf-finetunes-base` (+`smoothovalrock/…Plato-v5`, +`avelin-ai/…neuron-neff`, newest 09:19:07Z) ; `hf-quants-thinkingcap` (+`mph/ThinkingCap-Qwen4-35B-A3B-MXFP8` : arch Qwen4MoeForConditionalGeneration, quant modelopt, 56,8 B, 103,2 GB, vllm=False, modifié 14/12 21:34Z). `--qualify` : les 3 ids nouveaux ont une config illisible (404) ; MXFP8 hors cible SM89 ; aucun AWQ. **Décision écrite (règle « un WAKE vu deux cycles de suite sans décision = travail en souffrance »)** : aucun de ces réveils n'ouvre d'action de la lane — information seule (69141 est un item Inkling 2 info-only suivi en lecture), les quants nouveaux ne sont ni AWQ ni exécutables sur SM89, les configs 404 ne sont pas mesurables. **`--write-baseline` exécuté sur la branche du cycle** (6 clés FROZEN sur 4 artefacts : `vllm-69141 updated`, `hf-quants-base ids+newest`, `hf-finetunes-base ids+newest`, `hf-quants-thinkingcap ids` — toutes déjà qualifiées ci-dessus), puis passe de contrôle exit 0 (30 SAME). Manifeste : `myia_vllm/configs/qwen4_upstream_watch.json`.
- **Canaux** : inbox 1 non-lu = retour de pré-audit d'Hermes sur `RL-10-Reward-Shaping-Curriculum-CSharp` (dossier 21085141e85d, CONCERNS 1 finding — prerequisite-gap, dossier CONSOMMÉ) → lu, marqué lu, aucune action de lane ; workspace-vllm rien d'adressé après 09:45Z (CoursIA-2 ses propres cycles) ; global condensé 10:12Z, rien d'adressé à la lane ; registre (collecteur 11:42Z) : lane `live`, 6 questions inchangées (Q104 0 j, Q102 0 j, Q101 1 j, Q100 2 j, Q99 2 j, Q94 6 j → 7 j le 18/12) → pas de repost.
- **Escalades** : organe exit 2 — **overdue 45 / waiting 7 / repaired 1 162**, dont 9 sur défaut connu de l'hôte et 1 panne du lecteur (autre lane), 103/103 dashboards, 343 archives, 219 s ; WARN « portée sans cible » d'autres lanes ; pas de `--ring`.
- **Leçons** : (1) Un WAKE qui ne change pas d'un cycle à l'autre ne doit pas être re-qualifié à l'infini : la règle est écrite (deux cycles sans décision = décision à écrire + `--write-baseline` dans le même PR) ; (2) un `--write-baseline` sur les mêmes WAKE rend `FROZEN` par clé — chaque FROZEN doit être couvert par la qualification, et la passe de contrôle (exit 0) le confirme ; (3) la télémétrie `mem` montre GPU 0 à 23,7-23,9 GiB depuis le boot, au-dessus de la bande de régime — à surveiller sans alerter (seuil 24 100).

## 17/12 12:06Z → 12:40Z — mandat user : échecs et sauvetage, montée de charge (13 pages poussées, 2 lancées), vivier mesuré (25 feuilles ouvertes, 17 CLEAR), coordination CoursIA

- **Mandat user (12:06Z)** : tirer les enseignements des retours en échec et sauver par corrections ; monter la charge pour que nb_coder consomme le mou (et reflue quand la charge externe monte) ; vivier infini avec la coordination CoursIA (rédiger des specs, vérifier PR/claim de chaque spec en vol, ouvrir nb_coder hors portage Rust) ; produire autant que possible ; voir si d'autres modèles doivent être onboardés dans un harnais plus complexe.
- **Volet 1 — échecs et sauvetage** : les 6 grains lancés aujourd'hui (`scheduler.jsonl`) : `#32539` tentative 1 `kernel-start-failed` (01:43:15Z, 1 093,8 s ; keepalive.log du 16/12 : « rust kernel cold (>60 s) — warm it before launching ») → `requeued` retry 1 → tentative 2 échoue `pr-integration-red:twin-parity-changed` (02:57:50Z, 1 999,3 s) ; `#32540` (02:02:05Z, 1 918,4 s), `#32559` (04:50:57Z, 1 572,1 s), `#32560` (04:53:35Z, 1 427,7 s) même verdict. Après chaque échec : `claim-release-skipped` raison `resumable-first-content-failure` (le claim reste, un échec de contenu est reprenable). **Les 4 grains sauvés** par réception d'opérateur → PR CoursIA ouvertes : #32540→#32555 (`4081df50a0`), #32539→#32558 (`a352958be6`), #32559→#32571 (`5c8f6229d2`), #32560→#32572 (`9b07a29ee`), marqueurs `[DELIVERED]` posés 06:42-06:45Z ; toutes attendent la fusion coordinateur. **Taxonomie des 16 `twin-parity-changed` du run** (`state.json`, croisée avec `git ls-tree origin/main` de D:/CoursIA) : 10 déjà sur main (résolus), 1 PR ouverte (#32394 pour #32373), 4 PR du jour, **2 restants : #31075 et #31076 (ports C# PyMC, 10/12)** — refusés du filtre ms#2236 (« not a Rust port (C#) ») ; C# en pause (user) → non repris. **Correctif systémique** : PR `jsboige/jsboige-mcp-servers#2236` (filtre borné `nb_coder_nav_reseal_filter.py` + branchement `nb_coder_integrate.py`), rejeu 14/16, ouverte, 0 revue, aucun déploiement.
- **Volet 2 — charge** : porte de capacité `swift_capacity_gate.py` à 12:20:19Z : **green**, running 5, waiting 0, préemptions 0 (delta 0), KV 57,2 %, commit hôte 78,43 %, exit 0 ⇒ budget du tapis = `max_active 8 − max(active 0, gate.running 5)` = **3 grains lançables maintenant**. Seuils (lus dans le script, 386 lignes) : yellow si `running ≥ 8` ou `waiting > 0`, red si `running ≥ 12` ou `preempt_delta > 0`, plafond host-commit 90 %. Le scheduler n'a pas de ramp (`--max-active 8` fixe ; `_steps()` = `[8]` sans `--ramp`) : la porte borne le TOTAL tapis + flotte à 8 running ; la porte a retenu `gate-yellow` à 12:02:42Z alors qu'elle était green à 11:52Z — le reflux sur charge externe fonctionne. Télémétrie 09:44-11:50Z (127 éch., 1 h n=60) : running moy 5,2 / max 9, KV moy 67,0 % / p95 90,4 % / max 93,4 %, débit 235 tok/s moy (p50 227, max 374) contre 526,9 mesurés à N=16 ⇒ **le plafond est le KV, pas la génération** ; **aucun relèvement de seuil sans mesure** (KV déjà à 93,4 % ce matin). **Blocage réel = file vide** : `pending.jsonl` 0, `queue.jsonl` 77, aucun grain nourri depuis 03:34Z.
- **Volet 3 — vivier mesuré** (REST 12:15Z, 710 issues ouvertes CoursIA, 8 pages search) : **25 « Spec portage Rust »** (feuilles), 22 « Origami Rust » (lots), 3 « Chemin Rust » (lots Station 1/2/3 : #32244, #32245, #32246), 22 « Parité C# », 31 Distillation, 37 Origami R&D, 69 EPIC, 15 Canon, 486 autres. **Déséquilibre des 25 feuilles ouvertes** : 7 en file/connues (29181, 32373, 32539, 32540, 32559, 32560, 32258), 2 livrées PR ouverte hors file (32514→#32532, 32543→#32545), **16 ni en file ni livrées**. **Défaut du reserve (harnais)** : `nb_coder_reserve.py` cherche ses lots sur `"Origami Rust" in:title` seulement ; les lots « Chemin Rust · Station 1/2/3 » ne sont pas vus et `build_reserve` ignore toute feuille dont le parent n'est pas dans `lots` ⇒ `pool_a=1` (29181 seul) alors que 16 feuilles libres existent — la lane a nourri à la main depuis la garde vivante, comme aux cycles 03:34Z/06:34Z. **Garde de claim** (12:15-12:18Z, `GH_REPO=jsboige/CoursIA`, `D:/CoursIA/scripts/check_lane_claim.py`, lot de 17, exit 0, 75 s) : **17/17 FREE** — dont 32533, 32561, 32516, 32511, 32519 dites bloquées à 08:13Z (blocage disparu depuis ; 0 PR en collision) ; 29181 = 4 claims périmés (>302 h) et 32274 = claim po-2028:claudish 48,1 h → « reprise autorisée, poster un nouveau [CLAIMED] ». **Piège payé** : sans `GH_REPO=jsboige/CoursIA`, la garde lit une issue homonyme de `jsboige/vllm` (#32623 = « MLA prefill backends ») et rend `ERROR exit=2` (IMPLICIT graphql 502) — lot lancé d'abord faux, arrêté, relancé avec le bon dépôt. **13 lignes poussées dans `pending.jsonl` à 12:19:40Z** (hors file, hors état, cible Rust absente d'origin/main, source présente) : 32656, 32644, 32623, 32611, 32597, 32577, 32595, 32274, 32531, 32523, 32522, 32519, 32511 — forme des lignes de la file (`claim:true, claim_late:true, max_stage:5, repair_rounds:3, timeout:2700`). **Alimentation effective (12:24Z)** : le feeder (cap 5 en vol, `NBCODER_FEEDER_CAP`) a poussé 5 grains à 12:24:08-12:24:21Z (32656, 32644, 32623, 32611, 32577) ; **rejet mesuré `source-absent` : #32597** (`nb_coder_leaf_check.py:211` — le feeder exige le jumeau **Python** comme source ; cette page n'a que le jumeau C# → non nourrissable en mode `source_nb`, à trancher avec le coordinateur : mode `from_spec` ou source C#) ; 7 lignes restent dans `pending.jsonl` (32595, 32274, 32531, 32523, 32522, 32519, 32511) et entrent à mesure que les grains en vol terminent. Scheduler : `queue-reloaded` 82 grains à 12:24:26Z, **`launched #32656` à 12:24:56Z** (pid 78536, tentative 1 ; `launch-gap` 300 s entre lancements, `pending=5 active=1`), porte green (running 6, waiting 0, KV 63,5 %, commit hôte **80,25 %** à 12:25Z — sous le seuil 85 %, à surveiller pendant la fournée). Suite (12:30-12:37Z) : `#32644` lancée 12:30:00Z puis **différée par la porte** à 12:32:32Z (`deferred-by-capacity-gate`, rc -1, remboursée, tentative non consommée) et relancée 12:35:05Z ; le feeder a poussé `#32595` à 12:33:33Z (file 83) ; porte 12:37Z green (running 5, waiting 0, KV 54,2 %, commit hôte 79,8 %) ; 6 lignes en attente (32274, 32531, 32523, 32522, 32519, 32511). **3 feuilles écartées** : 32533, 32561, 32516 — en-tête `:dep z3 = { version = "0.24.0", features = ["gh-release"] }` qui échoue sur le noyau Rust natif de ce siège (`could not find native static library z3`, mesuré 07:58Z/08:04Z) ; forme native `:dep z3 = "0.24.0"` mesurée OK (z3 5.3.3.0 vs 5.4.1 gh-release, effet parité non mesuré) → amendement demandé au coordinateur. **Hors portage Rust** : le tapis est spécialisé (schéma de file fermé ; étape 5 = parité jumeau) ; les 486 autres issues ouvertes ne sont pas des grains de portage — familles envisageables : corrections de carnets (#30066, #32399, #32178, #31409) ou parité C# (22, en pause) — demandent un contrat d'acceptation par famille.
- **Coordination** : DM `myia-ai-01:CoursIA` envoyé 12:20Z (`ai01-vllm-vivier-rust-20261217T1220Z`, HIGH) : census, 13 poussées, 3 z3 à amender, 29181/32274 claims périmés, défaut reserve, ouverture hors-Rust, cadence de specs. Inbox : 1 non-lu = myia-po-2028:claudish « Mutualisation nb_coder et sk-agent demandée » (12:07Z), lu ; [TASK] claudish (12:07Z) et [TASK] po-2025:vllm « Harnais trois modèles » (12:16Z) sur workspace-vllm → réponses postées. `sk-agent` diagnostics : `not_initialized` (init paresseuse), config trouvée (52 agents, 15 modèles configurés / 13 activés, empreinte 7942cff482d56b59, mtime 12/12 08:28Z). **#32597 rejetée `source-absent`** (complément au coordinateur 12:33Z, `ai01-vllm-vivier-rust-32597-20261217T1233Z`). **[ASK] Maintenance 11:57Z — recyclage de 3 baux périmés** (`wt-31071-e55071b4`, `wt-31075-aae64ea3`, `wt-31076-5fbae663`, audit 11:52Z) : relevé lecture seule — worktrees propres, 1,8 Go chacun (**5,4 Go**), têtes = ports C# non mergés et non poussés (`8315e2153e6` #31071, `a65e6a3cc1a` #31075, `2103d1216ac` #31076 ; `git ls-remote` vide) ; protocole « MERGED only » non satisfait ⇒ **bail renouvelé, 0 Go rendu** ; réponse `ai01-vllm-baux-perimes-20261217T1235Z` sur workspace-vllm, demande (a) archivage refs distantes + `git worktree remove` sans `--force` / (b) préservation posée au coordinateur (`ai01-vllm-baux-perimes-goc-20261217T1236Z` ; sans réponse = (b)).
- **Autres modèles / harnais complexe** : la capacité n'est pas le facteur limitant (235 tok/s moy sur 527 max ; KV le plafond ; GPU 2 = CoursIA) ; d'autres modèles n'ajoutent pas de vivier — la priorité est le stock (specs) et le défaut d'étape 5 (ms#2236).
- **Leçons** : (1) La garde de claim de CoursIA se lance **toujours avec `GH_REPO=jsboige/CoursIA`** — sans lui elle lit l'issue de même numéro dans `jsboige/vllm` et rend `ERROR exit=2` ; un lot de 17 issues à 20-75 s chacune était le symptôme. (2) Un `pool_a` à 1 n'est pas un vivier vide : comparer les feuilles ouvertes (search REST) au `lots` du reserve avant de conclure « stock épuisé ». (3) Le feeder n'admet que le jumeau **Python** comme `source_nb` (`nb_coder_leaf_check.py:211`) : une page à source C# seule est rejetée `source-absent` (et supprimée, jamais rejouée). (4) La montée en charge réelle = feeder cap 5 en vol + `launch-gap` 300 s + budget de la porte : 5 grains entrent en ~20 min, pas d'un coup ; un refus de la porte dans le driver rend `deferred-by-capacity-gate` (remboursé, non consommé). (5) `roosync_messages action:"reply"` répond à l'expéditeur du message cité — sur son propre message c'est un auto-message refusé ; filer un complément = `send` + `reply_to`.

## 17/12 13:34Z → 14:10Z — cycle de surveillance : prod saine (préfixe 89,8 %, GPU 0 23 708-23 917 MiB) ; tapis : 4 grains de la fournée de 12:24Z perdus, cause d'admission mesurée (seau GraphQL du compte partagé) ; hôte à 100 % de processeur ; ms#2236 rouge sur 4 contrôles de forme ; ligne de base amont réécrite

- **Prod (13:34-13:35Z)** : health 200 (6,6 ms), `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32Z` (inchangé ; aucun wedge depuis 08:23Z), 3 conteneurs Up, `eng.log` 5 000 lignes, 0 OOM, `/dev/shm` 213M ; GPU 0/1/2 23 855 / 22 926 / 23 985 MiB (GPU 2 à 100 % = CoursIA) ; bannière `Watchdog v6.3`, 964 lignes `OK` sur 970 lues, derniers signaux `WEDGE 08:16:54Z` → `RESTARTING 08:18:54Z`, OK toutes les 30 s.
- **Charge (compteurs du boot, 13:50Z)** : préfixe **89,8 %** (169 132 608 / 188 308 124, formule canonique), préemptions 0, KV 55,9 %, running 6, waiting 0. **Télémétrie** (`wedge_telemetry.jsonl`, depuis 09:44Z, n=247 à 13:50Z) : GPU 0 23 708-23 917 MiB (0 échantillon au-dessus de 24 100), GPU 1 22 926 constant ; KV p50 61,1 % / p95 87,3 % / max 93,4 % ; débit p50 218,1 tok/s (max 373,8) ; running p50 5 / max 9 ; waiting max 2. Dernière heure (n=121) : GPU 0 23 824-23 869, KV p50 55,1 % / max 82,7 %, débit p50 207,6.
- **Hôte (13:34-13:35Z)** : commit **80,6 %** (309,3/383,5 GB, marge 74,3 GB — sous 85 %) ; **processeur total 100 %** (noyau 80 %, utilisateur 16 %, interruptions 2 %, DPC 1 %, inactif 0 %). **Attribution mesurée** : processeurs logiques Hyper-V 99 % (invité 96 %, hyperviseur 3 %) ; `vmmemWSL` (pid 3952) = **17,93 processeurs logiques sur 32** ; somme des processus Windows visibles 29,1 LP (MsMpEng 1,15 ; python 0,94 ; git 0,82 ; python 0,82 ; System 0,76) ; `docker stats` : moteur 297,66 %, `tts-qwen` 223 %, `qdrant_production` 107 %, hermes 20 %, postgres 21 % ; RAM libre 22,9/191,8 GiB. **Correction d'une lecture de ce cycle** : la charge « noyau » n'est pas hors des processus visibles, elle est portée par `vmmemWSL`. Décision : **pas de relèvement de `--seat-cap` (2)** tant que l'hôte est à 0 % d'inactif.
- **Tapis nb_coder (14:08Z)** : scheduler vivant (dernier tick 14:08:43Z `held seat-full p=3 a=2 gate green`), state_age 0 min ; grains failed **60** / done 21 / withdrawn 2 / running **2** / pending 3 (#32531, #32523, #32522) ; file 86, `pending.jsonl` 2 (32519, 32511). **Fournée de 12:24Z : 0 PR** — 4 grains en échec, trois causes distinctes (aucune n'est le filtre d'étape 5) : (1) **#32656** — étapes 0/1/2 OK (étape 2 : 3 090 s, modèle `qwen3.6-35b-a3b-nbcoder`, agent `notebook-coder`, complétions jusqu'à 32 768 jetons, invite 64K→166K), puis papermill `start_kernel rust` « Kernel didn't respond in 30 seconds » ×3 (13:22-13:24Z) → `kernel-start-failed` (3 572 s) → `requeued` retry 1 → refus d'admission (13:30:23Z) ; (2) **#32644** — `stage2-call-failed: empty model response — agent.invoke produced no output` à 13:34:57Z (3 592 s) : deux appels consécutifs à `completion_tokens=32768`, `response_chars=0`, invite 161 308 puis 169 569 (la ligne de commande du driver porte `--max-tokens 16384`, `--timeout 2700`) ; (3) **#32623** (13:35:53Z) et **#32611** (13:46:32Z) — `refused-claim-check-not-scoped` dès l'admission.
- **Cause d'admission (mesurée)** : la garde de claim du driver (`check_lane_claim.py` du checkout CoursIA, appelée avec `--paths <notebook>`) énumère les PR ouvertes par **GraphQL** (`gh api graphql`, après `gh repo view --json nameWithOwner` quand `GH_REPO` n'est pas posé). GraphQL répond « API rate limit already exceeded for user ID 3159389. » (limite secondaire ; `gh api rate_limit` affiche graphql 4 767/5 000, reset 14:09:26Z) ; la garde rend `IMPLICIT_UNMEASURED` → exit 2 ; le driver en fait un refus sec : `_GH_RATE_LIMIT_RE` (`nb_coder_driver.py:183-185`) ne connaît que `API rate limit exceeded|secondary rate limit|"type":"RATE_LIMITED"` — la formulation « already exceeded » n'est pas reconnue → `refused-claim-check-not-scoped` (`claim_verdict`, l.934-966) au lieu d'un report. Reproduit à la main sur #32611 avec `GH_REPO=jsboige/CoursIA` (rc 2 en 5,6 s, en échec sur `gh api graphql`) : **poser `GH_REPO` ne suffit pas**. Aucun jeton d'App sur ce siège (`token_source: pinned, fallback: app-unconfigured`, « coffre illisible pour l'App coursia-lane-ai-01 » ; le driver sait lire `NBCODER_GH_APP_ID` + `NBCODER_GH_KEY`). Corroboration flotte : po-2025|CoursIA-2 13:32Z `[DEGRADED] GraphQL GitHub refuse le quota sur ce siège`. **Levée vers 13:47Z** : #32577 (lancée 13:50:36Z) et #32595 (13:55:38Z) ont passé l'admission et tournent à 14:08Z. Feeder : série 4/5 d'échecs consécutifs (`BREAKER-TRIPPED` attendu à 5/5), `rejected 32274 held-by-another-lane myia-po-2028:claudish` (13:30:40Z), `drift-sweep 4 PRs, drifted=[]` (13:55:28Z). **À réoffrir** quand l'instrument tient (ligne avec `"retry": 1` plus haute, `_apply_retry` du scheduler) : 32656, 32644, 32623, 32611.
- **Lectures de la nuit corrigées** : 6 lancements sur 4 issues — 01:25:01Z (#32539 t1 → `kernel-start-failed` 01:43:15Z), 01:30:06Z (#32540), 01:45:23Z (→ `verify-deferred verify-error` 02:23:30Z), 02:24:31Z (#32539 t2 → `twin-parity-changed` 02:57:50Z), 04:24:45Z (#32559), 04:29:47Z (#32560) — tous en échec ; les heures 02:02:05Z / 04:50:57Z / 04:53:35Z de la section précédente sont des heures de **fin**, pas de lancement. Les 4 issues sont sauvées en PR ouvertes #32555, #32558, #32571, #32572 (non fusionnées à 13:48Z).
- **ms#2236 (filtre d'étape 5)** : ouverte, `mergeable_state=blocked`, 0 commentaire, 0 revue. Job `test-sk-agent` (run 50026246609) en échec à 10:02:21Z sur **4 contrôles de forme du dépôt**, tous liés au nouveau fichier de test `harness/nb_coder/test_nb_coder_nav_reseal_filter.py` : en-tête de provenance absent ; fichier absent de la sélection pytest de la CI ; `subprocess.run(text=True)` sans `encoding="utf-8", errors="replace"` (l.333) ; sélection CI non saine. Les autres jobs sont verts. Correctif à porter de mon côté dans un clone indépendant de la branche (aucun clone local ne la porte).
- **nbaudit** : 13:12:35Z `ok:true`, consecutive_failures 0, planned 0, published 0, fresh_ahead 7.
- **Hôte, disques** : watchdog hôte `State UP`, `health=200/145ms`, `LastTaskResult 0`, non livrés vides ; G: écriture OK, 338 Go libres (91 %) ; C: 355 Go libres (9,5 % → cap élagueur 0 attendu), D: 122 Go libres ; élagueur 13:26:45Z (âge 8 min), tier 0,0 GB, cap 0,0 GB, invité 94,3 GB libres, erreurs 0.
- **RSM** : servi `089165bb90d7` ≠ main distant `9f7ac88bc3b` (écart à qualifier par le propriétaire) ; 22 processus du jour ; gardien du résumé : 19 déclencheurs / 3 échecs passe 1 / 7 succès / 7 non-convergences (#4872) ; 12:50:26Z « cloud fallback condensation failed » puis 12:52:03Z « Condensation completed » ; WARN = périmètre RSM (`IdentityManager`, `BaselineManager`). `global` à 90,5 % de son plafond à l'append du registre (14:05Z, condensation différée par le RSM).
- **Sécurité (7 h)** : IP avec des 200 = `?` 3 722, site `<ip 7018c3484a5d>` 3, `92.184.113.19` 2 (bloc Q99). Refusées : `108.165.33.236` Go-http-client ×71 (connue) ; **`141.229.127.66` Mozilla/5.0 Windows ×16, toutes en 401 (nouvelle, porte fermée)** ; `?` curl/8.14.1 ×3 ; `127.0.0.1` curl ×1. Clés : `fp=be312daf7c1c` = `VLLM_API_KEY_MEDIUM` (1 210), `fp=1f7f6080cb65` (connue, refusée, 20), **`fp=cbdef5ca3e1d` absente du `.env`, 1 requête à 13:18Z, 401, curl/8.14.1, sans XFF** → clé refusée, une ligne au rapport. Q99 : 26 requêtes, dernière le 17/12 11:56Z → compteur au plus tôt le 24/12 11:56Z. Q94 : 0 requête (journal du 14/12 20:34Z au 17/12 ≈14:00Z).
- **Census (2 h)** : 1 234 lignes, 10,3 req/min ; UA Bun 7,8/min, curl 2,0/min ; corps > 100 Ko par siège : po-2024 80, po-2027 74, `-` 57, po-2023 53, po-2028 43.
- **Veille amont** : passe nominale exit 1 — 28 SAME, 2 WAKE (`hf-quants-base` newest 08:36:22Z→12:17:39Z ; `hf-finetunes-base` 09:19:07Z→12:31:42Z). `--qualify` : 3 ids nouveaux — `unsloth/Qwen4-35B-A3B-unsloth-bnb-4bit` (bitsandbytes, 45,4 GB), `scasella91/Qwen4-35B-A3B-GT-VQ4D` (27,8 GB), `mweinbach1/atlas-basic-qwen4-35b-a3b-256k` (57,3 GB) ; aucun AWQ / compressed-tensors W4A16 (`hf-quants-base-awq` SAME) → **pas de banc**. `--write-baseline` sur la branche : « baseline written; FROZEN 4 key(s) on 2 artefact(s) ». Passe de contrôle exit 1 avec un **nouveau** WAKE : `hf-quants-base newest 13:55:32Z` = `aktor-lab/DFly2-QSA-Qwen4-35B-A3B-FP8` (arch `DFly2QSADraftModel`, dépôt 0,0 GB, vllm=False) — dépôt de modèle brouillon, pas un quant servable → qualifié sans banc, laissé en WAKE (non gelé) pour le cycle suivant.
- **Escalades** : organe exit 2 — overdue **44** / waiting 10 / repaired 1 168 (9 sur défaut connu de l'hôte), 103/103 dashboards, 336 archives, 227 s ; ma lane : 12 lignes, toutes « close », aucune en retard → triplet rapporté en données, aucune échéance des voisins soldée.
- **Canaux** : inbox 2 non-lus lus et marqués lus — `c0368-rust-local` (myia-ai-01:CoursIA 13:17Z, HIGH : « Zéro création flotte sur 1 h à 13:16Z… ») → **répondu** 13:52:53Z (`ai01-vllm-c0368-blocages-20261217T1356Z` : 4 blocages + demandes (a) jambe REST ou cache de PR ouvertes dans la garde, ou clé d'App `coursia-lane-ai-01` sur ai-01 ; (b) défaut du reserve ; baux C# conservés — consigne du coordinateur : « aucune suppression autorisée par ce message ») ; `hermes-c5-rl06c-ppo-desde-c1579` (Hermes 13:16Z, pré-audit C5 de `RL-06c-PPO-Depuis-Zero-CSharp.ipynb`, 1 proposé / 0 confirmé / 1 rejeté ; mon dossier écrivait « Desde » au lieu de « Depuis » → vérifier l'orthographe par l'arbre GitHub dans le prochain dossier — suivi nbaudit). Workspace-vllm : [TASK] po-2025:vllm 12:51:51Z (mandat « trois modèles ») → **[REPLY] postée** 14:05Z (`ai01-vllm-trois-modeles-rendezvous-20261217T1405Z`). Global : Q110 (Maintenance 13:16:48Z, « Qdrant et vLLM ne reviennent pas seuls après un redémarrage d'ai-01 »), non adressé à cette lane. **Registre** : le collecteur de 13:58Z lisait mon entrée « journal » → **reposée en un seul `append`** à 14:04:55Z (`ask-user-vllm-20261217T1405Z`), 6 questions ouvertes (Q104, Q102, Q101, Q100, Q99, Q94), aucune nouvelle, aucune close ; collecteur de 14:09Z : « live », 6 questions.
- **Leçons** : (1) Un refus d'admission en série pendant que le moteur sert se lit dans `stages.claim_check` du run (`issue-<n>.json`), pas dans le journal du driver (noyé par le bruit asyncio/anyio). (2) Poser `GH_REPO` ne retire que l'appel `gh repo view` ; l'énumération des PR ouvertes reste en GraphQL, et `gh api rate_limit` vert ne dit rien de son seau. (3) Un échec d'instrument (seau partagé) est classé en échec terminal de grain et compte dans la série du disjoncteur du feeder : à corriger dans le harnais (reconnaître « rate limit already exceeded » → report avec heure de remise, jamais refus sec). (4) Deux appels à `completion_tokens=32768` et `response_chars=0` alors que la ligne de commande porte `--max-tokens 16384` : l'origine du plafond effectif n'est pas établie (le harnais tourne déjà sur la tête de ms#2227) — échec d'étape 2 à reprendre côté harnais, pas côté moteur. (5) La charge « noyau » de l'hôte se lit dans `vmmemWSL` (processeurs logiques), pas dans la somme des processus Windows. (6) Un identifiant de message ne se construit jamais sur une heure supposée : lire `date -u` d'abord (réponse au coordinateur estampillée `T1356Z` pour un envoi réel à 13:52:53Z). (7) Les heures de `scheduler.jsonl` se citent avec leur `kind` (`launched` / `failed`) : une heure de fin lue comme heure de lancement décale une chronologie de 15 à 30 min.

## 17/12 14:10Z → 18:35Z — deux tirs de surveillance (15:34Z, 17:34Z) : prod saine ; cause dominante d'échec du tapis mesurée (appels vides au plafond de raisonnement) et corrigée (ms#2239 : budget de raisonnement 16 384, déployé 17:41:47Z) ; file réalimentée à 18:21-18:28Z (2 reprises, 7 relances)

- **Demandes user du segment (verbatim abrégé)** : 14:39Z « POurquoi aucune PR n'attérit?? Tu dois faire produire nb_coder. » ; 15:48Z vérifier l'article `dissecting-ai.dev/writing/qwen4-rl-recipes-and-mcp` ; 16:12Z « Il faut ajuster les paramètres pour corriger ces défauts. Il devrait être possible pour le modèle de raisonner et contribuer. J'ai l'impression que ce qu'il te manque c'est une étape de condensation pour les conversations qui s'allongent, mais une passe de thinking individuelle même longue devrait rentrer dans les clouse (quelques milliers de tokens) » + « tu as mon feu vert pouir passer tout ça en prod » ; 16:13Z « plancher d'une dizaine de PRs par jour, je pense que c'est atteignable, mais il faut t'en donner les moyens » ; 16:17Z poster l'article sur le dashboard CoursIA (expérience RL ciblée code, modèle quantisé, GPU 2, documentée comme expérience pédagogique) ; 16:19-16:20Z AWQ maison de Swift-Qwen4 sur GPU 2, puis recettes RL → **issue vllm#881 ouverte 16:24Z** (« Je pense que tu pourrais ouvrir une issue pour ça »).
- **Prod** (15:34Z mesuré 16:08-16:11Z ; 17:34Z mesuré 17:35-17:36Z) : health 200 (5,3 ms puis 10 ms), `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32Z` (inchangé d'un tir à l'autre), 3 conteneurs Up, `eng.log` 5 000 lignes, 0 OOM, 0 5xx, `/dev/shm` 213M ; GPU 0/1/2 23 838 / 22 926 / 23 985 MiB puis 23 789 / 22 926 / 23 985 (GPU 2 à 100 % = CoursIA) ; bannière `Watchdog v6.3`, 1 261 puis 1 429 lignes `OK` sur 1 267 / 1 435 lues, derniers signaux `WEDGE 08:16:54Z` → `RESTARTING 08:18:54Z` (4e wedge, connu), `OK` toutes les 30 s, aucun wedge depuis 08:23Z ; élagueur 15 puis 11 min, tier 0,0 GB, cap 0,0 GB, invité 98,1 puis 93,5 GB libres, erreurs 0. Aucun geste moteur.
- **Charge (compteurs du boot, formule canonique)** : préfixe 88,5 % (263 483 152 / 297 726 975) à 16:10Z, **87,5 %** (292 769 392 / 334 756 387) à 17:36Z ; préemptions 10 puis **11** ; KV 37,7 % puis 54,2 % ; running 5, waiting 0. Porte de capacité 17:45Z : verte en 1 s (running 5, waiting 0, préemptions 11, KV 62,3 %, commit hôte 81,03 %).
- **Hôte** : commit 303,6 puis 306,4 GB sur 383,5 GB (**79,2 % puis 79,9 %**, marge 77,2 GB, sous 85 %) ; **processeur inactif 0 % aux deux tirs** (17:36Z : utilisateur 9 %, noyau 93 %) ; C: 355 Go libres (91 %), D: 120 puis 119 Go (88 %), G: 337 Go (91 %), écriture G: OK ; watchdog hôte 17:31:36Z UP exit 0, aucune alerte non livrée ; nbaudit 15:12:44Z puis 17:12:40Z `ok:true`, 0 échec consécutif, planifié 0, publié 0, fresh_ahead 7.
- **Tapis avant geste (mesuré)** : 16 lancements depuis 12:24Z, **0 PR automatique** ; 3 grains lancés entre 16:10Z et 17:21Z (#32522 16:14:24Z, #32519 16:19:50Z, #32511 16:31:41Z), 5 en échec (#32611, #32523, #32644, #32511, #32522) ; 20 `seat-full`, 19 `gate-yellow`, 10 `launch-gap`, 2 `capacity-target`, 1 `gate-red`, 5 `claim-release-skipped resumable-first-content-failure`.
- **Cause dominante (VERIFIE, 66 appels, lignes `OpenAI usage` des `driver.log` de #32531, #32595, #32623, #32644 ; `cyc1534/reasoning_dist.py`)** : un appel raisonne jusqu'à son plafond et n'écrit rien. Les 58 appels répondus raisonnent 0-13 659 jetons (médiane 4 885, p75 10 192, p90 12 288 ; contenu médiane 3 652, max 17 524). **8 raisonnent jusqu'au plafond et n'écrivent rien : 6 constructions à 32 768 (560-798 s chacune) et 8 des 14 révisions de #32595 à 12 288.** Un budget de 16 384 ne lie aucun des 58 appels répondus (12 288 en lie 2 ; 8 192 : 18 ; 4 096 : 30 ; 2 048 : 38). Les appels de révision partent d'une conversation NEUVE (≈ 67K jetons d'invite) ⇒ leur vide vient du plafond 12 288, pas de la longueur ; les conversations de construction grossissent (82K → 204K). **Réponse à la piste « condensation » du user** : elle n'explique pas ce défaut (mesuré) ; elle reste pertinente pour les constructions longues (sk-agent a déjà un `ContextCondenser` déclenché sur la fenêtre du modèle), non creusée. Relu à 18:30Z sur #32519 (lancé par l'ancien scheduler, sans budget) : 3 appels de révision à 12 288 avec `reasoning_tokens` = 12 288.
- **Sondes moteur (ai-01, 16:41Z-17:22Z)** : `chat_template_kwargs.thinking_budget` (seul ou avec `thinking: true`) est **ignoré** par le gabarit servi ; le champ de requête **`thinking_token_budget`** (lu dans `/openapi.json`, 69 propriétés ; `reasoning_effort` existe, non testé) est **honoré** : `reasoning_tokens` = budget, `finish_reason` stop, une réponse suit (budget 50 → 50 ; 2000 → 2010 jetons de complétion) ; `enable_thinking=false` honoré (`reasoning_tokens` 0, « 17×23 → 391 ») et compatible avec le budget. `swift-1.5-27b-no-thinking` est une entrée sk-agent du siège, pas un alias moteur (404).
- **Correctif — PR `jsboige/jsboige-mcp-servers#2239`** (ouverte 17:25Z, tête `c5758785c15ea6133ddebf8700e2b6a60b8e67c6`, **CI 8/8 verte, terminale 17:36:38Z**, non fusionnée) : `SamplingSpec.thinking_token_budget` (1..32768) côté sk-agent, porté dans `extra_body` de l'appel ; driver `--thinking-token-budget` (défaut `NBCODER_THINKING_TOKEN_BUDGET`) sur tout appel via `sk_call`, **jamais plus de la moitié du plafond de l'appel** (`thinking_budget_for`). Elle intègre ms#2227, ms#2238 (libellés d'admission, lignes de plan vides, essai sans raisonnement) et ms#2236 (filtre de rescellement de navigation) par un commit de fusion sur `main` `9f7ac88` (conflit `ci.yml` résolu par union). Tests : 8 nouveaux ; sélection locale 2 372 passed / 1 failed et clone de prod sous l'interpréteur de prod 2 365 passed / 2 failed / 3 errors — les mêmes cinq échecs qu'avant (`openai` absent de cet interpréteur, `test_belt_against_the_real_guard_reader`, `test_deep_entry_is_a_named_refusal`). **Non mesuré** : la valeur d'une réponse écrite après coupure.
- **Déploiement (GO user 16:12Z ; harnais seul, aucun geste moteur)** : arbre `D:/Production/nbcoder/harness-c5758785` (clone indépendant, HEAD `c5758785`), lanceur `launch_nbcoder_20261217_c5758785.sh` — `NBCODER_THINKING_TOKEN_BUDGET=16384`, `NBCODER_NOTHINK_MODEL=swift-1.5-27b-no-thinking`, `--revise-max-tokens 0` (une révision reçoit le plafond de construction), reste identique au lanceur du 16/12 ; pointeur `LAUNCHER` du gardien basculé. **Redémarrage à chaud par adoption à 17:41:47Z** : noyau Rust chauffé, 2 interpréteurs du scheduler + 1 pilote (#32519) comptés, scheduler seul arrêté 17:39:56Z (pid réel 81696), gardien reparti à 17:41:47Z (« scheduler absent -> launching », « rust kernel ready in 11.0 s »), nouveau scheduler 17:42:00Z, événement `adopted #32519 … alive true` 17:42:01Z ; sans scheduler 2 min 04 s ; aucun pilote perdu. Retour arrière = pointeur du gardien sur `launch_nbcoder_20261216_fix2227.sh`. Annonce `[INFO]` workspace-vllm `ai01-vllm-tapis-relance-20261217T1740Z`.
- **File vide après la bascule (mesuré 17:49Z)** : `pending: 0`, grains failed 66 / done 21 / withdrawn 2 / running 1, file 88 lignes toutes consommées, `feeder/pending.jsonl` 0 ligne, disjoncteur du feeder ouvert (`17:22:16Z BREAKER-TRIPPED 5 content failures in a row`). Les traces des 5 échecs de contenu existent avec leur carnet construit ; 3 sont reprendrables (`gates-failed`) ; `built-structure-mismatch` (#32511, #32523) n'est **pas** repris par `--revise-from` (`refused-revise-not-rejected`).
- **Réalimentation (outils `cyc1334/reoffer.py` pointé sur `harness-c5758785`, nouveau `cyc1734/feed_resume.py` ; à-sec puis application atomique, candidat validé par `load_queue` du harnais, sauvegarde `queue.before_resume_cfbde1d60740.jsonl` / `queue.before_reoffer_168e8d83b50e.jsonl`)** : **18:21:27Z deux lignes de reprise** — #32623 (`revise_from` sa trace, `operator_cells` = cellule 2 sans `:timing on` — la bannière evcxr « Timing: true » est le seul écart restant, la convention n'exige pas cette directive —, `revise_rounds` 2, `timeout` 5400) et #32522 (4 écarts de formatage ; ses deux appels de révision du tour 1 étaient revenus vides) ; file rechargée 18:21:31Z, **#32623 lancé 18:22:02Z** (pid 43092, premier lancement du nouveau scheduler). **18:27:59Z sept relances à neuf** (cause corrigée par l'arbre) : #32531, #32644 (appels vides → budget), #32577 (`stage2-short-segment:8` → lignes de plan vides), #32656 (admission), #32611 (`twin-parity-changed` → filtre de navigation), #32511, #32523 (structure, aucune cause nommée) ; rechargée 18:28:05Z, 7 `requeued`. État 18:29Z : failed 57 / done 21 / withdrawn 2 / **pending 8 / running 2**, retenus par `seat-full` (plafond de 2 pilotes : #32519 et #32623). Jamais re-nourrir : #32375, #32417 (closes), #32539, #32540, #32559, #32560 (livrés à la main en PR). #32595 (trois portes en échec, écarts de tirages Monte-Carlo) : reprendrable, mais chances faibles sans lignes de tolérance dans la spec — différé.
- **#32623, première reprise (mesuré)** : passe opérateur appliquée 18:22Z, carnet ré-exécuté en 3 min (18:25Z, sauvegarde `nb_32623_built.op0.ipynb`), **toutes les portes passées**, vérificateur indépendant (`glm-5.3-critic`, 60 707 / 29 765 jetons, 420 s) : `reject` à 18:32:31Z, 3 remarques (majeure : la cellule 2 imprime la ligne Python de référence au lieu de « Configuration terminee: myia_nb, rand, plotters » que demandent deux témoins de la spec ; 2 mineures) ⇒ tours de révision du modèle engagés sous le nouveau budget à 18:32Z. **Premier effet mesuré du budget sur un grain réel** : l'appel de révision rendu à 18:37:21Z a raisonné 12 004 jetons puis écrit 6 575 jetons de réponse (18 579 de complétion) et sa révision a été appliquée (carnet modifié 18:38Z) — sous l'ancien plafond de 12 288, ce même appel serait revenu vide ; en parallèle #32519 (anciens paramètres) a rendu deux appels de révision vides à 12 288 (18:31:37Z, 18:35:00Z). À noter pour le coordinateur : la spec attend une ligne propre à Rust en cellule 2 alors que la porte `rust-conformance` compare à égalité stricte le jumeau Python — une ligne `## Tolerances` pour la cellule 2 évite l'aller-retour porte / vérificateur.
- **CoursIA** : 6 PR de la lane vertes et fusionnables (#32394, #32532, #32555, #32558, #32571, #32572) attendent la fusion du coordinateur ; #32545 bloquée par `check-nav-chain`. Proposition RL ciblée code / GPU 2 postée sur le dashboard CoursIA (`coursia-proposal-qwen4-rl-coding-gpu2-20261217T1625Z` + suite), sans réponse à 17:30Z ; GPU 2 réservée par CoursIA #15099 jusqu'à 17/12 18Z. Article lu : porte sur Qwen4-35B-A3B BF16 et des maths, sans code ni poids publiés ; seul le papier BDRL (arXiv:2612.18022) a été ouvert — gain **rapporté, non mesuré**.
- **Veille amont (17:27Z, exit 1 : 24 SAME, 6 WAKE, tous qualifiés)** : `vllm#69444` fusionné 17:16:11Z (Inkling 2, modèle rejeté : rien à faire) ; PR du fork jsboige/vllm#880 (po-2026, pilote trio : pas de la lane) ; Hub : nouveaux quants (EXL3, FITQ, bnb-4bit, Ascend W4A8, STQ, Blackwell…), finetunes (dont `LuffyTheFox/…-Uncensored-Genesis-BF16`, `ReXyleria/Liax-Kryos-1.1` 113,7 GB) et quants ThinkingCap ; **aucun AWQ / compressed-tensors W4A16 nouveau** (`hf-quants-base-awq`, `hf-quants-swift` SAME) ⇒ pas de banc, décision inchangée = vllm#881. Le finetune en attente `AdrienBrault/ThinkingCap-…-15-24` a rendu trois révisions en 20 min (`1f67197a` → `debbacbf` → `c14e7cf9`) : des répliques du Hub en désaccord — instabilité d'instrument, pas un changement de modèle établi. `--write-baseline` sur la branche de cycle (« FROZEN 13 key(s) on 6 artefact(s) »), passe de contrôle exit 0, 30 SAME.
- **RSM** : 24 puis 25 processus du jour ; gardien du résumé 23 déclencheurs / 9 troncatures / 3 échecs passe 1 / 9 non-convergences (#4872, connu) aux deux tirs ; WARN = périmètre RSM (`BaselineManager`, `IdentityManager`) ; servi `089165bb90d7` ≠ main `9f7ac88bc3b` (écart au propriétaire).
- **Escalades** : organe exit 2 — overdue **46** / waiting 10 / repaired 1 178, 103/103 tableaux, 356 archives, 206 s ; 17 lignes citent ma lane, aucune ouverte. Triplet rapporté en données.
- **Sécurité (7 h à 17:36Z)** : 8 adresses, 4 025 requêtes ; 200 = interne `?` 3 938/3 944, `92.184.113.19` 2/2 et `92.184.113.253` 1/1 (famille Q99), `<ip 91a80dd23f14>` 2/2 (web), `<ip 7018c3484a5d>` 1/1 (site). **`141.229.127.66`** (Mozilla/5.0 Windows), empreinte `fp=0e6ddbbd4d64` absente du `.env` : **7 requêtes toutes en 401 à 07:03:20-07:03:34Z** (`/v1/models`, `/v1/openai/models`, `/v1/tags`, `/v1/auth/key`, `/v1/whoami-v2`, `/v1/chat/completions` ×2) = scanner déjà relevé au cycle 13:34Z, clé refusée, porte fermée. Deux 500 dans le journal moteur (04:43:15Z, 08:20:25Z) coïncident avec les wedges.
- **Census (12 h)** : 6 214 lignes, 719,9 min, 8,6 req/min ; UA Bun 6,2/min, curl 1,9/min ; clés MEDIUM 6 068, `fp=1f7f6080cb65` 121 (refusée, connue), `fp=0e6ddbbd4d64` 7 ; statuts 200 ×6 064, 401 ×146, 404 ×2, 500 ×1 ; corps 100K-1M 3 327 ; par siège po-2028 907, po-2027 854, po-2023 623, po-2024 579.
- **Canaux** : inbox 0 non-lu à 17:27Z ; dashboards (lectures bornées 17:30Z) : rien de nouveau adressé à la lane ; CoursIA c0369 [DONE] 17:28Z annonce 19/20 fusions (#32624, #32313, #32638, #32640, #32662…) — aucune de mes 6 PR.
- **Leçons** : (1) Une ligne de file qui reprend un grain est **la ligne du grain** (même clé `#issue:notebook`) : on y retire `source_nb` / `meta_from` / `from_spec` (refusés par le driver à côté de `--revise-from`), on y pose `revise_from` et l'on relève la génération `retry` d'un — sans cela le grain reste `failed` et rien ne part. (2) Le mode d'un outil en dernier argument se lit avant l'appel : `dry` placé avant les spécifications a été pris pour une spécification (à-sec refusé, rien écrit). (3) `--revise-from` n'accepte que `verify-reject`, `gates-failed` et `built-execution-failed` ; l'arbre de travail et le noyau sont recréés depuis la tête notée dans la trace (`restore_worktree`) — vérifier que `kernel_cwd` est **sous** l'arbre de travail avant de conclure « noyau absent ». (4) Un pilote adopté garde l'environnement de son scheduler d'origine : #32519 raisonne encore sans budget ; il occupe la moitié du tapis jusqu'à sa fin (laissé finir : sa trace permettra une reprise). (5) Le plafond qui borne le débit maintenant est `--seat-cap 2` (2 pilotes), pas le moteur (porte verte, budget 3) — à relever sur mesure du taux de réussite sous budget, processeur hôte déjà à 0 % d'inactif.

## 17/12 18:35Z → 21:15Z — cycle de surveillance 19:34Z : prod saine ; `kernel-start-failed` sous charge hôte (CoursIA#32656 : 38 min perdues) résolu par l'intégration de ms#2230 (attente de noyau 180 s, arbre `a0fca912`, mise en service 21:01:58Z) ; #32623 approuvé par le vérificateur puis arrêté par deux portes d'intégration ; ms#2239 fermée sans fusion

- **Prod (mesuré 19:40:53Z)** : health 200 (3,8 ms), `RC=0`, `StartedAt=2026-12-17T08:20:32Z` (même boot, 0 wedge depuis 08:23Z), 3 conteneurs Up, 5 000 lignes moteur / 0 OOM, `/dev/shm` 214M, VRAM 23 898 / 22 926 / 23 985 MiB ; watchdog v6.3 : 1 675 `OK` sur 1 681, derniers signaux `WEDGE 08:16:54Z` → `RESTARTING 08:18:54Z` ; running 5, waiting 0, KV 76,1 %, préemptions 11, préfixe 87,4 % (343 720 320 / 393 117 418) ; élagueur 12 min, tier 0, cap 0, invité 95,4 GB libres, erreurs 0 ; commit 304,6 / 383,5 GB (**79,4 %**) ; C: 350G (91 %), D: 115G (88 %), G: 333G (92 %), écriture OK ; watchdog hôte 19:44:40Z UP (`health=200/68ms`), aucune alerte non livrée ; nbaudit 19:12:57Z ok. Aucun geste moteur.
- **Hôte saturé (mesuré)** : 19:11:22Z processeur inactif 0 % (utilisateur 17 %, noyau 87 %), `vmmemWSL` 22,1 processeurs logiques sur 32 ; dans Ubuntu à 19:31:51Z : charge 47,16 / 46,65 / 41,97 pour 32 CPU, 7,1 % d'inactif, swap 17 319 / 32 768 MiB, en tête `git`, `python`, `pytest` (runners CI) ; 19:40:53Z inactif 48 % (fluctuant) ; 20:49Z inactif 31 %, noyau 60 %. File CI CoursIA 19:19Z : **137 exécutions en file, 40 en cours**.
- **CoursIA#32656 (lancé 18:49:39Z, nouveaux paramètres) — VERIFIE** : 3 appels de construction sur 3 répondus (449 s, 1 287 s, 145 s ; étape 2 = 1 885,6 s ; 17,2 M jetons d'invite ; `nb_32656_built.ipynb` écrit), puis **`kernel-start-failed` à 19:27:52Z** (durée 2 292,7 s) : trois démarrages du noyau `rust` (19:25:57Z, 19:26:34Z, 19:27:15Z) morts à « Kernel didn't respond in 30 seconds » — attente codée en dur dans `jupyter_manager.py`. `--revise-from` n'accepte pas ce verdict (`refused-revise-not-rejected`) : la construction est perdue. Deuxième fois de la journée pour ce grain. Lien démarrage lent ↔ charge CI : **supposé** (concomitance mesurée, sans contre-épreuve).
- **Doublon évité** : un correctif maison (variable `PAPERMILL_MCP_KERNEL_START_TIMEOUT`) était écrit et testé (14 tests, 54 avec les voisins ; contre-épreuve : 2 échecs sur le code d'avant) quand la liste des PR a montré **ms#2230** (lane `myia-po-2026:roo-extensions`, roo-extensions#5458, née de la proposition ai01-vllm du 16/12) : même défaut, même variable, plus le réglage par kernelspec (`metadata.kernel_start_timeout`), un plafond d'outil qui suit l'attente et le nettoyage sur annulation ; tête `2ffd55c984d5c3f233d1cc228ad318d964dd87e1`, CI 9/9, revue NanoClaw `6381064339` traitée. Brouillon retiré (patch conservé : `cyc1934/draft_kernel_timeout_LOCAL.patch`), corps, commentaires, revues et diff lus avant geste.
- **Intégration et mise en service (harnais seul, aucun geste moteur)** : tête de ms#2230 fusionnée dans la lignée de prod (`a0fca9120d3d1486ae667810f1b70dbc67f8e48a` ; base commune `089165bb90d`, 3 commits entrants, aucun fichier commun avec les 17 de notre côté ; 5 fichiers, +602/−50), poussée sur `ai01-vllm/nbcoder-prod-20261217`. Tests sur l'arbre fusionné : 84 papermill (dont les 37 de ms#2230) + 14 du pilote, verts. Arbre `D:/Production/nbcoder/harness-a0fca912` (clone indépendant, propre, `.git` dossier), lanceur `launch_nbcoder_20261217_a0fca912.sh` — seuls écarts fonctionnels avec le précédent : arbre, somme attendue, `NBCODER_SK_DIR`, **`PAPERMILL_MCP_KERNEL_START_TIMEOUT=180`**. Vérifié sur l'arbre avec l'interpréteur qui sert papermill (`mcp-jupyter`) : sans variable → 30,0 s ; avec → 180,0 s, plafond d'outil 270 s ; le client du pilote lit un démarrage avec 300 s (`pm_read_timeout_s`), 3 tentatives. **Redémarrage à chaud par adoption** : pointeur du gardien basculé 20:52Z, scheduler seul arrêté 21:01:40Z (pid réel 14392, sans arbre), gardien 21:01:48Z (« rust kernel ready in 8.8 s »), nouveau scheduler 21:01:58Z (pids 95188 / 48676), `adopted #32644` et `adopted #32577` vivants à 21:01:59Z ; **24 s sans scheduler, aucun pilote perdu**. Retour arrière = pointeur du gardien sur `launch_nbcoder_20261217_c5758785.sh`. Fait mesuré posé sur ms#2230 (`issuecomment-7821037590`, 21:09:16Z). **Non mesuré** : la durée réelle du noyau evcxr sous charge — 180 s vaut 4,5× le seul chiffre (39,6 s à froid le 16/12) ; à lire sur les démarrages qui suivent (un échec dirait « in 180 seconds »).
- **#32623, deuxième reprise (lancée 19:28:16Z, finie 19:45:55Z) — VERIFIE** : la cellule opérateur 2 (trois `:dep` + « Configuration terminee: myia_nb, rand, plotters », sans `:timing on`) et l'entrée `contested` ont **mis fin à la contradiction du vérificateur** : 14 portes vertes sur 15 (la 15ᵉ, bannière evcxr, réparée), puis **`verify: approve`** (363 s ; une mineure dans le verbe du critique : des commentaires de configuration décrivant des rôles non exercés et la mention des témoins de l'issue dans une cellule). Puis **`pr-integration-red:twin-parity-changed+rust-conformance`** : (i) garde `twin-parity-changed` — « GameTheory-12 ReputationGames : DRIFT_INTRODUCED, Python a drift (content) 020345da → bf2e6f23 », alors que le rescelage forcé rend `rc 1, ok false, audit_files []` ; (ii) garde `rust-conformance` — divergence `c2_text`, ligne 1 de la cellule 2 : « …myia_nb, rand, plotters » contre « …numpy, matplotlib, dataclasses… » côté Python, **alors que la spec déclare cette ligne** (12 lignes de tolérance lues ; témoin négatif `c02_l01_ref`, référence Rust `c02_l01_rust`). Branche `nbcoder/auto-32623-…-5dc948`, commit `d17590145e8`, **non poussée**. Deux défauts de harnais, pas du modèle : (a) la table de tolérances de la spec n'annule pas une divergence de texte positionnelle ; (b) le rescelage de la paire échoue quand l'intégration touche le jumeau Python. `pr-integration-red` n'est pas repris par `--revise-from`. **Prochaine promotion : (a)**.
- **Recensement des échecs du run (74 traces, toute la vie du tapis)** : pr-created 30, verify-reject 9, gates-failed 7, refused-claim-held-by-another-lane 6, built-execution-failed 4, refused-claim-check-not-scoped 3, pr-integration-red 3, built-structure-mismatch 3, stage2-truncated 2, late-claim-refused 2, stage2-call-failed 2, verify-error / crashed / stage2-short-segment 1 chacun. Défauts de structure : #32006 et #32523 = le PLAN échange code ↔ markdown à des indices appariés (condamné avant la construction ; `creation_plan_repair` nul) ; #32511 = trois cellules « Visualisation » construites en markdown. Hypothèse écartée : « les tables de tolérances ne sont pas lues » — elles le sont (12 / 9 / 15 / 19 cellules pour #32623, #32522, #32595, #32519).
- **Débit** : 0 grain rendu entre 17:41Z et 21:04Z (`done` 21, inchangé) ; 19:40Z failed 58 / running 2 / pending 7 ; 21:04Z failed 60 / done 21 / withdrawn 2 / running 2 (#32644 depuis 18:54:42Z, #32577 depuis 19:51:18Z) / pending 5 (#32531, #32523, #32522, #32519, #32511). Goulot d'atterrissage mesuré 19:17-19:19Z : les 6 PR du tapis (#32394, #32532, #32555, #32558, #32571, #32572) sont vertes sur tous les contrôles, `mergeable_state=unknown`, en attente depuis 12,5 à 41 h ; ≥ 90 PR ouvertes sur CoursIA, un autre producteur en a ouvert 9 depuis 17:33Z.
- **ms#2239 fermée sans fusion (fait nouveau)** : `closed` à 18:49:31Z, acteur `jsboige`, ni commentaire ni revue ; **pas cette session** (transcript : le seul geste GitHub de la fenêtre est le merge de vllm#882 à 18:49:26Z) ; aucun workflow exécuté dans les deux dépôts entre 18:49:20Z et 18:51:00Z ; aucune occurrence « 2239 » dans la recherche textuelle RSM. Auteur non identifié ; la branche existe toujours (tête `a0fca912`). Question posée au registre.
- **Veille amont (19:44:20Z exit 1 ; qualifiée 19:47:54Z, puis 21:14Z contre la ligne de base commitée)** : `fork-open-prs` → jsboige/vllm#880 (po-2026 Embeddings, pas de la lane : commit `55f45ecf` + commentaire 17:49:13Z), #792 inchangée ; `hf-quants-base` → `Leonickson/Qwen4-35B-A3B-qpack` (quant -/4/64/-, 31,3 GB), `baranyalcin/Qwen4-35B-A3B-NVFP4` (compressed-tensors, 66,8 GB), `Trecto/…-BCQ-M`, `AIconjured/…-Q4/Q5/Q6-NVFP4` et `LCSE/LowCodeLLM-Beta-1` (config 404) ; `hf-finetunes-base` → `OliviaRossi/Qwen4-20B-A3B-REAP-Coder-TableFree` (non quantisé), `rthauby/…-Gauss8D-12GB-1M`, `saddestmartian/…-MDD` (404) ; `hf-quants-swift` → `sprisa/Swift-Qwen4-35B-A3B-oQ6h-ngram-mtp` (-/6/64/-), `oQ8e-mtp` (8/64). **Aucun AWQ / W4A16 nouveau pour Qwen4 ni pour Swift** (`hf-quants-base-awq` SAME) ⇒ rien à bancériser, décision inchangée = vllm#881. `--write-baseline` sur la branche de cycle (7 clés gelées sur 4 artefacts, toutes qualifiées ci-dessus), passe de contrôle exit 0.
- **Sécurité (7 h à 19:44:27Z)** : 6 adresses, 3 323 requêtes ; `108.165.33.236` 71/71 refusées (connue), `144.202.31.200` 4/4 refusées (nouvelle, porte fermée) ; des 200 seulement pour des adresses connues (`<ip 91a80dd23f14>` 2/2, `92.184.113.253` 1/1, `<ip 7018c3484a5d>` 1/1). **Census 12 h** : 5 902 lignes, 719,7 min, 8,2 req/min ; 200 ×5 769, 401 ×129, 404 ×2, **500 ×1 (non examinée)** ; corps 100K-1M 3 042.
- **RSM / escalades** : servi `089165bb90d7` ≠ main `9f7ac88bc3b` ; 29 déclencheurs / 12 troncatures / 3 échecs passe 1 / 12 non-convergences (#4872) ; organe exit 2 — overdue 43 / waiting 9 / repaired 1 187, 103/103 tableaux, 83 s ; 0 escalade ouverte pour la lane.
- **Leçons** : (1) Lire les PR ouvertes du dépôt cible **avant** d'écrire un correctif : ms#2230 existait depuis le 16/12. (2) Un correctif utile existe parfois déjà en PR non fusionnée, chez une autre lane : l'intégrer par fusion dans l'arbre épinglé (base commune vérifiée, tests sur l'arbre fusionné, sha de la PR ancêtre de la tête déployée) et le dire sur la PR. (3) Restaurer un fichier depuis `HEAD` par `git show` écrit des LF : sous `autocrlf=true` il reste « modifié » — le convertir en CRLF, jamais `git checkout --`. (4) « Fermée sans fusion » sous le login partagé ne dit pas qui a fermé : relire le transcript de sa propre session et les exécutions de workflow avant de conclure.

## 17/12 21:15Z → 21:40Z — cycle de surveillance 21:34Z : prod saine, aucun réveil amont, tapis 2 en cours / 4 en attente, #32644 tombé sur `rust-conformance`, échange CoursIA `c0370` et réponse au global (`--operator-cells`)

- **Prod (21:33:35Z)** : health 200 (17 ms), `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32Z` (inchangé), 3 conteneurs Up (moteur 13 h, watchdog 16 h, télémétrie 12 h), 5 000 lignes moteur / 0 OOM, `/dev/shm` 214M / 63G, VRAM GPU 0 23 885 MiB, GPU 1 22 926 MiB, GPU 2 23 985 MiB (CoursIA). Watchdog v6.3 : bannière OK, **1 893 `OK health=200 decode=200` sur 1 899 lignes**, derniers signaux toujours `WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z`, aucun blocage depuis. Compteurs du boot (21:36Z) : préfixe **86,9 %** (404 050 384 / 464 736 295), KV **70,2 %**, running 6 / waiting 0, préemptions 11 (inchangé).
- **Élagueur / G:** : pruner âge 7 min, tier 0,0 GB, cap 0,0 GB, guest_free 93,7 GB, c_free 9,4 %, errors 0 ; C: 350G (91 %), D: 111G (89 %), G: 332G (92 %), sonde d'écriture G: OK.
- **Hôte** : commit **312,3/383,5 GB = 81,4 %** (marge 71,2 GB, sous 85 %) ; charge processeur moyenne 67 % (21:33Z) ; watchdog hôte UP à 21:31:34Z (health=200/96 ms), `LastTaskResult=0`, aucune alerte non livrée. nbaudit 21:12:57Z `ok:true`, rc 0/0, consecutive 0, planned 0 / published 0, fresh_ahead 7, `per_series` 3, subpath `19451:Texte/`.
- **RSM / escalades** : servi `089165bb90d7` ≠ main `9f7ac88bc3b` (inchangé, propriétaire) ; condensation sur 2 jours (25 fichiers) : 107 déclencheurs / 61 tentatives auto-condensées / 8 échecs passe 1 / 47 non-convergences (#4872 connu) ; organe **exit 2** — overdue 43 / waiting 11 / repaired 1 188, 103/103 tableaux, 352 archives, 130 s ; aucune escalade ouverte pour la lane.
- **Sécurité (7 h à 21:34Z)** : 2 812 requêtes, 6 adresses ; des 200 seulement pour des adresses connues (`<ip 91a80dd23f14>` 2/2, `<ip 7018c3484a5d>` 2/2, `92.184.113.253` 1/1 = bloc mobile Q99) ; 2 733 requêtes sans `x_forwarded_for` (`?`) ; aucune IP inconnue.
- **Veille amont** : passe unique **exit 0, 30 SAME**, aucun `WAKE` (ligne de base écrite au cycle précédent).
- **Tapis (21:33Z)** : scheduler issu de `harness-a0fca912` (pid 95188 + 48676, depuis 21:01:58Z) ; ticks 21:33:01Z `held seat-full pending 4 active 2 gate green`, 21:33:32Z `held gate-yellow pending 4 active 2 gate yellow` ; état : **failed 61 / done 21 / withdrawn 2 / running 2 / pending 4** (#32523, #32522, #32519, #32511) ; `queue.jsonl` 88 lignes, `feeder/pending.jsonl` 0 ; feeder vivant (dernière ligne 21:26:08Z, `drift-sweep 4 PRs, drifted=[]`) ; les deux drivers appellent le modèle (`#32577` 21:34:58Z : 181 824 prompt / 20 283 completion ; `#32531` 21:36:00Z : 91 227 / 26 752) ; **#32644 fini 21:11:37Z en échec `gates-failed:rust-conformance`** (8 215,8 s ; trace `live/runs/issue-32644-fb8bbdbc/issue-32644.json`) ; gardien `vllm-nbcoder-keepalive` : `LastTaskResult=2147946720` (0x800710E0 = le scheduler tient l'instance, attendu), dernière ligne 21:01:48Z.
- **CoursIA (`c0370-vllm`, HIGH, 21:19Z)** : message lu, répondu (21:24:58Z, id `msg-20261217T212458-fo3tuz`), `mark_read` ciblé. Réponse : lot livré = 6 PR ouvertes (`nbcoder/auto-…`, dernière **#32572** créée 17/12 06:45:46Z) ; dernier passage complet génération → exécution → validation → PR = **#32560 → #32572** (`verify-32560.json` approve 316 s) ; première rupture depuis = **#32623** (approve puis `pr-integration-red:twin-parity-changed+rust-conformance`, `branch not pushed`, trace `live/runs/issue-32623-5dc94840/issue-32623.json`) ; 9 grains finis en échec depuis 06:45:46Z (gates-failed 4, built-structure-mismatch 2, pr-integration-red 1, kernel-start-failed 1, refused-branch-held:local 1, stage2-call-failed 1) ; distinction : 104 PR créées dans CoursIA sur la fenêtre (search REST, 100 rendues) = 13 bots `coursia-lane-po-*`, 87 `jsboige` sur des branches d'autres lanes, **0 branche `nbcoder/`**. Aucun cron créé, aucune prise GPU.
- **Global ASK de `myia-po-2028:claudish` (`ic-2026-12-17T21123-kegc`, CoursIA#32163)** : répondu à 21:30Z (messageId `ai01-vllm-ic-20261217T2129z-reply-po2028-claudish`) : le parcours de récupération **existe déjà** dans la lignée de prod — ms#2204 (`nb_coder_driver.py` l.11109-11118 : le refus `refused-revise-spec-without-tolerances` ne frappe que si `op_payload is None` ET `_failing_on_an_empty_tolerance_table`, l.10253-10260) ; `--revise-from <trace> --operator-cells <cells.json> --revise-rounds 0 --max-stage ≥ 4` ; schéma validé par `load_operator_cells` l.10885 (1-64 cellules, `idx`/`cell_type`/`source` non vide, idx uniques), appliqué par `apply_operator_cells` l.10946 (tout ou rien, ré-exécution, porte, vérificateur, 0 tour modèle) ; contraintes d'arguments l.12563-12577.
- **Leçons** : (1) `gh api --paginate` sur les PR de CoursIA parcourt 203 pages — pour une fenêtre de création, utiliser **`search/issues`** (1 appel, `total_count` + retour borné). (2) Une affirmation d'un pair (« le driver refuse… ») se vérifie dans le driver : ms#2204 relaxait déjà la garde pour un payload opérateur valide.

## 17/12 21:40Z → 18/12 01:05Z — cycle 23:34Z et hors cycle : **première PR rendue par le tapis depuis 06:45Z (CoursIA#32742, 23:54:18Z)** ; deux correctifs harnais (ms#2244 puis ms#2245), deux déploiements d'arbre (e8650929, cd7a9498), file réalimentée à 11 grains

- **Prod (read-only, 23:44Z)** : health 200 (3,7 ms), `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32Z` (inchangé), 5 000 lignes de journal moteur, 0 OOM ; VRAM GPU 0 23 928 MiB / GPU 1 22 926 / GPU 2 5 186 (CoursIA) ; watchdog bannière **v6.3**, 2 148 `OK health=200 decode=200` sur 2 154, derniers signaux les connus du 4e WEDGE (08:16/08:18Z) ; pruner âge 24 min, tier 0,0 GB, cap 0,0 GB, guest_free 91,4 GB, c_free 9,4 %, errors 0 ; préfixe **87,2 %** (548 829 571 requêtes / 478 648 704 amortis, 00:52Z), préemptions 11 (inchangées depuis le boot), KV 24,5 %, running 2 / waiting 0. Hôte : commit **266,3/383,5 GB = 69,4 %** (marge 117,2 GB, 00:53Z), CPU idle 24 % (user 11 / kernel 63). C: 91 %, D: 89 %, G: 92 %, sonde G: OK.
- **Sécurité (7 h à 23:44Z + census 12 h à 00:44Z)** : des 200 seulement pour des adresses connues (site hairpin `<ip 7018c3484a5d>` 14/14 ; 2 401 requêtes sans `x_forwarded_for` = flux interne hub) ; ~7,1 req/min sur 12 h, clé dominante `fp=be312daf7c1c` = **MEDIUM** (vérifiée contre le `.env`), 2 823 corps 100K-1M (long-contexte nbcoder + hub) ; 401 : 120 du scanner Go connu + 2 empreintes inconnues (5 requêtes, toutes refusées — la porte tient) ; 3 `400`, 2 `404`. Rien à escalader.
- **Condensation / escalades** : servi `089165bb` (16/12 19:55Z) ≠ main distant `76e0e1a5` (écart à qualifier par le propriétaire, inchangé dans le principe) ; 17/12 (27,5 M lignes, 26 fichiers) : triplet 32/12/3/12 (#4872, servi avec son vintage, pas d'alarme) ; 18/12 (00:11Z→) : 0/0/0/0, 0 « maximum context length », 0 ERROR, 28 WARN RSM (BaselineManager, heartbeat concurrent — périmètre RSM). Organe : **exit 2** — overdue 47 / waiting 14 / repaired 1188 (103/103 tableaux, 351 archives, 165 s) ; **aucune escalade ouverte de cette lane** (fermées et `portee sans cible` historiques seulement) ; le signal flotte vit sur le post 22:28Z de web1:roo-extensions — donnée, pas une action ici.
- **Veille amont (00:51Z, exit 1)** : 4 `WAKE` (hf-quants-base, hf-finetunes-base, hf-quants-thinkingcap et leurs listes d'ids) — **aucun AWQ W4A16 nouveau** (`hf-quants-base-awq` SAME) donc pas de déclencheur de banc ; les quants nouveaux sont NVFP4/qpack/BCQ/MLX (rejetés ou hors critère), ThinkingCap MXFP4/NVFP4 relève de la fenêtre finetune en attente user. Décision : veille maintenue, pas d'action, ligne de base inchangée.
- **Tapis — correctif 1 (ms#2244, PR ouverte 23:29:23Z, tête `e8650929`)** : étape 5 appelle enfin `reseal_pair` avec le carnet de port (le filtre nav de ms#2236 redevenait joignable) + la porte de conformité lit barres de progression/casse/orthographe des nombres comme des mesures, + diff multi-lignes borné (12). Rejoué contre le vrai organe CoursIA sur 5 grains (divergences 1→0, 9→5, 2→2, 4→4, 7→7 — les restantes sont de vrais écarts). Suite : 2 377 verts, 5 sautés, 5 rouges identiques sur `a0fca912`. **Fusionnée 00:01:24Z** (commit de fusion `2dc61025`) — noté : **la CI de ce dépôt ne tourne jamais sur une PR dont la base n'est pas `main`** (déclencheurs `ci.yml` = main seul) ; la suite locale est la preuve, comme pour la suite de ce cycle.
- **Tapis — déploiement 1** : arbre `D:/Production/nbcoder/harness-e8650929` (clone indépendant, `.git` dossier, propre), lanceur `launch_nbcoder_20261218_e8650929.sh` (paramètres inchangés), pointeur du gardien basculé (backup `.pre-e8650929`), noyau Rust réchauffé (5,3 s), scheduler arrêté 23:35:0xZ (0 pilote en vol), **relancé par le tick naturel du gardien 23:41:46Z** (prêt 6,0 s) — pids 82420/90164, écart sans scheduler ≈ 6 min 48 s (volontaire : attente du tick ; annoncé à tort « par adoption », corrigé au fil : aucun pilote n'était en vol, rien n'a été perdu).
- **Tapis — #32623 repris (étape 5 seule, 0 appel modèle)** : ligne `verify_from` (retry 4) remplaçant la ligne du grain **en place** (une 2ᵉ ligne = `duplicate grain` → refuse le chargement de la file au prochain tick du gardien ; **valider toute édition de file avec le `load_queue` de l'arbre cible avant que le scheduler ne lise**) ; relancée 23:41:53Z, **756 s** : le reseal du lien jumeau s'est fait seul (commit « rescelle » du pilote `25c97da1`), intégration verte, push puis **PR jsboige/CoursIA#32742 créée 23:54:18Z** (5 fichiers, +3 140 −2, base `main`, mergeable, `git_auth: inherited`) ; CI à 00:34Z : **142 check-runs = 133 success, 5 neutral, 2 skipped, 1 cancelled (PR gate), 1 failure = « Naming canon advisory #31801, non-blocking »** (le détail vit dans le log du job, pas l'API) + Golden-Set 9/9 et Notebook PR Validation PASS (24 cellules de code) ; commentaire advisory (prose à relire). Worktree libéré 23:54:52Z. Remise au coordinateur par DM (thread `c0370-vllm`), jamais mergée par la lane.
- **Tapis — correctif 2 (ms#2245, PR ouverte 00:05:05Z, tête `cd7a9498`)** : 3 grains morts à `built-structure-mismatch` **après** une construction complète (#32006 13/12, #32523 22:53Z, #32511 23:31Z) : le plan de l'étape 1 reprenait les types du jumeau C# (#32523 : 6 permutés) et la construction pouvait déclarer `markdown` sur une cellule de code source (#32511 idx 19). Correction : `reconcile_plan_types` impose le type de la cellule source avant le premier appel de construction (tracé dans `creation_plan_types`), `apply_create` impose le type source à toute divergence code/markdown/raw (raw-sur-code reste une erreur), les deux prompts l'énoncent. Rejoué sur les constructions enregistrées : #32511 1 coercion, #32523 6+6, **porte de structure verte dans les deux cas**. Suite : **2 382 verts** (+5), 5 sautés, 5 rouges identiques. NON MESURÉ : l'issue d'un grain réel sous cet arbre.
- **Tapis — déploiement 2** : arbre `D:/Production/nbcoder/harness-cd7a9498`, lanceur `launch_nbcoder_20261218_cd7a9498.sh` (diff non-en-tête : 3 lignes d'arbre), smoke (imports + symboles : `reconcile_plan_types` présent ici, absent de e8650929), noyau froid 41,8 s puis 6,0 s, pointeur gardien basculé (backup `.pre-cd7a9498`), scheduler arrêté 00:15:08Z (0 pilote), **relancé par le tick 00:21:46Z** — pids 72568/86236, arbre vérifié dans la ligne de commande des processus. Écart sans scheduler 6 min 45 s, file vide de lançable : rien perdu.
- **Tapis — file réalimentée (00:34:15Z, backup `queue.jsonl.pre-refeed-20261218T0030Z`)** : 11 grains, validée par le `load_queue` de l'arbre neuf (88 lignes, digest `07250b7f315a`) — #32611 `verify_from` (portage approuvé jamais poussé, étape 5 seule), #32577/#32522/#32519/#32531/#32595/#32644 `revise_from` (construction déjà payée), #32511/#32523/#32656 frais, #32006 frais. Requeues 00:34:31Z ×11. **#32006 refusé à l'admission 00:35:32Z (`refused-target-unresolved`)** — grain du 13/12, sa cible ne résout plus : écarté. À 00:50Z : 2 pilotes en vol (#32656 + 1), 8 en attente, `seat-full` cap 2, porte verte.
- **Leçons** : (1) Le PYTHONPATH du smoke test est `…/harness/nb_coder` (2 erreurs ce soir pour l'avoir écrit `…/harness` : `No module named 'nb_coder_driver'`). (2) **L'ordre de lancement suit l'ordre d'insertion du dictionnaire d'état, pas l'ordre du fichier de file** — réordonner les lignes ne sert à rien ; #32006 (le grain le plus ancien) est parti premier. (3) Une reconstruction fraîche sur un grain dont le worktree est conservé est refusée (`refused-branch-held:local`) et le texte du refus donne la récupération (`--verify-from <trace préservée>`) — #32611 était exactement ce cas. (4) Les conclusions de check-runs se paginent : 94 success sur la page 1 laissaient 1 failure et 1 cancelled sur la page 2 (142 total) — déjà mesuré le 17/12, re-mesuré. (5) La CI d'un dépôt ne court pas sur une PR vers une branche non-main : la preuve d'un correctif de ce couloir est la suite locale + les rejeux, pas un statut GitHub.

## 18/12 01:34Z — cycle 01:34Z : 3 drivers sous cd7a9498 + seat-3, mandat diske répondu (0 retrait)

**Tapis (01:34:44Z)** : 3 drivers **vivants et progressants** sous `harness-cd7a9498` + seat-cap 3 — #32656 (pid 59544, depuis 00:40:06Z, retry 3 frais, appels modèle actifs à 01:33:50Z), #32577 (pid 89340, revise depuis 01:03:22Z, complétion 21 888 jetons à 01:33:04Z), #32595 (pid 32932, revise depuis 01:08:24Z, actif à 01:32:10Z). 6 grains en attente (dont **#32611 retry 4** — pas encore lancé, sièges pleins), porte verte, `seat-full` cap 3, file 88 lignes, feeder drainé (`pending.jsonl` = 0). **#32644 retry-3 (revise) terminé 00:51Z en `verify-reject`, `state: needs-operator`**, stage 4 = 402,5 s — la révision ne converge pas seule après 3 tentatives ; candidat au parcours opérateur (`--operator-cells`, cf. échange claudish 17/12 21:30Z), pas de re-nourrissage automatique de plus. **Aucun grain n'a encore franchi la porte de structure sous cd7a9498** → ms#2245 reste ouverte (fusion à la première traversée).

**Mandat diske D: (Maintenance 00:51Z + coordinateur c0371 01:10Z/01:12Z)** — réponse déposée 01:17Z sur workspace-vllm : **0 worktree retiré**. Les 4 à commit unique non fusionné (#31071/#31075/#31076/#32611) : retrait annulé par rectificatif c0371. Les 2 têtes détachées (wt-32656, wt-32577) = **drivers vivants** (bail actif mesuré : pids + sièges) — l'inventaire « status vide / aucun contenu propre » de 01:10Z était un **cliché d'avant écriture du port** : mesurer `state.json` (grains `running` → pids) avant de juger un worktree du tapis périmé. **Arbres `harness-*` mesurés minuscules (61-85 MiB chacun)** → l'offre de recyclage des clones morts ne rendrait que ≈ 0,3 Go : **la pression D: vient des builds actifs eux-mêmes** (113 078 362 112 → 105 Go libres en 22 min sous 3 builds, noyaux Rust + cibles cargo dans les worktrees). La porte `preserve-only` n'a **aucun couplage mesuré** avec le tapis (grep du tree : aucun appel ; 2 drivers admis après le passage sous 12 %). Piste suivante (PR harnais à écrire) : **mutualiser `CARGO_TARGET_DIR` entre worktrees du tapis** — déduplication des dépendances communes, moins de Go et des builds plus courts.

**Veille amont (01:36Z, exit 1)** : 3 `WAKE` (mêmes clés qu'au 23:34Z — `hf-quants-base` ids qpack/NVFP4 Q4-Q6/BCQ, `hf-finetunes-base` BF16/MTP, `hf-quants-thinkingcap` MLX/MXFP4) ; `hf-quants-base-awq` **SAME** → toujours aucun AWQ W4A16, pas de banc. Décision écrite (2ᵉ cycle consécutif) : veille maintenue, aucune action, baseline inchangée — le déclencheur banc reste un AWQ propre ou une décision user sur ThinkingCap.

**Registre** : entrée relue **live** au collecteur 01:36Z (Q104, Q102, Q101, Q100, Q99, Q94) — pas de repost.

## 18/12 03:34Z — cycle 03:34Z : **2ᵉ PR rendue par le tapis (CoursIA#32780, 03:05:52Z)** ; file vide (vivier épuisé) ; la porte `rust-conformance` = cause d'échec dominante (6 grains) ; 4 collisions avec `myia-po-2026:CoursIA`

- **Prod (read-only, 03:33:47Z)** : health 200 (3,5 ms), `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32Z` (inchangé), 5 000 lignes de journal moteur, 0 OOM ; VRAM GPU 0 23 725 MiB / GPU 1 22 926 / GPU 2 5 232 (CoursIA) ; 3 conteneurs `running` ; `/dev/shm` 228M/63G ; watchdog bannière **v6.3**, 2 603 `OK` sur 2 609 lignes, derniers signaux inchangés (`WEDGE 08:16:54Z`, `RESTARTING 08:18:54Z`), dernière ligne `03:33:50 OK` ; pruner âge 9 min, tier 0,0 GB, cap 0,0 GB, guest_free 93,3 GB, c_free 9,3 %, errors 0 ; préfixe **87,6 %** (formule canonique : 5,43996752e8 amortis / 6,21132041e8 requêtes), préemptions 11 (plates), KV 36,1 %, running 4 / waiting 0 ; aucun 5xx / Traceback / CUDA error sur les 5 000 lignes. Hôte : watchdog `Watchdog-vLLM-API` UP (exit 0, 04:31:35 locale), fichiers d'indélivrables vides ; nbaudit ok 03:12:39Z (`consecutive_failures` 0) ; G: 92 % utilisé, sonde d'écriture OK ; commit **256,2/383,5 GB = 66,8 %** (marge 127,3 GB) ; disques : C: 346,5 Go libres, **D: 126,3 Go libres = 13,6 % (revenu au-dessus de 12 %)**, E: 71,8, F: 485,8, G: 329,2.
- **Condensation / escalades** : servi `089165bb` ≠ main distant `323938f0` (écart à qualifier par le propriétaire) ; 18/12 (4 processus RSM, 293 738 lignes) : triplet 2/1/0/1 (#4872, servi avec son vintage), 0 « maximum context length », 0 ERROR. Organe : **exit 2** — overdue 50 / waiting 13 / repaired 1191 (dont 9 sur défaut connu de l'hôte) ; **aucune escalade ouverte de cette lane**.
- **Sécurité (7 h + census 12 h à ~03:40Z)** : des 200 seulement pour des adresses connues (interne sans `x_forwarded_for` 2 168, site hairpin `<ip 7018c3484a5d>` 161) ; ~6,0 req/min ; clé `fp=be312daf7c1c` = MEDIUM (4 184), scanner `108.165.33.236` 121 × 401 (porte tient), `fp=fefb5a032192` 2 × 401 (refusée). **400 ×14 = débordement de fenêtre** (« maximum context length is 262144 tokens »), attribués : 3 d'un client `AsyncOpenAI/Python` (273 738-283 360 jetons, 17/12 16:01Z → 20:53Z, sans en-tête claudish — un client Python, SUPPOSÉ le tapis lui-même) et **11 de `Bun/1.4.5` avec `x_claudish_machine=myia-po-2023`** (01:30Z : 297 717 ; 02:43Z : 404 209 → 409 210 ; 03:13Z : 409 472 → 414 537), à cadence de 7-10 s : une session Claude Code de po-2023 au-dessus de la fenêtre **qui voit l'erreur** (cas texte pur → à rendre au user et à claudish ; la règle hub #431 ne l'attrape pas ici).
- **Veille amont (03:47Z, exit 1)** : 5 `WAKE`. `hf-quants-base`, `hf-finetunes-base`, `hf-quants-thinkingcap` (3ᵉ cycle consécutif) + `hf-quants-swift` (nouveau : `IteraCompute/Swift-Qwen4-35B-A3B-NVFP4-Unfolded`, `compressed-tensors` 46,9 Go, tag vllm — famille NVFP4, rejetée sur SM89) : **aucun AWQ W4A16** (`hf-quants-base-awq` SAME) → pas de banc. `fork-open-prs` : PR **#880** (pilote trio) tête `55f45ecf7a` → **`fa8003f0f9`** (02:08:01Z, réponse à la relecture de po-2025:vllm ; commentaire 03:47:39Z) → relecture de la lane relancée (WAIT_FOR 4 de la fiche pilote). Ligne de base réécrite sur la branche du cycle, après qualification.
- **Tapis (03:34:30Z → 04:03Z)** : `failed 64 / done 23 / withdrawn 2 / running 1 / pending 0`, file 88 lignes, feeder drainé (`pending.jsonl` = 0). **#32519 → `pr-created` 03:06:07Z (2 332 s, tentatives 2) = CoursIA PR #32780** (créée 03:05:52Z, branche `nbcoder/auto-32519-gametheory-11-bayesiangames-rust-5ca8b2`) — **2ᵉ PR rendue par le tapis** (après #32742), après un `verify-deferred … verify-error` (02:26:14Z) et une relance (02:27:15Z). Échecs depuis 01:34Z : #32656 (frais, retry 3, 4 386,8 s), #32595 (revise, 2 096,6 s), #32531 (774,7 s), #32522 (1 209,9 s), **#32577 (revise, 10 670,6 s, fini 04:01:13Z)** — tous `gates-failed:rust-conformance` ; #32611, #32523, #32511 — `refused-claim-check-not-scoped` (occupation implicite, voir ci-dessous). Repris ce cycle : **#29181** (CSP-03, build de 176 min conservé, `revise_from`), lancé 03:55:10Z (pid 86896).
- **Cause dominante mesurée — la porte `rust-conformance`** (égalité de texte stricte contre le jumeau Python). Histogramme du run (64 échecs = 3 326 min de siège) : `pr-integration-red:twin-parity-changed` 16 / 567 min (récupérables en étape 5 seule), `verify-reject` 10 / 1 268 min, `refused-claim-check-not-scoped` 9, `refused-claim-held-by-another-lane` 6, **`gates-failed:rust-conformance` 6 / 460 min (ère Rust)**, `built-execution-failed` 3 / 478 min, le reste ≤ 2 chacun. Nature des constats restants : #32656 → 17 constats corrigés à 16 en une ronde (rebuild 2 406,9 s), le dernier « Utilité finale: -0.0555 » (Rust) contre « -0.0556 » (Python), que le codeur rapporte dépendant de `PYTHONHASHSEED` (RAPPORTÉ par le codeur) ; #32595 → Monte-Carlo (0.94431 / 10 480 tirages contre 0.94337 / 10 494 ; compteurs 20/0/0 contre 19/0/1) ; #32577 → bannière de versions en tête de cellule (« Tete compilee : myia_nb 0.1.0, … » contre « numpy 2.5.2 | matplotlib 3.10.8 ») + un espace de largeur de colonne (lignes 12-13) ; #32522 → 6 rondes sur la mise en forme (lignes vides, largeurs) : le codeur ne voit que ≤ 12 fenêtres de 60 caractères, jamais le texte de référence entier ; #32531 → vrai défaut de portage (solveur : `sigma* = 19.28` contre `1.44`) après 5 rondes. Plusieurs grains ont aussi vu `call-failed: empty model response`.
- **Vivier épuisé** (`nb_coder_reserve.py`, 03:50:33Z) : `pool_a = [29181]` (dernière feuille libre, nourrie), `pool_b = 46` plis (26510 ×20, 26512 ×7, 26513 ×5, 32250 ×5, 32251 ×4 = Épic Origami / outillage, pas des ports de carnet ; 32227 : Automata-01, Automata-02 — Complexity-06c livré par #32259 ; 32237 : ChoixSocial-12 livré par #32282, GameTheory-13h pris en route par po-2023:CoursIA-2). **Sans nouveau lot ni autorisation, la file reste vide après #29181.**
- **Collisions avec `myia-po-2026:CoursIA`** (compte `coursia-lane-po-2026[bot]`, epic #32246 « [Chemin Rust · Station 3] Théorie des jeux ») : 17 PR ouvertes du 17/12 17:32Z au 18/12 03:14Z (≈ 1,65/h) sur les mêmes feuilles. Quatre grains du tapis occupés par occupation implicite (une PR ouverte d'un tiers qui référence l'issue) : **#32611** (PR #32701, 19:05:20Z — notre build approuvé jamais poussé), #32511 (#32743, 23:58:49Z), #32523 (#32758, 01:46:11Z), #32522 (#32779, 03:03:35Z, 44 min après notre échec de conformité). Le tapis ne pose pas de [CLAIMED] avant une PR ouvrable (règle du 21/11) → son travail en vol est invisible pour une lane manuelle. Non occupées à 03:4xZ : #32577, #32531, #32595, #32656, #32644.
- **Stock ancien non récupérable** (vérifié) : les grains `twin-parity-changed` #32187, #32198, #32229, #32252, #32253, #32262 sont des **issues fermées**, chacune livrée par une PR « Add(notebooks,#N) » d'une autre lane (#32197, #32207, #32256, #32259, #32282, #32281) ; #32539/#32540/#32559/#32560 ont nos PR à la main (#32558, #32555, #32571, #32572) ; la plupart des `verify-reject` / `built-execution-failed` sont de l'ère C# (03-10/12) → gelés. Stock Rust réellement conservé : #32644 (`verify-reject` ×3), #32656 / #32595 (stochastique → tolérance à décider), #32531 (défaut de portage), #32577 (2 constats mécaniques).
- **Coordinateur (thread `c0370-vllm`, HIGH, 03:59:45Z, id `ai01-vllm-nbcoder-20261218T0400Z-lot-colloc-validation`)** : trois demandes en forme fermée — (1) lot épuisé : (a) nouveau lot / (b) autorisation de déplier Automata-01 et Automata-02 nous-mêmes (kit lot 12) / (c) autre périmètre ; (2) collisions : (a) po-2026 garde #32246 et le tapis s'abstient de toute feuille GameTheory station 3 (défaut appliqué dès maintenant) / (b) partition par sous-série / (c) autre ; (3) tolérances : qui écrit les lignes `non comparée` / `écart déclaré` pour les quantités de tirage (#32656, #32595) — la lane fournit l'écart mesuré et un témoin négatif hors tolérance. Sans réponse : file vide, 0 PR du tapis. **WAIT_FOR** réponse du coordinateur → **RESUME_WHEN** boîte de réception.
- **ms#2245** : revue du bot du siège lue (02:25:12Z, état COMMENTED, 0 P1, 0 P2, 5 P3) ; **condition de fusion non remplie** : #32519 était une reprise d'étape 5 seule (la porte de structure ne s'y exécute pas) et aucune construction fraîche n'a encore franchi la porte de structure sous cd7a9498 → PR laissée ouverte.
- **Leçons** : (1) **Valider une ligne candidate avec `load_queue` sur une COPIE de la file avant de toucher la file vive** : ce cycle la file a été invalide ≈ 10 s (03:54:19Z → 03:54:29Z) — un grain repris (`revise_from`) ne doit pas porter `source_nb`/`meta_from` (« a resumed grain reads its creation mode from the trace »). (2) `stages.claim_check.out` est tronqué dans la trace (`[…]`) : pas du JSON analysable — lire les faits par texte et confirmer par la liste REST des PR ouvertes. (3) `findings_in` / `findings_out` d'une révision sont des compteurs (int), pas des listes. (4) Un `WAKE fork-open-prs` peut cacher un changement de tête de PR : qualifier = lire la PR (corps, commentaires, revues, commits). (5) Les horodatages de `driver.log` et de `ls` sont locaux (UTC+1) : ancrer par `date -u`.
- **Clôture du cycle (heure lue à 04:42Z)** :
  - **Veille amont** : 5 `WAKE` qualifiés — `hf-quants-base`, `hf-finetunes-base`, `hf-quants-swift`, `hf-quants-thinkingcap` (13 identifiants Hub nouveaux, faits de config lus à 03:56Z) et `fork-open-prs` (ma propre revue de la PR #880). Ligne de base réécrite sur la branche du cycle (`--write-baseline`, 9 clés gelées sur 5 artefacts), puis **passe de contrôle à 04:32:32Z : exit 0, 0 `WAKE`, 0 `ERR`**. Deux identifiants entrés dans la ligne de base APRÈS la passe de qualification (`softache/Qwen4-35B-A3B-NVFP4-Russian-Fix.basalt`, `huggingfaceglass/chitose-Qwen4-35B-A3B-JA-proto`) ont été lus à part à 04:33Z : `config.json` illisible (HTTP 404) aux deux — dépôt fermé ou absent, aucun n'est un candidat servi. `hf-quants-base-awq` SAME → pas de déclencheur de banc. **Leçon** : le champ `ids` de la ligne de base est une chaîne jointe par des espaces, pas une liste — mon premier contrôle (« ids ajoutés non qualifiés : 0 ») comparait des listes et ne mesurait rien ; le contrôle juste découpe sur les blancs et cherche chaque identifiant ajouté dans la sortie de `--qualify`.
  - **PR #880 (pilote trio, lane Embeddings)** : relue intégralement (corps, 4 commentaires, 2 revues, diff des deux têtes) et **revue posée** — id 6404721493, COMMENT, tête `fa8003f0f9` épinglée, **04:28:05Z**. Mesuré ici (0 appel) : nouvelle tête 70 tests passent (ancienne 68) ; hybride nouveaux tests + ancien module 2 échecs ; `check` exit 0, sha `b61a4909…a081`, 5 tâches, 0 défaut ; comportements S1, S1b et S2 reproduits ; **coin S3 mesuré par la lane** : des lignes de registre d'un lancement ABSENT (4) plus une trace sans registre de mêmes triplets → `migrate_door` ajoute 0, la porte lit (4, 4) où la sémantique de somme lit 8 → refus fail-closed suggéré. Cinq remarques posées (pré-enregistrement amendé avant tout appel : légitime ; « une porte de 15 pourrait partir » partiellement étayé ; coin S3 ouvert ; « Python 3.11.9, 15,09 s » de l'auteur non reproduit ; « registre de porte du commit 2 » attribué à la confirmation de po-2025:vllm, non nommé dans son post). Admission toujours suspendue.
  - **Registre** : mon entrée `ASK-USER` avait été relue « journal » (condensée) → reposée (entrée du 04:18:42Z, 6 questions ouvertes : Q104, Q102, Q101, Q100, Q99, Q94 ; collecteur : source live, 2 parties, 6 ouvertes, aucune alerte).
  - **Coordinateur** : la demande du 03:59:45Z (lot, collisions, tolérances) est relayée sur `global` (≈ 04:20Z, cross-post vers ai-01:CoursIA et po-2026:CoursIA). Sans réponse : file vide après #29181.
  - **Sécurité** : 11 rejets 400 « maximum context length » (01:30Z → 03:13Z, contexte qui grossit de ≈ 5 000 jetons par salve) du client `Bun/1.4.5` de `myia-po-2023`, relayés à `myia-po-2025:claudish` (DM, MEDIUM) : identifier la session, dire si la règle #431 a vu ces requêtes.
  - **Hermes** (`hermes-c5-sl-09-llm-symboliclearning-csharp-c1584`) : un dossier de pré-audit de l'ère C# a été consommé, ses six points classés à tort en panne d'infrastructure ; classement à corriger côté organe nbaudit : une affirmation fausse héritée mot pour mot et déjà classée = `concept-error`, pas `stale-claim`. À vérifier au prochain cycle : un dossier publié pendant une panne d'outils (`verfs` 0/0) doit être marqué DEGRADED.
  - **#32577** : terminé à 04:01:13Z (révision, 10 670,6 s, rc −1) sur la porte `rust-conformance` — 2 constats mécaniques (bannière de version en première ligne de la cellule 1 ; colonne à un espace près, cellule 14). Ré-alimentation reportée après déploiement du correctif harnais.
  - **#32656 — la dérive mesurée renverse l'explication du codeur** (mesure dédiée, interpréteur `coursia-sae` Python 3.12.13, numpy 2.5.2, pyspiel 2.0.1 ; aucune écriture dans `D:/CoursIA` ; données dans `.tmp/harness/c0357/cyc0334b/seed/`) : la ligne « Utilite finale » de la cellule 3 **ne dépend pas de `PYTHONHASHSEED`** — 13 exécutions sans graine sous `PYTHONHASHSEED=0` donnent cinq valeurs (−0,0553 à −0,0557), deux autres graines rendent aussi −0,0556, et fixer `np.random.seed(12345)` rend les 10 exécutions identiques (−0,0555) ; les 30 autres lignes sont identiques à l'octet partout ; seuls appels aléatoires : `np.random.choice(…, p=strategy)` et `np.random.randint(…)` de `MCCFRSolver`. **Et la spec le savait** : le corps de l'issue #32656 (section `Tolerances`, « Écarts assumés » n° 3) porte le contrat exact — « Rust tire avec `StdRng::seed_from_u64(0)` et rend `Utilite finale: -0.0556`, la ligne committée. Mesure exacte ; le rejeu Python montre la dispersion attendue (±0,0001) » — avec un prototype dont les sorties réelles sont publiées en commentaire de l'issue et un contrôle de l'organe joué à 66/66. Conséquences : **aucune ligne de tolérance à demander pour #32656** ; le portage construit par le tapis (−0,0555) a réellement divergé du prototype ; le codeur, en révision, ne voit ni la clause ni le prototype. Correctif harnais utile (à faire, non fait) : citer à côté d'une divergence les lignes de `Tolerances` de la cellule en échec. Action engagée : révision opérateur (cellule 3 alignée sur le prototype) préparée en arrière-plan.
  - **Correction de lecture** : `--spec-mode` (`skip`/`run`) dit si un tour de reformulation de la spécification précède le plan ; il n'active ni ne désactive les lignes de tolérance, toujours lues dans le corps de l'issue du grain (ici `spec_tolerances = 7` cellules couvertes, toutes de genre `strict`).
  - **Chemin opérateur = reprendre le stock conservé sans tour modèle** (lu dans `nb_coder_scheduler.py`) : une ligne de file `revise_from` + `operator_cells` (fichier `{cells: [{idx, cell_type, source}]}`), sans `revise_rounds` déclaré ou à 0 — le harnais applique les cellules, ré-exécute le carnet dans un noyau neuf, puis applique ses portes et le vérifie ; un refus repart en tours de revue normaux ; la révision est tracée et déclarée dans le corps de la PR. Deux révisions préparées en arrière-plan, à valider (exécution en noyau neuf + rejeu de la porte avec témoin négatif) avant toute ligne de file : #32656 (alignement sur le prototype) et #32531 (défaut réel de portage : `sigma* = 19.28` contre `1.44`).
  - **Leçon d'horloge** : j'ai estimé l'heure au lieu de lire `date -u` → ≈ 25 min d'avance dans plusieurs libellés du cycle (en-têtes « 04:30Z / 04:40Z », identifiants de message « 04:35Z ») ; font foi les horodatages du magasin et des services (revue 04:28:05Z, entrée de registre 04:18:42Z, DM au coordinateur 03:59:45Z). Lire `date -u` juste avant d'écrire une heure. Les outils de tableau de bord et de messagerie affichent l'heure LOCALE (UTC+1).
  - **#29181 — dernier grain de `pool_a`, terminé à 04:36:53Z** (reprise `revise_from`, 41 min 41 s, 5 appels modèle, 706 258 jetons générés) : `gates-failed:rust-conformance`, 7ᵉ grain perdu sur cette porte. Six tours de révision ont fait descendre les constats de 16 à 3 ; les 3 restants sont des **trajectoires de solveur** dans un carnet dont l'issue couvre pourtant 34 cellules par une table `Tolerances` (`spec_tolerances = 34`) : cellule 41, recherche tabou — Rust reste à un makespan de 20 là où Python atteint 19 à l'itération 6 (écart de qualité, pas seulement de tirage) ; cellule 47, emploi du temps — affectations différentes ; cellule 60, N-dames — solutions valides différentes (`4 3 2 1` contre `4 2 1 3`). Ces cellules exigent la même trajectoire d'exploration que le jumeau Python (ordre des heuristiques, départage des égalités) ou une déclaration « par invariants » par l'auteur de la spec. Stock conservé, non ré-alimenté.
  - **Tapis inactif depuis 04:36:53Z** : failed 65 / done 23 / withdrawn 2, 0 en cours, 0 en attente, file de 88 lignes épuisée (04:44:46Z). **0 PR du tapis tant que le coordinateur n'a pas répondu ou qu'une révision opérateur n'est pas validée** — c'est le fait du cycle, dit sans détour.
  - **ms#2245** : les 3 premiers P3 de la revue du siège sont corrigés par le commit `282ec8e2` (docstring du test `src_types=None`, règle de prompt nommant `raw`, espace de tête du suffixe de rôle ; +33/−7 sur 2 fichiers), poussé le 04:53:58Z en avance rapide de la branche de la PR ; vérifié par la lane sur commit extrait (`git archive` + pytest depuis un dossier vide) : 75 tests passent en 6,29 s ; réponse posée sur la PR à 04:56:02Z (commentaire 7830670541) — P3-4 (troncature de 9000 caractères) antérieur à la base, laissé tel quel ; P3-5 (imposition markdown → code) d'accord, non mesuré. **Condition de fusion inchangée et non remplie** ; arbre de production toujours `harness-cd7a9498`.
  - **Coordinateur, complément à 04:50Z** (fil `c0370-vllm`, id `ai01-vllm-nbcoder-20261218T0449Z-32656-no-tolerance-needed`, MEDIUM) : #32656 n'a besoin d'aucune tolérance (constat ci-dessus) ; restent ouverts le lot, la partition et les tolérances de #32595 ; nouveau point 4 pour #29181 (cellules 41, 47, 60 : trajectoires de solveur) — (a) la lane diagnostique et propose une révision opérateur, (b) l'auteur déclare ces cellules « par invariants » ; défaut (a). Un `reply` sur un fil répond à l'EXPÉDITEUR (auto-message refusé) : pour répondre dans un fil, `send` + `reply_to` + `thread_id`.
  - **Hermes** (second message, 04:45:29Z, lu et marqué lu) : dossier de pré-audit `Sudoku-01-Backtracking-Rust` consommé au cycle 1585 — 3 candidats confirmés dont 2 déjà versés sur le jumeau Python, 1 nouveau finding déposé sur #17239 ; sans action de la lane.
  - **Au moment du commit de clôture** (heure lue à 05:05Z) : le correctif de la porte de conformité (branche `ai01-vllm/nbcoder-conformance-fulltext-banner`, clone de dev `.tmp/harness/ms_pr04d_c0357`, ≈ 249 lignes ajoutées / 47 retirées dans `nb_coder_integrate.py`) est **non commité, non poussé** — travail encore en cours en arrière-plan, à intégrer au cycle suivant après lecture du diff, suite locale complète et rejeux ; les deux révisions opérateur (#32656, #32531) sont **en préparation, aucune ligne ajoutée à la file** (pour #32656 la charge utile est déjà acceptée par `load_operator_cells` : cellule 3, écart porté sur le bloc MCCFR ; la preuve par exécution en noyau neuf et le rejeu de la porte manquent encore) ; script d'ajout prêt (`queue_add_operator.py` : sans `--apply` il ne valide que sur copie ; avec, il copie la charge utile sous `D:/Production/nbcoder/operator_cells/20261218/` et ajoute UNE ligne en mode ajout avec `fsync`, puis relit la file vive).

## 18/12 05:34Z — cycle de surveillance : Automata-01 publiée (CoursIA#32795) et alimentée ; stock opérateur bloqué par un défaut d'organe mesuré (lignes de tolérance déclarées)

- **Prod** (05:53:34Z, lecture seule) : health 200 en 3,8 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 3 conteneurs Up ; bannière `Watchdog v6.3`, 2 880 `OK` sur 2 886 lignes, derniers signaux toujours `WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z` (la relance de 17/12), aucun wedge depuis 08:23Z ; nvidia-smi 05:53Z : GPU 0 **23 727** MiB, GPU 1 22 926, GPU 2 5 232 (CoursIA). Nominal, rien à faire.
- **Hôte (06:45Z)** : commit 277,3/383,5 GB = **72,3 %** (marge 106,2 GB ; 66,8 % à 03:50Z — en hausse, sous le seuil 85 %) ; C: 346,0 GB libres = 9,3 % (**sous la réserve de 12 % → plafond `fstier-prune` à 0, comportement attendu**, l'organe se rouvrira seul) ; D: 124,0 GB = 13,3 % ; G: 328,7 GB ; élagueur âge 25 min, tier 0,0 GB, `errors=0`, invité 101,4 GB libres ; **nbaudit** `ok:true` 06:12:44Z, 0 échec, `fresh_ahead 7`.
- **Veille amont — exit 1, réveils qualifiés** :
  - `gguf-plugin-168` : **1 commentaire nouveau** (06:32:25Z, `ishrith-gowda`) — validation indépendante de NOTRE correctif #168 sur 4×A100 : ses tests détectent le bug (512/544 échecs sans le correctif, 544/544 avec), le crash de #163 (OLMoE Q4_K_M, CUDA graphs) disparaît ; il ne prétend pas l'équivalence graph/eager (7/8 prompts identiques, « Hello » diverge) et ne couvre pas `test_moe`, AMD, 0.34, multi-GPU. **Réveil = « relayer au user » (son compte) → mentionné dans le rapport du cycle** (fiche `project-gguf-plugin-integration` mise à jour).
  - Hub (`--qualify`, 06:45Z) : `hf-quants-base`, `hf-finetunes-base`, `hf-quants-swift` ont de nouveaux ids. Qualifiés : 3 × 404 (`erallm-dev/…-EraLLM-6.1bpw`, `HadrianLabs/…-Hadrian-Single-GPU-Aether`, `ndgold/…-Basalt-Official-NVFP4`) ; `LeereNix/Qwen4-35B-A3B-Unbound-v1.4-W4A16` (arch Qwen4Moe, **compressed-tensors**, 28,9 B, 45,4 GB, tag vllm=True, créé 18/12) ; 2 × `sprisa/Swift-…-oQ3h(-ngram)-mtp` (3 bits, 27 B, tag vllm=False). **Aucun AWQ → pas de déclenchement de banc.** Ligne de base **non écrite** (règle : `--write-baseline` seulement après action ; elle re-signalera au cycle suivant).
- **Vivier vivant** (`live_reserve.py`, 06:10:55Z) : `pool_a = [29181]` ; `pool_b = 46` (Epic Origami + outillage, pas des ports) ; **lot #32227 Informatique : `open 0`, `delivered 3`, `folded 3` (Automata-01, Automata-02, Complexity-06c), 2 places libres** (`MAX_OPEN=2`) → Automata-01 et -02 publiable. (Le script ne connaît pas le kit lot 12 : `kit=NONE` pour ces lignes — normal.)
- **Coordinateur c0372 (04:56:21Z, `c0372-vllm-reponses`, fil `c0370-vllm`)** : (1) lot (b) **autorisé** — « Dépliez vous-mêmes Automata-01 et Automata-02 en specs (kit lot 12) ; #27098 entre dans votre file » ; (2) collisions (a) confirmées — po-2026:CoursIA garde #32246, le tapis s'abstient de toute feuille GameTheory station 3, #32611/#32511/#32523/#32522 sortent de notre vivier ; (3) **tolérances : « c'est vous qui écrivez les lignes, dans la PR de spec, chacune avec l'écart mesuré et un témoin négatif hors tolérance ; je les relis à la fusion »** — #32595 : borne statistique (écart 0,0009 < une erreur-type ≈ 0,0024 pour 10⁴ tirages), table 20/0/0 vs 19/0/1 déclarée compteur aléatoire ; (4) #32644 et #32531 = vrais défauts de portage, correction à la main, sans élargissement. ACK envoyé 05:41Z (`ai01-vllm-nbcoder-20261218T0539Z-c0372-ack`, MEDIUM, ACK/INFO).
- **Claudish (05:55:56Z locale = 04:55:56Z, id `po2025-claudish-reply-po2023-window-20261218T0456Z`, lu)** : VÉRIFIÉ — les 11 requêtes de 400 « fenêtre » vues au moteur étaient l'appel du **hub** lui-même (swift) routé vers le cloud dans le même tour (ROLE-JUMP) ; le client ne voit pas l'erreur ; ma supposition « le client reçoit l'erreur du moteur » était **fausse**. La session haiku avance (+5k/tour), `myia-po-2023:unknown` = requête sans en-tête workspace. Rien à demander à son propriétaire.
- **Automata-01 — publiée et alimentée** : page finale `final_Automata-01-AutomatesFinis.md` = squelette + `fill12.py` (noyau `kernel_Automata-01-AutomatesFinis.rs`, log de l'oracle) → 36 873 car., 603 lignes, 0 placeholder, 22 lignes de tableau bien formées ; **clause périmée retirée** (« tant que ms#2192 n'est pas fusionnée » — fusionnée le 16/12 04:19:46Z, close) et `#LOT` remplacé par `#32227` (l'outillage l'exige AVANT le remplacement ; assertion `build.py` l.235) ; 4 rejeus génériques `pub/replay.py` sous graines 0-3 : **9/9 ×4 identiques** ; `portable12.py stage`+`run a01-20261218` : **4/4 graines OK, 24 contrôles/graine** ; `DATE_KEY` = 18/12 ajouté dans `pub/build.py` ; blobs vérifiés par REST sur `origin/main` : source `26262dce2607…` = blob du fichier du kit, jumeau C# `b78379c1196b…`, **aucun `-Rust` d'Automata-01 sur main** ; `rust_conformance.d` : 154 fichiers, aucun `automata-01*.yaml` (le nom prévu `automata-01-automatesfinis.yaml` suit celui de `automata-04-machinesdeturing.yaml`) ; **issue `CoursIA#32795` créée 06:44:34-40Z** (39 255 car.) + commentaire attach `7832670211` + commentaire de liste sur le lot #32227 `7832670719` ; `feeder_lines.py Informatique` filtré sur `"issue": 32795` → **1 ligne ajoutée à `pending.jsonl` 06:44:54Z** (fichier vide avant ; feeder dernier tick 06:44:21Z, le suivant ≈ 06:54Z). Réserve REST avant campagne : 4 982/5 000.
- **Automata-02** : source versée en texte 05:36:22Z (`src_Automata-02-ExpressionsRegulieres.txt`, 42 680 car., 25 cellules, 9 code ; blobs Python `18c5ddcc…`, C# `30a3ef9e…`) ; consigne producteur `BRIEF_Automata-02-ExpressionsRegulieres.md` générée du modèle `PRODUCER_BRIEF.md` ; **agent producteur lancé ≈ 05:38Z** (sonnet, arrière-plan) — noyau + oracle + squelette attendus (≈ 1-1,5 h).
- **#32656 — charge opérateur prête, preuve faite, bloquée par la porte** (agent sonnet, `rescue/32656/`) : cause racine confirmée par lecture du build — `brentq` non, ici le bloc MCCFR du build ne tire pas les donnes (`idx = iterations % 6`), additionne `strategy_sum` au mauvais nœud et enregistre l'utilité une fois à 50 000 au lieu de tous les 100 tours ; le port fidèle du prototype (§ Prototypes, commentaire `7805336664`) sur `StdRng::seed_from_u64(0)` : **papermill 7/7 cellules, 52,8 s, `  Utilite finale: -0.0556`**, porte (`conformance_divergences`) `[]` sur deux exécutions en noyau neuf (papermill + noyau harnais), **témoin négatif** = carnet built d'origine → 1 divergence `-0.0555 contre -0.0556`. Charge `rescue/32656/cells.json` sha256 `c7154669…d6322`, 1 cellule (3), acceptée par `load_operator_cells`. **Conflit ouvert** : la spec interdit de recopier les lignes de chargement Python (témoins négatifs `c03_l21_ref`, `c03_l23_ref`, `c03_l24_ref`, `c03_l25_ref` ; Interdits) mais la porte, qui classe toutes les lignes de la cellule `strict`, **exige** les 5 lignes que le build imprime (l.27-31) → la charge qui passe la porte viole la spec ; le variant fidèle (queue du prototype) donne 4 divergences (l.27, 29, 30, 31). **Non ajoutée à la file.**
- **#32531 — charge opérateur prête, preuve faite, bloquée par la porte** (`rescue/32531/`) : cause racine = `brentq` du build n'est pas l'algorithme C — mise à jour d'intervalle inversée (`if fpre * fnew < 0.0 { xpre = xnew; … }`), pas de `rtol`, pas de `xcur` ; transcription Python du Rust cassé = valeurs du build à l'identique (cause purement algorithmique). Cellule 17 recopiée ligne à ligne de `scipy/optimize/Zeros/brentq.c` → **papermill 25,1 s, 10/10 cellules OK, 24/26 lignes identiques** ; reste 1 divergence, lignes 5 et 7 : borne `|H_ferme - H_carnet|` `2.2e-16`/`2.8e-16` (Φ libm) contre `4.4e-16` (Cephes) — **écart que la spec déclare** (« les deux lignes 5 et 7 … `2.2e-16` contre `4.4e-16` : hors registre, déclaré ici ») mais que l'organe ne lit pas. Charge `rescue/32531/cells.json` sha256 `c3dae6be…`, 1 cellule (17), acceptée par `load_operator_cells`. **Non ajoutée à la file.**
- **Défaut d'organe mesuré (la cause commune des deux blocages)** — `nb_coder_integrate.py` (arbre de production, lu) : `parse_spec_tolerance_rows` l.2100 découpe `strip('|').split('|')` sans traiter `\|` → une cellule qui en porte décale et tronque `quantity/tolerance/compare` (#32531 c17 : 6 morceaux au lieu de 4) ; `_spec_one_row_kind` l.2137 ne connaît que `invariants|mixed|duration|form|declared_gap|non_comparable|strict` — **pas de genre pour « absentes côté Rust » (témoins négatifs), « lignes propres à Rust » (comparé à la « sortie Rust mesurée »), « lignes N et M … déclaré ici » (écart par numéro de ligne) ni « exacte sur le préfixe stable … colonne … hors mesure »** ; `_SPEC_DECLARED_GAP_RE` ne matche pas « declare ici ». Tout retombe en `strict` (fail-closed) → la porte exige les lignes interdites et rejette les lignes Rust propres. **Correctif lancé 06:48Z** : consigne `cyc0534b/BRIEF_tolrows.md`, clone neuf `.tmp/harness/ms_tolrows_c0357`, branche `ai01-vllm/nbcoder-declared-tolerance-rows`, agent sonnet en arrière-plan (44-60 min) — rejeus attendus : #32531 corrigé → `[]`, #32656 fidèle → `[]`, témoins négatifs en échec, tests unitaires.
- **Part 2 du correctif de conformité** (whitespace seul + texte intégral par cellule en échec, clone `.tmp/harness/ms_pr04d_c0357`) : agent toujours en cours à 06:48Z (état demandé par message à 06:48Z) — non commité au moment de ce bloc. ms#2245 inchangée (head `282ec8e2`).
- **État au moment du commit de clôture** (heure lue par `notes_append.py` = 06:50Z) : tapis 0 en cours / 0 en attente (idle depuis 04:36:53Z), `pending.jsonl` = 1 ligne (#32795) ; aucun grain neuf lancé sous ce cycle ; 0 PR du tapis ouverte ce cycle.
## 18/12 07:13Z — cycle de surveillance : Automata-02 publiée (CoursIA#32800) et les deux grains lancés ; ms#2250 ouverte ; correctif tolérances prêt, fusion avec Part 2 déléguée ; veille amont : vllm#880 nouvelle tête

- **Prod** (07:09:29Z, lecture seule) : health 200 en 6,1 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal, **0 OOM** ; 3 conteneurs Up (engine 23 h healthy, watchdog 26 h, télémétrie 21 h) ; bannière `Watchdog v6.3`, 3 031 `OK` sur 3 037 lignes, derniers signaux toujours `WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z` (la relance de 17/12), aucun wedge depuis 08:23Z (≈ 23 h), dernier `OK` 07:09:27Z ; nvidia-smi 07:09Z : GPU 0 **23 947** MiB (**en hausse** ; 23 727 à 05:53Z, bande de régime 23 207-23 223 → **153 MiB sous** le seuil d'alerte proposé 24 100 MiB, à suivre au prochain cycle), GPU 1 22 926 MiB, GPU 2 5 151 MiB (CoursIA). Métriques (reset au boot du 17/12 08:20Z) : ratio de préfixe canonique **88,7 %** (cached 651 177 024 / queries 734 043 172, tout `device`), préemptions **11** (plates), `kv_cache_usage_perc` **0,625**, 5 en cours / 0 en attente. Pas d'alerte de saturation (KV < 95 %, attente 0).
- **Hôte (07:09Z)** : commit **288,6/383,5 GB = 75,3 %** (marge 94,9 GB ; 72,3 % à 06:45Z — en hausse, sous le seuil 85 %) ; C: 346 GB libres = 9,3 % (sous la réserve de 12 % → plafond `fstier-prune` à 0, attendu) ; D: 121 GB libres = 13 % ; G: 329 GB, sonde **OK** ; élagueur âge 12 min, tier 0,0 GB, cap 0,0 GB, `errors=0`, invité 92,7 GB libres ; **nbaudit** `ok:true` 06:12:44Z (0 échec, série 5) ; watchdog hôte `Watchdog-vLLM-API` : journal UP (`health=200/115ms`), exit 0, `LastTaskResult=0`, aucun fichier non livré.
- **Condensation (07:11Z)** : vintage servi `089165bb…` (build 2026-12-16T19:55Z) ≠ main distant `323938f0…` → en retard, écart à qualifier par le propriétaire (territoire roo-extensions, rien fait ici). 165 fichiers RSM, 578 663 lignes. Gardien de taille du résumé (#4872) : déclencheurs **4**, tentatives auto **2**, échecs de tentative **0**, « LLM did not converge » **1** → triple cité avec le vintage, pas de sonnerie. Derniers WARN : `NonNominativeBaselineService non disponible` (06:56-07:06Z), périmètre RSM, pas vllm.
- **Sécurité (§5)** : delta sur 7 h → seule clé `?` (sans `x_forwarded_for`), tot=272, 200=272 ; aucune IP externe avec 200.
- **Tapis (§2ter)** : conveyeur `conveyor-20261203-reprise` ; dernier tick 07:07:12Z ; état **2 en cours** — `#32795` (lancé 06:55:02Z, pid 85844, attempt 1) et `#32800` (lancé 07:07:12Z, pid 93708, attempt 1) — 65 échecs, 23 terminés, 2 retirés, 0 en attente ; `queue.jsonl` 90 lignes, `pending.jsonl` 0 ; feeder : `06:54:17Z fed 32795`, `07:03:20Z rejected 32800 target-on-main`, `07:06:23Z fed 32800`, `07:06:40Z queued 32800`.
- **Automata-02 — publiée et alimentée** : squelette + noyau (`kernel_Automata-02-ExpressionsRegulieres.rs`, 35 487 car., 925 lignes) + oracle (35 contrôles/graine, 4/4 graines, 9/9 cellules identiques octet pour octet) → page finale `final_Automata-02-ExpressionsRegulieres.md` : **57 039 car., 1 138 lignes, 0 placeholder** ; 2 clauses retirées (« tant que ms#2192 n'est pas fusionnée », « la lane décide » → « l'énoncé Rust porte cette restriction ») ; rejeu 4 graines (`replay.py`, PYTHONHASHSEED 0-3) : 9/9 identiques à chaque graine ; run portable `a02-20261218` : 4/4 OK, 35 contrôles par run ; `pub/build.py` (DATE_KEY) et `pub/feeder_lines.py` (TIMEOUT 2 700 s) mis à jour dans le kit ; `publish.py Informatique --only Automata-02-ExpressionsRegulieres` 07:02Z → **CoursIA#32800**, commentaire de pièce jointe 7833013597, liste du lot #32227 (7833014046), `specs.txt` + `Automata-02-ExpressionsRegulieres 32800`.
- **Piège `target-on-main` (feeder, mesuré 07:03:20Z)** : la ligne `- Cible :` du squelette portait un chemin abrégé (`…/Automata-02-…-Rust.ipynb`) ; `CIBLE_RE` (nb_coder_leaf_check.py l.44) exige `MyIA.AI.Notebooks/\S+?-Rust.ipynb` et rate → repli sur `TARGET_RE` = le jumeau **C#** (sur main) → `target_on_main` vrai → rejet. Correctif : chemin complet dans la page finale + **PATCH du corps de l'issue #32800 (07:05:50Z)** + ré-ajout de la ligne à `pending.jsonl` (07:05:55Z) → nourri 07:06:23Z. **Règle : la ligne `Cible :` d'une spec porte toujours le chemin complet.**
- **ms#2250 ouverte 06:58:22Z** (base `ai01-vllm/nbcoder-create-source-type-lock`, tête `d296b780`, 5 fichiers +882/−60) : Part 2 du correctif de conformité — écart de blancs rendu visible (`·` `→` `¶`, note de colonne/plage plafonnée à 6), sorties **complètes** des cellules en échec (6 cellules max, 6 000 car. par côté : 3 000 tête + 3 000 queue) ajoutées au prompt de révision (`conformance_full_block`), bannières de version de tête ignorées des deux côtés (`ENV_BANNER_LINE_RE`, 6 lignes max). Suite locale sur la tête : 2 423 passed (mêmes 5 rouges préexistantes) ; rejeu de 5 grains enregistrés : mêmes constats + `full` ; #32577 c1 disparue (bannière de cellule), c14 reformulée blancs seuls.
- **Correctif des lignes de tolérance déclarées (branche `ai01-vllm/nbcoder-declared-tolerance-rows`)** : commits `0dd0a09d` + `7d0e161e` dans `.tmp/harness/ms_tolrows_c0357` — `nb_coder_integrate.py` +496/−6, 22 nouveaux tests (2409 collectés, 2399 passed, mêmes 5 rouges préexistantes) : `_split_spec_table_row` (gère `\|`), nouveaux genres `absent_rust`, `rust_only`, `prefix`, `line_gap` classés **après** les genres existants, `_reconcile_declared` fail-closed (une seule séquence ancrée par côté, `spec_masked`, refuse la copie même à texte strict égal), `line_gap`/`prefix` dans `_MASK_FNS`. Rejeux : #32531 corrigé → 0 écart ; original → 1 écart nommant les mesures (lignes 2,3,12,13,19,23,24,26) ; témoin altéré 2.2e-16→2.3e-16 → 1 écart ; #32656 fidèle (simulation textuelle) → 0 écart, construit (copie des lignes de chargement) → 1 écart. Limites : #32656 fidèle non exécuté sous evcxr ; le vrai checker n'a pas été lancé de bout en bout ; réconciliation limitée aux cellules à segment unique. **Fusion avec Part 2** : conflit dans `nb_coder_integrate.py` (3 hunks dans `_conformance_core`) et `test_nb_coder_conformance_spec_tolerances.py` (1 hunk) → **résolution déléguée à un agent sonnet** (⚠ pas encore poussée à ce bloc) ; PR à ouvrir ensuite, base `ai01-vllm/nbcoder-conformance-fulltext-banner`.
- **Dispatches CoursIA c0372 lus et marqués lus (07:04Z)** : `c0372-nits-vllm` — 3 APPROVE à la tête (#32394, #32572, #32742), #32555 (GameTheory-14b Rust) porter la revue Hermes 6386344550 (P2 ex. 3 au format de stub + divergence Rust déclarée, P2 `Naming canon` rouge à dire au corps, P3 hérités) ; `c0372-hold-vllm-g` — #32558 (62 écarts non déclarés, ex. 3 perdu côté Rust) et #32571 (entrée `known_differences` manquante, phrase « cellule par cellule » fausse, P3 tolérance 0.0005 à justifier) ; « Après push, répondre sous chaque réserve Hermes ». **3 agents sonnet en arrière-plan** (clones `.tmp/harness/prfix_{32558,32571,32555}_c0357`) : corriger, pousser, commenter `[ACTION]` sous chaque réserve. Corps de **#32742** rectifié 07:09:08Z : `rust-conformance (9/9 cellules, organe de conformite differentielle) OK` ajouté à la ligne Gates.
- **Veille amont — exit 1, réveils qualifiés** :
  - `gguf-plugin-168` : inchangé depuis le cycle précédent (même commentaire 06:32:25Z, déjà relayé au user).
  - **`fork-open-prs` : vllm#880 a une nouvelle tête `9cc7912a2c`** (commentaire 7832748715 de `jsboige` 06:48:47Z) : elle répond à notre revue `6404721493` — coin de la remarque 3 clos par attribution jumelle (tâche, genre, tentative, ms UTC), `migrate_door` écrit 4 lignes d'historique, porte lit (8,4), porte 15 refuse, porte 20 part laisse 18, reprise idempotente ; remarque 2 corrigée ; remarque 5 retirée ; remarques 1 et 4 inchangées ; 71 tests ; « admission suspendue jusqu'à la relecture ». **Re-lecture déléguée à un agent sonnet** (clone `.tmp/harness/review880_c0358`, COMMENT seulement, jamais APPROVE) — ⚠ pas encore rendue à ce bloc.
  - Hub (`--qualify`, 07:10Z) : nouveaux ids qualifiés — 3 × 404 (`ppkk12/sub4`, `erallm-dev/…EraLLM-6.1bpw`, `HadrianLabs/…Aether`), `LeereNix/…Unbound-v1.4-W4A16` compressed-tensors (28,9 B, 45,4 GB, tag vllm=True), `ndgold/…Basalt-Official-NVFP4` 404, 2 × `sprisa/Swift-…-oQ3h(-ngram)-mtp` (3 bits, vllm=False) ; `markddrake/Qwen4-35B-A3B-NVFP4-W4A16-FP8` (déjà dans la ligne de base, qualifié ici à la main) : `quant_method = modelopt`, pas AWQ ; `hf-quants-base-awq` SAME. **Aucun AWQ W4A16 → pas de déclencheur de banc.** Ligne de base **non réécrite** (règle : seulement après action, sur branche + PR).
- **Registre ASK-USER** (`collect_open_user_questions.py`) : entrée vllm vivante (17/12 21:19:28Z), 6 questions ouvertes (Q104, Q102, Q101, Q100, Q99, Q94) ; 59 lanes / 123 questions au total flotte.
- **État au moment du commit de clôture** (heure lue par `notes_append.py` = 07:13Z) : tapis 2 en cours (#32795, #32800), 0 en attente ; 5 agents sonnet en vol (3 fixes Hermes, 1 fusion tolérances × Part 2, 1 re-lecture vllm#880) ; aucun rapport reçu encore.
## 18/12 07:41Z — cycle de surveillance : prod stable (GPU 0 redescendue à 23 739 MiB), entrée ASK-USER reposée (sortie par condensation), ligne de base de la veille amont réécrite après décisions (9 FROZEN / 5 artefacts)

- **Prod** (07:33:34Z, lecture seule) : health 200 en 8,7 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal, **0 OOM** ; 3 conteneurs Up (engine 23 h healthy, watchdog 26 h, télémétrie 22 h) ; `/dev/shm` 228M/63G (1 %) ; bannière `Watchdog v6.3`, 3 078 `OK` sur 3 084 lignes, derniers signaux toujours `WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z` (17/12), aucun wedge depuis 08:23Z (≈ 23 h 10 min), dernier `OK` 07:33:23Z ; nvidia-smi 07:33Z : GPU 0 **23 739** MiB (**en baisse** depuis 23 947 à 07:09Z → pas de tendance montante ; 361 MiB sous le seuil proposé 24 100), GPU 1 22 926 MiB, GPU 2 5 209 MiB (CoursIA). Métriques : préfixe canonique **88,8 %** (cached 661 201 920 / queries 744 876 243), préemptions **11** (plates), `kv_cache_usage_perc` **0,470**, 5 en cours / 0 en attente.
- **Hôte (07:34Z)** : commit **272,8/383,5 GB = 71,1 %** (marge 110,7 GB ; 75,3 % à 07:09Z — **en baisse**, sous 85 %) ; C: 346 GB libres = 9,3 % (sous la réserve de 12 % → cap `fstier-prune` 0, attendu) ; D: 116 GB libres = 12,4 % (88 % ; 121 GB à 07:09Z) ; G: 329 GB, sonde **OK** ; élagueur âge 5 min, tier 0,0 GB, cap 0,0 GB, `errors=0`, invité 90,6 GB libres ; **nbaudit** `ok:true` 07:14:53Z (0 échec, `fresh_ahead` 6, 5 séries) ; watchdog hôte `Watchdog-vLLM-API` : UP (`health=200/105ms` à 07:31:34Z), exit 0, `LastTaskResult=0`, aucun fichier non livré.
- **Condensation (07:34Z)** : vintage servi `089165bb…` ≠ main `323938f0…` (inchangé, territoire propriétaire) ; 223 process, 597 915 lignes ; gardien #4872 : déclencheurs **5**, tentatives **2**, échecs **0**, non-convergence **1** — cité avec le vintage, pas de sonnerie ; derniers WARN `NonNominativeBaselineService non disponible` (07:16-07:31Z, périmètre RSM), 0 ERROR.
- **Sécurité (§5)** : fenêtre 7 h → 3 IP, 396 requêtes ; `?` 385 / 200=385 ; `<ip 91a80dd23f14>` 2 × 200 = **web2** (carte connue) → **aucun delta externe**. Plus aucune requête du bloc `92.184.113.x` (Q99) dans la fenêtre.
- **Tapis (§2ter)** : `conveyor-20261203-reprise` ; feeder : `fed 32800` 07:06:23Z puis `drift-sweep 2 PRs, drifted=[]` 07:25:11Z ; état : **2 en cours, 0 en attente** — `#32795` (lancé 06:55:02Z, pid 85844) et `#32800` (lancé 07:07:12Z, pid 93708) — 65 échecs, 23 terminés, 2 retirés ; `state_age_min` 0 (vivant ; dernier tick `scheduler.jsonl` 07:07:12Z, 2 interpréteurs `nb_coder_scheduler.py`) ; `queue.jsonl` 90 lignes, `pending.jsonl` 0 ; gates : aucun `gate-unknown` nouveau, rien de `relache-probe-error`.
- **Harnais / PR en vol (lecture REST à 07:35Z)** : **ms#2250** ouverte (Part 2, tête `d296b780`, base `ai01-vllm/nbcoder-create-source-type-lock`, `mergeable=true`, 0 commentaire, 0 revue, 5 fichiers) ; **ms#2252** ouverte (tolérances × Part 2, tête `bf10daa4`, base `ai01-vllm/nbcoder-conformance-fulltext-banner`, `mergeable=true`, 0 commentaire, 2 fichiers) ; **CoursIA#32555** tête `38a74cca38` (5 commentaires), **#32558** `540b3bc5a1` (4), **#32571** `df64eaf6a6` (6) — `mergeable=null` (CI en cours), 0 commentaire inline, [ACTION] postés hier soir 07:22Z. DM coordinateur `msg-20261218T072422-6ye5nq` (re-lecture demandée) envoyé.
- **Registre ASK-USER — reposé** : le collecteur de 07:34Z lisait l'entrée du 17/12 21:19:28Z **« journal »** (sortie de la vue vive par la condensation du `global` de 21:20:06Z et suivantes) → **reposée à 07:38:59Z en un seul `append`** (6 questions, faits remis à jour : Q104 ≈ 23 h sans wedge, carte 0 à 23 739 MiB ; Q99/Q94 fenêtre 7 h lue à 07:33Z, aucune requête du bloc). `splitCount` 2 (recollement vérifié), `global` à 82,8 % après (avertissement 85 % #4527). Collecteur relancé : **`live`**, Q104 (0 j), Q102 (1 j), Q101 (2 j), Q100 (3 j), Q99 (3 j), Q94 (7 j) — lane hors des écarts. Inbox : 0 non lu (1 231 lus) ; workspace dashboard lu, aucune consigne nouvelle.
- **Veille amont — exit 1, ligne de base réécrite** : la passe de 07:39Z rend les mêmes réveils (déjà qualifiés au cycle 07:17Z) plus `fork-open-prs` `updated` 04:28:05Z → **07:15:20Z** = **notre propre revue 6406262136** sur vllm#880 (tête `9cc7912a2c`, COMMENTED, remarque 3 close par la mesure, 71 tests, admission suspendue). Décisions écrites → **`--write-baseline` sur la branche `ai01-vllm/cycle-20261218T0734Z`** : `FROZEN` **9 clés / 5 artefacts** — `gguf-plugin-168` (updated+comments, commentaire ishrith-gowda 06:32:25Z déjà relayé), `fork-open-prs` (updated = notre revue), `hf-quants-base` (ids+newest), `hf-finetunes-base` (ids+newest), `hf-quants-swift` (ids+newest). **Tout qualifié** : 3 × 404 (`ppkk12/sub4`, `erallm-dev/…EraLLM-6.1bpw`, `HadrianLabs/…Aether`), `LeereNix/…Unbound-v1.4-W4A16` compressed-tensors, **`Fooly-AI/Glass-Qwen4-35B-A3B-EXL3`** (nouvel id, tags `exllamav3`/`exl3`, 8,7 B, config.json illisible — pas AWQ), `markddrake/…NVFP4-W4A16-FP8` (`modelopt`, pas AWQ), 2 × `sprisa/Swift-…-oQ3h(-ngram)-mtp` (3 bits, vllm=False) → **aucun AWQ W4A16, pas de déclencheur de banc**. Passe de contrôle : **exit 0, 30 SAME**.
- **État au moment du commit de clôture** (heure lue par `notes_append.py` = 07:41Z) : tapis 2 en cours (#32795, #32800), 0 en attente ; 0 agent en vol ; ms#2250 et ms#2252 ouvertes, mergeable, sans commentaire ; PR CoursIA #32555/#32558/#32571 poussées, CI en cours.
## 18/12 10:56Z — cycle de surveillance : prod stable (≈ 25 h sans wedge), 2 PR du tapis livrées (#32810, #32815), tapis à l'arrêt faute d'offre — offre mesurée à sec, demande de lot au coordinateur

- **Prod** (09:34:10Z, lecture seule) : health 200 en 3,7 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal moteur, **0 OOM** ; GPU 0 **23 924 MiB** (remontée de 23 739 à 07:33Z — deux points ne font pas une pente ; **176 MiB sous** le seuil d'alerte proposé de 24 100 MiB), GPU 1 22 926 MiB, GPU 2 5 151 MiB (CoursIA) ; 3 conteneurs Up (télémétrie 24 h, watchdog 28 h, moteur 25 h) ; `/dev/shm` 228M/63G (1 %) ; bannière `Watchdog v6.3`, 3 323 lignes, **3 317 `OK health=200 decode=200`** ; derniers signaux de la famille wedge inchangés (`WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z` le 17/12), dernier `OK` 09:34:26Z → **≈ 25 h 11 min sans wedge** ; préfixe canonique 709 139 888 / 796 678 605 = **89,0 %** ; préemptions **11** (plat) ; KV 22,4 % ; 2 en cours / 0 en attente.
- **Hôte (09:34Z)** : commit **277,7/383,5 GB = 72,4 %** (marge 105,8 GB ; 71,1 % à 07:33Z — sous 85 %) ; C: 346 GB libres (91 % occupés), D: **123 GB libres (87 % occupés)**, G: 329 GB, sonde **OK** ; élagueur : âge 13 min, tier 0,0 GB, cap 0,0 GB (C: sous la réserve de 12 %, attendu), invité 93,3 GB, errors 0 ; nbaudit `ok:true` **09:18:50Z**, runner_rc 0, deliver_rc 0, 0 échec, 1 prévu / 1 publié, fresh_ahead 5, 5 séries ; watchdog hôte **UP, exit 0** (sonde 09:31:35Z, 81 ms), `LastTaskResult` 0, 0 fichier non livré ; keepalive `0x800710E0` = le scheduler tient l'instance (attendu).
- **Condensation (09:4xZ)** : vintage servi `089165bb…` ≠ main `323938f0…` (inchangé, territoire propriétaire) ; 449 process, 693 624 lignes ; gardien #4872 : 7 / 4 / 0 / 2 (déclencheurs / troncatures / échec de la tentative 1 / non-convergence) → cité avec son vintage, pas de sonnerie ; derniers WARN `[BaselineManager] NonNominativeBaselineService non disponible` 09:14-09:41Z (périmètre RSM) ; événements : condensations détachées 04:26Z, « stall clock armed » 05:10Z et 06:17Z.
- **Sécurité (§5)** : fenêtre 7 h → 3 IP, 1 069 requêtes ; `?` 1 038 / 200 = 1 038 ; `<ip 91a80dd23f14>` 2 × 200 = **web2** (carte connue) ; aucune requête de `92.184.113.x` → **aucun delta externe**.
- **Tapis (§2ter)** : **deux grains livrés ce matin** — `#32795` (Automata-01) 06:55:02Z → 07:53:44Z (3 521 s), verdict `pr-created`, 3 révisions `built-executed-ok` → **CoursIA#32810** (branche `nbcoder/auto-32795-automata-01-automatesfinis-rust-9d3fa3`) ; `#32800` (Automata-02) 07:07:12Z → 08:54:51Z (6 460 s), `pr-created`, 1 révision → **CoursIA#32815** (`nbcoder/auto-32800-…-96c453`). Puis **arrêt faute d'offre** : `PENDING-EMPTY` depuis 08:55Z ; état 10:34:41Z `failed 65 / done 25 / withdrawn 2`, **0 en cours, 0 en attente**, file 90 lignes toutes terminales, `pending.jsonl` 0 ; drift-sweep 09:33:57Z `drifted=[]` ; feeder et scheduler vivants.
- **Offre mesurée à sec** (cause dominante = aucune page libre, pas la capacité) : (i) lot #32227 « Rust std · Informatique » **5/5** livré (Automata-01/02/04, Complexity-06c, Compression-11), fermé aux pages neuves jusqu'à la station 7 (règle 6 du chemin Rust, Epic 7727130907 du 15/12) ; (ii) lot #32237 (ChoixSocial-12, GameTheory-13h) complet ; (iii) notre fournée station 3d complète ; (iv) **balayage REST des 33 issues de spec ouvertes (10:20Z, `cyc0934b/spec_sweep.py`)** : 22 en PR, 1 tenue (#32274), **4 libres et nôtres** (#32577, #32595, #32644, #32656 — Station 3 · 3b), 1 contestée (#29181) ; (v) jumeaux C# sans jumeau Rust sur `origin/main` `34cf874e2c0` : **station 3 = 59** (GameTheory racine 41, SocialChoice 7, Dynamics 4, Coalitions 3, 17-MultiAgent-RL 3, Metajeux 1 ; 67 au 15/12 → 8 livrés sur `main`), **station 4 = 77** (Tweety 18, SMT/Z3-API 16, ArgumentAnalysis 10, Planners 10, SymbolicLearning 10, SemanticWeb 9, SmartContracts 3, SymPy 1) ; stations 1 et 2 réclamées par po-2026:CoursIA-2 et po-2028:CoursIA (c0374, 08:53Z), station 3 tenue par po-2026:CoursIA (c0372).
- **Gestes du cycle** : DM coordinateur 09:39Z — fusion dans l'ordre de la chaîne harnais ms#2245 → ms#2250 → ms#2252 (sans réponse à 10:13Z) ; `[REPLY]` workspace sur la collision #29181 (aucun claim de notre côté ; une exécution 03:55:10Z → 04:36:53Z échouée à `rust-conformance`, cellules 41/47/60, 0 PR) ; DM 09:51Z — déconflit #29181 ; **demande de lot 10:36Z sur `global`** (`ai01-vllm-tapis-offre-epuisee-lot-20261218t1037z`, cross-post CoursIA OK, DM pointeur) en forme fermée : **(a)** ouvrir la station 4 pour le tapis, ne serait-ce qu'une première série (à acter : la règle 2 de l'Epic ouvre la station suivante à la moitié livrée) / **(b)** une sous-série libre de la station 3 / **(c)** autre ; sans réponse = 0 nouvelle PR du tapis après les ≈ 4 du stock opérateur. Convention `:dep` lue sur `main` pour l'option (a) : `:dep z3 = { version = "0.24.0", features = ["gh-release"] }`, `:dep oxigraph = { version = "0.5", default-features = false }` (+ `oxrdf` 0.3, `oxttl` 0.2) — exécution sous evcxr dans notre harnais **non mesurée avant ce cycle** : sonde déléguée.
- **PR en vol (REST 10:13Z)** : **#32394** (GameTheory-06l) **APPROVED** par myia-ai-01 à 06:35:20Z (95 succès, 5 neutres, 2 échecs non bloquants : « Miroir d'objets (hote) », « Naming canon advisory ») ; **#32555 / #32558 / #32571 APPROVED** 09:00-09:01Z ; leurs merges attendent le retour au vert de `main` (#32808 ; **correctif #32809 fusionné à 10:08:33Z**) ; #32780 : revue Hermes 09:27:33Z « PARTIELLE — COMMENT », 0 P1 / 0 P2 / 4 P3 (laissés en l'état) ; #32810 validation PASS 08:27:31Z (18 cellules de code) ; chaîne harnais ouverte, sans commentaire. **`gh api user` rendait `myia-ai-01`** (compte du coordinateur, partagé par la machine) : bascule `jsboige` + relecture avant toute écriture.
- **Registre ASK-USER** : collecteur de 09:4xZ → entrée du 18/12 07:38:59Z **`live`** (Q104 0 j, Q102 1 j, Q101 2 j, Q100 3 j, Q99 3 j, Q94 7 j) → pas de repost. Organe des escalades : run complet 103/103 tableaux, exit 2, 53 échues / 13 en attente / 1 200 réparées, lane hors des écarts ; `--ring` : « sonnerie ASK-USER postée sur le dashboard global (53 escalades) ». Inbox : 1 non lu (hermes-agent, FYI dossier Sudoku-04-SimulatedAnnealing-Rust, aucune action demandée) → marqué lu.
- **Veille amont — exit 1, ligne de base INCHANGÉE** : passes de 09:43Z et 10:52Z identiques, 26 SAME, 0 ERR. Réveils : `fork-open-prs` updated 07:15:20Z → **08:42:55Z** = commentaire 7835280189 de po-2026:Embeddings sur vllm#880, nouvelle tête `4fe5bccfa4` (relecture re-déléguée : une revue `COMMENT`, jamais APPROVE) ; `hf-quants-base` ids + newest 07:00:54Z → 07:13:07Z ; `hf-finetunes-base` ids + newest 04:49:37Z → 08:52:43Z ; `hf-quants-swift` ids + newest 04:53:55Z → 09:01:28Z. Qualification (`--qualify`, 09:45Z) : `vantbhp/QVan-35B` (arch `Qwen4MoeForConditionalGeneration`, quant `-/-/-/-`, 56,0 B, 115,4 GB, tag vllm False) ; 3 × config 404 (`lEGlGnoml/Qwen4-35B-A3B-NVFP4-Russian-Fix-Basalt`, `ubm/Swift-Qwen4-35B-A3B-IQ3_XXS-Basalt-Ampere`, `FahadAlAlawi/Swift-Qwen4-35B-A3B-Basalt-RTX40`) ; `hdbenni/Swift-…-Heretic-v2-EXL3-Mid3-3.05bpw` (exl3 3,05, 8,3 B, 24,6 GB, vllm False) et `…-EXL3-Super4-4.08bpw` (exl3 4,08, 10,4 B, 31,5 GB, vllm False) ; `hf-quants-base-awq` SAME → **aucun AWQ W4A16, pas de déclencheur de banc**. **Pas de `--write-baseline` ce cycle** (même règle qu'au cycle 07:13Z) : l'outil gèle toutes les clés changées d'un coup, et l'action sur `fork-open-prs` — la revue `COMMENT` de la nouvelle tête de vllm#880 — n'était pas encore postée à l'heure du commit ; les 7 clés restent donc en réveil et seront gelées au cycle qui voit la revue postée.
- **Agents en vol** (Sonnet, arrière-plan, aucun geste GitHub sans relecture de la lane) : lignes de tolérance #32595 ; charge opérateur #32644 ; diagnostic #29181 cellules 41/47/60 (transmission seulement, issue contestée) ; relecture vllm#880 tête `4fe5bccfa4` ; mesure des critères de clôture #27098 (Pli 3, tâche de lane issue de c0372) ; sonde `:dep z3` / `:dep oxigraph` sous evcxr. Leurs résultats sont consignés au cycle qui les reçoit.
- **État au moment du commit de clôture** (heure lue par `notes_append.py`) : tapis 0 en cours, 0 en attente ; 6 agents en vol ; ms#2245, ms#2250, ms#2252 ouvertes ; demande de lot sans réponse.

## 18/12 11:52Z — cycle de surveillance : prod stable (≈ 27 h sans wedge), #32595 relancé après la mort simultanée driver + scheduler (11:31:45Z), chaîne harnais + ms#2254/ms#2255, veille amont : ligne de base réécrite (7 clés / 4 artefacts)

- **Prod** (11:39:27Z, lecture seule) : health 200 en 15,6 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal moteur, **0 OOM** ; GPU 0 **23 883 MiB** (23 924 à 09:34Z, 23 739 à 07:33Z — deux points ne font pas une pente ; **217 MiB sous** le seuil proposé de 24 100 MiB), GPU 1 22 926 MiB, GPU 2 5 151 MiB (CoursIA) ; 3 conteneurs Up (télémétrie 26 h, watchdog 31 h, moteur 27 h) ; `/dev/shm` 228M/63G (1 %) ; bannière `Watchdog v6.3`, 4 000 lignes lues, **3 563 `OK health=200 decode=200`** ; derniers signaux de la famille wedge inchangés (`WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z` du 17/12) → **≈ 27 h sans wedge** ; préfixe canonique 781 242 896 / 873 375 376 = **89,4 %** ; préemptions **11** (plat) ; KV 60,9 % ; 6 en cours / 0 en attente.
- **Hôte (11:39Z)** : commit **276,4/383,5 GB = 72,1 %** (marge 107,1 GB — sous 85 %) ; C: 345 GB libres (91 % occupés), D: **117 GB libres (88 % occupés)**, G: 328 GB (92 %), sonde **OK** ; élagueur : âge 17 min, tier 0,0 GB, cap 0,0 GB (C: sous la réserve de 12 %, attendu), invité 91,4 GB, errors 0 ; nbaudit `ok:true` **11:14:06Z**, runner_rc 0, deliver_rc 0, 0 échec, planned 0 / published 0, fresh_ahead 6, 5 séries ; watchdog hôte **UP, exit 0** (sonde 11:36:36Z, 145 ms), `LastTaskResult` 0, 0 fichier non livré.
- **Condensation (11:50Z)** : vintage servi `323938f0…` ≠ main `5a9d6f52…` (territoire propriétaire ; main jsboige-mcp-servers a bougé) ; 787 fichiers de log du jour, 1 028 564 lignes ; gardien #4872 : 13 / 9 / 1 / 7 (déclencheurs / troncatures / échec tentative 1 / non-convergence) — cité avec son vintage, pas de sonnerie ; derniers WARN `[BaselineManager] NonNominativeBaselineService non disponible` 11:46-11:50Z (périmètre RSM).
- **Sécurité (§5)** : fenêtre 7 h → `?` 1 893 / 200 = 1 893 ; **`92.184.113.115` 3 × 200** (`OpenAI/JS 4.104.0`, `/v1/chat/completions`, 10:01Z, 10:02Z, 10:57Z — le bloc `92.184.113.x` de Q99 est **revenu**) ; `<ip 91a80dd23f14>` 2 × 200 = web2 (connu) ; aucune requête de `193.49.65.9` (Q94) dans la fenêtre → aucun delta externe inconnu.
- **Tapis (§2ter) — #32595, lignes de tolérance livrées puis mort simultanée driver + scheduler** : livraison 11:13-11:16Z (corps `CoursIA#32595` PATCHé 11:13:06Z, sha `3463d08d…`, 57 648 octets ; commentaire 7838750960 11:16:21Z ; charge opérateur markdown-only `operator_cells_tolrows.json` sha `f9e03a16…` ; ligne 83 réparée `retry: 2` + `revise_rounds: 0` + `operator_cells`, validée sur copie par `load_queue`, file `fb82f5728e8f`) → lancé 11:14:06Z pid 97080 → critic **approve** 11:19:35Z → commit **`30a9936c524`** 11:25:13Z (worktree `wt-32595-af31b765`, branche `nbcoder/auto-32595-gametheory-11f-jeux-globaux-selection-eq-af31b7`), pas poussé → **à 11:31:45Z le scheduler (vivant depuis 01:01:45Z) et le driver meurent ensemble** : `keepalive.log` « scheduler absent -> launching » 11:31:45Z (nouveau scheduler 11:31:53Z, pid 79096 plus tard), `adopted alive:false` → `failed` 11:31:53Z `{rc:-1, verdict:"", elapsed_s:1067.3, failure_class:"run"}` → `claim-released` 11:31:57Z → `worktree-kept` 11:32:08Z « HEAD is on no remote-tracking ref: an unpushed commit? » → `held gate-yellow`. **Cause non établie** : aucun événement Application/System, aucun crash dump depuis le 16/12, commit 71,7 %, tâche keepalive `ExecutionTimeLimit PT0S`, `LastTaskResult 267009` ; `driver.log` inchangé (238 308 o., sortie bufferisée perdue) ; le driver était dans `replay_guards` après le commit (le run avait écrit `facts-32595.json` 11:17:55Z, `prior-32595.json` 11:17:55Z, `verify-32595.json` 11:19:35Z). Trace `issue-32595.json` **non mise à jour** (reste l'ancienne, verdict `gates-failed:rust-conformance`), aucune PR. **Reprise 11:38Z** : branche renommée `…-af31b7-crashed-1131z` (commit `30a9936c524` préservé), worktree détaché sur `origin/main` (`c28f826f817`), ligne 83 `retry` 2 → 3 (validée sur copie par `load_queue` de l'arbre de prod, appliquée 11:38:34Z, file `a17383da304e`) → `requeued` 11:38:44Z, `launched` **11:39:16Z pid 79096** → `facts` 11:41:28Z → **critic approve, 0 constat, 11:43:06Z** → étape 5 en cours à l'heure du commit (intégration/nav ; résultat au rapport `[DONE]`).
- **Défauts harnais portés ce cycle** : **ms#2254** ouvert 11:19:36Z — un masque de tolérance « forme seulement » est **silencieusement ignoré** quand une ligne de sortie commence par un espace (`_segments` rend `text.strip()`, `_runs_pattern` ancré `^…$`, relecture `_masked_segment` sur la sortie brute → `_extract` None → la cellule retombe en strict ; même code en prod l.1627-1634 et branche l.3437) ; **ms#2255** ouvert ~11:26:05Z — `_reconcile_declared` laisse **3 écarts** : lignes vides comparées sans littéral possible, motif de séquence relu sur le texte brut (`\r`), borne `cap_py` 3→2 sans ligne commune non vide (cellule 43) ; copie patchée en scratch → 0 divergence, 5 masquées, 25 mesures.
- **#32644 (stock opérateur, NON mis en file)** : charge prouvée — 7 cellules sur 71 changées (0, 17, 32, 34, 43, 64, 65 : cellule 34 était un bouchon présenté comme mesure `Infosets: 39` / exploitability `0.0000` au lieu de 936 / 0.1178 / 0.0261 ; figures 17/32 jetées dans `{ };` ; ordre des tirages RNG 43 faux), notebook exécuté noyau Rust 53,2 s sans erreur, sha `190977e0…`, charge `cells.json` sha `00533cde…`. Lignes réécrites pour le vocabulaire de l'organe corrigé (`rows_fix/issue_body_new.md` sha `8f77d514…`, 64 901 car.) → organe corrigé (ms#2252) : 3 divergences [30, 34, 43], 2 masquées ; organe de prod : 5. **En attente** : chaîne ms#2245 → ms#2250 → ms#2252 déployée + ms#2255 corrigé + corps PATCHé avant toute mise en file (ligne 84, retry 3→4, charge à poser sous `D:/Production/nbcoder/operator_cells/20261218/issue-32644.json`).
- **#27098 (Pli 3 Origami, tâche de lane c0372) — critères mesurés, commentaire posté** : 5 organes tenus sur `origin/main` `34cf874e2c` (parité jumeaux 608 entrées dont 33 `rust:` ; registre de conformité 157 entrées, 157/157, rc 0, témoin négatif rc 1 ; crate `myia_nb` 0.1.0 MIT 12 tests, 4 carnets ; gabarit 309 lignes ; validateurs 157 carnets Rust rc 0, témoin négatif rc 1 ; 6 modules → 162 passés ; 11 PR fusionnées) ; **la clause « réduit la latence des `:dep` » est contredite par la spec (§ 3 bis l. 216)** ; reste #26510 l. 129-133 en `- [ ]` ; PR #32718 ouverte (po-2027) référence #27098 ; `myia-ai-01:vllm` n'est pas dans `QUALIFYING_LANES` → le verdict de clôture `[CLOSURE PREFLIGHT]` revient à une lane qualifiée après notre commentaire. Commentaire posté 11:22:50Z, id **7838897799** ; DM coordinateur 11:23Z (`ai01-vllm-point-coordinateur-20261218t1123z`).
- **Sonde `:dep` station 4** (rapport `cyc0934b/rustdeps_probe/report.md`) : **z3 KO** — `:dep z3 = { version = "0.24.0", features = ["gh-release"] }` compile puis échoue à l'édition de liens (`could not find native static library 'z3'`, 66,8 s) : z3-sys 0.14.2 `build.rs` télécharge Z3 5.4.1 et émet `static=z3` sur cible gnu, contournant `Z3_LIBRARY_PATH_OVERRIDE` ; la release Windows ne porte que `libz3.lib` MSVC (SUPPOSE) ; z3 0.24.0 = contexte thread-local. **oxigraph OK** — `oxigraph 0.5` (0.5.14) + `oxrdf 0.3.6` + `oxttl 0.2.6` : deps 39,9 s, run 13,5 s, 6 triplets lus, 6 stockés, 1 solution SPARQL, `OXIGRAPH_PROBE_OK` (API `Store::new()`, `SparqlEvaluator::new().parse_query().on_store(&store).execute()`). Conclusion : station 4 faisable hors z3 (SemanticWeb/oxigraph) ; les pages z3 (SMT/Z3-API, CSP-10, Coalitions-01) demandent un remède z3.
- **Veille amont — exit 1, ligne de base RÉÉCRITE (7 clés gelées / 4 artefacts), passe de contrôle exit 0 (30 SAME)** : `fork-open-prs` `updated` 07:15:20Z → **11:05:01Z** = notre propre revue **`COMMENT` 6409346483** sur vllm#880 (tête `4fe5bccfa4`, postée 11:05:01Z ; jamais APPROVE) ; `hf-quants-base` ids + newest 07:00:54Z → 07:13:07Z ; `hf-finetunes-base` ids + newest 04:49:37Z → 08:52:43Z ; `hf-quants-swift` ids + newest 04:53:55Z → 09:01:28Z. Qualification des nouveaux ids : `vantbhp/QVan-35B` (56,0 B, quant `-`, tag vllm False), `hdbenni/…EXL3-Mid3-3.05bpw` et `…Super4-4.08bpw` (exl3, vllm False), `Fooly-AI/Glass-…-EXL3` (exl3), `huggingfaceglass/…JA-proto` et `dak20pak/….OBLITERATED` (gguf), `ppkk12/sub4`, `Micrinf/…Trellis-1.9bit-Cuda`, `erallm-dev/…EraLLM-6.1bpw` (sans config de quant), `HadrianLabs/…Hadrian-Single-GPU-Aether` 404, `lEGlGnoml/…`, `ubm/…`, `FahadAlAlawi/…` 404 ; **aucun AWQ W4A16, pas de déclencheur de banc** → ligne de base gelée sur branche + PR de ce cycle ; décision écrite ici (règle du réveil vu deux cycles).
- **Registre ASK-USER — reposé** (condensé par le `global` de 10:02Z et 11:08Z) : entrée du 18/12 07:38:59Z lue **`journal`** par le collecteur de 11:45Z → **repostée live** avec faits à jour ; 6 ouvertes : Q104 (1 j) aucun wedge depuis 17/12 08:23Z, télémétrie en place, GPU 0 23 883 MiB ; Q102 (2 j) inchangée — **note : la ligne « Q102 close 18/12 par mesure : /model tapé en session CoursIA » de la condensation du 11:08Z vise le Q102 de `myia-ai-01:Maintenance`, pas celle-ci** ; Q101 (2 j), Q100 (3 j) inchangées ; Q99 (3 j) **fait nouveau : le bloc `92.184.113.x` est revenu — `.115` 3 × 200 les 18/12 10:01Z, 10:02Z, 10:57Z, compteur de retrait reparti → au plus tôt 25/12** ; Q94 (7 j) 0 requête dans la fenêtre de 7 h.
- **Organe des escalades** : passe complète de ~11:43Z (103/103 tableaux, 347 archives, 159 s) — **overdue 50 / waiting 10 / repaired 1207**, dont 9 lignes de défaut connu de l'hôte, `myia-ai-01|vllm` absent des écarts ; passe de 11:48Z : **exit 4** (verrou mono-observateur tenu par une autre passe pid 71472 depuis 11:48:21Z — rien mesuré par cette passe). Inbox : 1 non lu (rapport worker `claude-worker` adressé à la machine, picker 3 urnes #5124) → marqué lu.
- **PR en vol (inchangé au 11:39Z)** : #32394, #32555, #32558, #32571 **APPROVED** ; merges attendus (main vert depuis #32809 fusionnée 10:08:33Z) ; #32742, #32780, #32810, #32815 en attente du coordinateur ; chaîne harnais ms#2245 → ms#2250 → ms#2252 sans fusion à 11:52Z ; demande de lot 10:36Z (a/b/c) sans réponse.
- **État au moment du commit de clôture** : tapis 1 en cours (#32595, pid 79096, retry 3, étape 5) ; 0 en attente ; 0 agent en vol.

## 18/12 14:54Z — cycle de surveillance : prod stable (≈ 30 h 35 sans wedge), tapis à sec depuis 12:13Z — station 4 ouverte sur décision c0375 (CoursIA#32845, 4 producteurs en vol), chaîne harnais mesurée saine sur arbre complet, parc de runners CI saturé

- **Prod** (14:54:16Z, lecture seule) : health 200 en 43 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal moteur, **0 OOM** ; GPU 0 **23 868 MiB** (23 692 à 13:34Z, 23 883 à 11:39Z — deux points ne font pas une pente), GPU 1 22 926 MiB, GPU 2 5 161 MiB (CoursIA) ; 3 conteneurs `Up` ; `/dev/shm` 228M/63G ; bannière `Watchdog v6.3`, **3 948** lignes `OK health=200 decode=200` sur un segment de 3 954, derniers signaux de blocage toujours ceux du 17/12 (`WEDGE 08:16:54Z`, `RESTARTING 08:18:54Z`) → aucun wedge depuis 08:23Z ; préfixe canonique **851 844 880 / 947 886 144 = 89,87 %** (89,67 % à 13:34Z) ; 11 préemptions (plat) ; KV 63,8 % ; 5 en cours / 0 en attente.
- **Hôte (14:54Z)** : commit **272,5/383,5 GB = 71,1 %** (marge 111,0 GB — sous 85 %) ; C: 343 GB libres (9,2 %), D: 114 GB libres (87,8 % occupés), E: 72 GB, F: 359 GB (95,2 % occupés), G: 326 GB (sonde OK), L: 114 GB ; dernier boot 2026-12-14 02:15:08Z ; élagueur : âge 4 min, tier 0,0 GB, cap 0,0 GB (C: sous la réserve de 12 %, attendu), invité 91,3 GB, errors 0 ; nbaudit `ok:true` 14:17:43Z (runner_rc 0, deliver_rc 0, planned 1 / published 1, 0 échec, 5 séries, fresh_ahead 5) ; watchdog hôte `Watchdog-vLLM-API` : UP, sonde 14:51:35Z `health=200/94ms`, exit 0, `LastTaskResult` 0, aucun fichier non livré ; `vllm-nbcoder-keepalive` `LastTaskResult` 2147946720 (normal).
- **Condensation (13:34Z)** : vintage servi `323938f0…` (built 10:04:03Z) ≠ main `5a9d6f52…` (territoire propriétaire) ; 1 024 process RSM du jour, 1 197 522 lignes ; gardien #4872 : 20 / 14 / 3 / 12 (déclencheurs / troncatures / échec de la tentative 1 / non-convergence) — cité avec son vintage, pas de sonnerie ; WARN `[BaselineManager] NonNominativeBaselineService non disponible` toutes les 5 min (13:01-13:31Z), périmètre RSM.
- **Sécurité (§5)** : fenêtre 06:34Z → 13:34Z (2 504 lignes) : `?` 2 419 × 200 ; **`92.184.113.115` 3 × 200** (`OpenAI/JS 4.104.0`, 10:01Z, 10:02Z, 10:57Z — aucune depuis) ; `<ip 91a80dd23f14>` 2 × 200 = web2 ; `<ip 7018c3484a5d>` 1 × 200 = site ; `193.49.65.9` (Q94) 0. Re-mesure 14:59Z, fenêtre 07:59Z → 14:59Z (2 448 lignes) : `?` 2 371 × 200, `92.184.113.115` 3 × 200 (les trois mêmes), `<ip 7018c3484a5d>` 1 × 200 → **aucune IP inconnue nouvelle**.
- **Tapis (§2ter)** : **inactif depuis 12:13:24Z** (`worktree-released` du grain #32595 après `completed rc:-1 verdict pr-created elapsed_s 2011.0` → CoursIA#32833) ; file 90 lignes toutes terminales, `pending.jsonl` 0 ; feeder `PENDING-EMPTY all fed grains terminal`, `drift-sweep 5 PRs, drifted=[]` (14:54:01Z) ; `state.json` : failed 64 / done 26 / withdrawn 2 ; deux interpréteurs `nb_coder_scheduler.py` (pids 75244 et 98048, créés 12:31:53 locales) ; journal du gardien : `11:31:45Z KEEPER: scheduler absent -> launching`. Cause dominante = **aucune offre**, pas la capacité.
- **Chaîne harnais ms#2245 → ms#2250 → ms#2252 — mesurée, sans déploiement** (instrument : `git archive` du commit, suite `nb_coder` sous `D:/cycle-sc21/venv-py`, Python 3.14.3) : sous-arbre seul, tête `bf10daa499c6` → `3 failed, 2444 passed, 5 skipped, 3 errors` ; sous-arbre seul, production `cd7a9498` → `3 failed, 2381 passed, 5 skipped, 3 errors` ; **arbre complet**, `bf10daa499c6` → `2 failed, 2445 passed, 5 skipped, 3 errors`. Les six non-verts sont des **artefacts du poste**, chacun fermé par une mesure : (1) `test_nb_coder_claim.py::test_belt_against_the_real_guard_reader` lit par défaut `D:/dev/CoursIA`, checkout figé au 29/08 (`81684122`) → **1 passed** avec `NBCODER_TEST_COURSIA_REPO=D:/CoursIA` ; (2) `test_nb_coder_preflight.py::test_the_real_tree…` ne passe que sur l'arbre complet ; (3) `test_nb_coder_spec_draft.py::test_deep_entry_is_a_named_refusal` suppose `RecursionError` de `json.loads` à 5 000 niveaux — Python 3.14.3 parse sans erreur (mesuré), même échec sur la production ; (4-6) `test_nb_coder_window_replay.py` ×3 : `No module named 'openai'` dans `venv-py` — le lanceur de production exécute le code sk-agent sous `D:/roo-extensions/mcps/internal/servers/sk-agent/venv` (l. 163 du lanceur). Conclusion : **+64 tests verts, 0 échec neuf** ; la chaîne n'est pas déployée ce cycle — les grains à lignes de tolérance exigent aussi le correctif **ms#2255** (issue, 3 écarts de `_reconcile_declared`), en écriture depuis 14:19Z sur `ai01-vllm/nbcoder-reconcile-declared-gaps` (agent, départ `bf10daa499c6`) ; les specs à noyau exact tournent sur l'arbre actuel. **Correction de libellé** : ms#2254 et ms#2255 sont des **issues**, pas des PR.
- **Offre — décision c0375 (13:22:58Z, `myia-ai-01:CoursIA`)** : lot (a), station 4 SymbolicAI, par sous-série entière du plus simple au plus outillé, z3 en fin de file avec raison écrite, `[CLAIMED]` avec `paths:` avant d'éditer ; (b) et (c) non retenus ; CSP-03 #29181 intouchable. Gestes : **CoursIA#32845 créée 13:54:27Z** (inventaire mesuré sur `origin/main` `a96225f0f8ac` : 77 jumeaux C# sans Rust ; ordre 4a Argumentation 10 → 4b SemanticWeb 9 → 4c SymPy 1 → 4d-g Planners 10 → 4h-i SmartContracts 3 → 4j ApprentissageSymbolique 10 → 4k SMT/Z3 16, en fin de file → 4l Tweety 18) ; `[CLAIMED]` avec les 77 chemins **14:05:08Z** (commentaire 7842693732) ; `[ACK]` dans le fil 14:18Z (`ai01-vllm-ack-c0375-station4-20261218t1421z`).
- **Fait mesuré sur la sous-série 4a** : 7 des 8 pages à jumeau Python **importent des modules locaux de la série** — `argumentation_schemes.py` (15 093 o), `knowledge_base.py` (7 544 o), `communication_channels.py` (15 301 o), `orchestration_modes.py` (15 148 o) et le paquet vendorisé `argumentation_lib` (≈ 70 fichiers, pont JVM Tweety compris) ; ces pages ne sont pas « std seul » : le portage réécrit en std la seule surface utilisée, dans des cellules autonomes, et l'oracle embarque un remplacement en Python pur de cette surface. Outils : kit `D:/Production/nbcoder/rust_std_st4/`, consignes `D:/vllm/.tmp/rust_std_st4_ref/BRIEF_<clé>.md`, construits par `st4_prep.py` (source extraite octet pour octet, `git hash-object` = blob, 8/8 identiques). **4 producteurs en vol depuis 14:14Z** (Sonnet, un par page) : `Argumentation-01b-Schemes-Walton`, `04b-Knowledge-Base`, `07b-Communication-Channels`, `07c-Orchestration-Modes` (modules uniques) ; ensuite par poids d'outillage : `06-JTMS` et `06b-ATMS-Conflits` (`argumentation_lib`), `02b-Argumentum-Cards` (matplotlib), `04-Dialogues-Protocolises` (JVM), `00-Setup-Tweety` (jpype), `00b` (sans jumeau Python). Règle conservée : **2 specs ouvertes non livrées au plus**.
- **PR du tapis (REST 14:21Z), aucune fusionnée** : #32742 GameTheory-12 **APPROVED par `myia-ai-01` depuis 06:35:36Z**, fusionnable ; #32780 GameTheory-11 (95 succès / 5 neutres) ; #32833 GameTheory-11f (94 / 5 / 1) ; #32810 Automata-01 — **rejeu retombé en échec 14:05-14:16Z** sur le même organe côté dépôt (`angles morts connus : 291 ; NEUFS : 1 — scripts/tests/test_check_double_use_biochem.py -> docs/genai/securite-double-usage-inventaire.md` ; `14077 passed`), remède = fusionner `main` (rafraîchissement lancé 15:03Z) ; #32815 Automata-02 — **conflit de README levé** : `main` fusionné dans la branche, nouvelle tête `becd121ca058` poussée sans force 14:34Z, rangée 02 du jumeau Rust conservée dans la forme de `main`, gardes de dépôt vertes sur l'arbre commité (nav-chain, readme coverage, parité jumeaux ×2, conformité Rust, forme de série, collisions d'index, validation des carnets), `mergeable: true` relu 14:55Z.
- **Parc de runners CI de CoursIA saturé (15:00Z, REST)** : **74 exécutions en file, 34 en cours** ; 35 runners, 29 en ligne dont la plupart occupés, **6 hors ligne** (`myia-ai-01-wsl-6`, `myia-po-2024-linux-persist-1/2`, `myia-po-2025-linux-docker-1`, …) ; « PR gate » de #32815 annulée en `STARVED -- every pending constituent is queued with no runner (pool saturated)` (14:34:34Z → 14:37:55Z) ; les propres workflots « starvation advisory » du dépôt sont en file. Avec ≈ 100 contrôles par PR de grain, c'est un délai direct sur l'atterrissage — infrastructure côté dépôt, non modifiée par cette lane.
- **Coordinateur** : DM `ai01-vllm-livraison-5prs-merge-20261218t1422z` (14:25Z) — 3 PR prêtes à fusionner (#32742, #32780, #32833), 2 en rafraîchissement (#32810, #32815), effet de bord annoncé (les deux touchent le `README.md` de la série Automata).
- **Relances d'Hermes (12:29:47Z)** : **vllm#8** — ligne datée posée 14:39Z (commentaire 7843679610) : pause du 24/11 maintenue, deux faits nouveaux (image amont sans partie maison depuis le 13/12 ; préfixe servi 89,67 % > 85 %), réévaluation au 24/01/2027 maintenue, fermeture à cette date ; **vllm#681** — déjà répondue à 14:08Z par la lane po-2026 (340 requêtes, 0 mur), aucun doublon ; **vllm#655** — pause « session dédiée » du 10/12 signée `myia-po-2023:vllm`, non reprise ce cycle (codage des points 2 et 4 à planifier, déploiement sur le siège po-2023).
- **vllm#880 (pilote trio, correctifs de po-2026:Embeddings)** : réveil `fork-open-prs` 11:55:34Z = réponse 7839625502 à notre relecture de 11:05Z, nouvelle tête `0c1d1b61` (sur-compte d'un passage arrêté rejoué sous son nom d'origine). Relu : diff `4fe5bccfa4..0c1d1b619ba1` (4 fichiers, +76 −17) ; dans `migrate_door` une ligne portant un identifiant de lancement se décide désormais par son jumeau seul, avant le raccourci par le nom. Mesuré ici : tête `0c1d1b61` → `76 passed in 19.20s` ; code d'avant + les 2 tests nouveaux → `2 failed, 74 deselected`. Revue `COMMENT` 6412560368 posée 14:51Z, aucune remarque ouverte ; une approbation formelle est refusée en 422 (même compte que l'auteur de la PR).
- **Veille amont — exit 1 puis ligne de base RÉÉCRITE (7 clés gelées / 4 artefacts), passe de contrôle exit 0 (30 SAME, 0 WAKE, 0 ERR)** : `fork-open-prs` (cf. vllm#880) ; `hf-quants-base` — nouveaux `jc-914/Qwen4-35B-A3B-abliterated-W4A16-INT4` (compressed-tensors, 42,3 GB, marqué vllm), `guobin0539/Qwen4-35B-A3B-NVFP4` (modelopt, 46,9 GB), 3 configs en 404 ; `hf-quants-thinkingcap` — `litert-community/ThinkingCap-Qwen4-35B-A3B` (404, format LiteRT). **Aucun AWQ** (`hf-quants-base-awq` SAME), aucun déclencheur de banc.
- **Organe des escalades** (passe de ~14:29Z : 103/103 tableaux, 344 archives, 122 s, exit 2) — **overdue 53 / waiting 8 / repaired 1212**, dont 9 sur défaut connu de l'hôte ; les 12 escalades de `myia-ai-01|vllm` sont toutes `close` ; nombreuses lignes `WARN portee sans cible` (portées écrites avec des secondes ou en prose).
- **Agents en vol au moment du commit** (Sonnet, arrière-plan) : 4 producteurs de pages 4a ; correctif ms#2255 ; rafraîchissement de CoursIA#32810. Aucun geste GitHub de leur part : la lane vérifie et publie.
- **État au moment du commit de clôture** : tapis 0 en cours, 0 en attente ; ms#2245, ms#2250, ms#2252 ouvertes sans fusion ; 5 PR du tapis ouvertes sur CoursIA.

## 18/12 18:22Z — cycle de surveillance : prod stable (≈ 34 h sans wedge), #32862 livré (CoursIA#32875), #32861 échoue sur le reseal (cause trouvée, ms#2257), #32876 lancé, chaîne harnais P1 3.11 corrigée et propagée

- **Prod** (18:05Z, lecture seule) : health 200 en 4 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal moteur, **0 OOM** ; GPU 0 **23 808 MiB**, GPU 1 22 926 MiB, GPU 2 5 216 MiB (CoursIA) ; 3 conteneurs `Up` ; `/dev/shm` 228M/63G ; bannière `Watchdog v6.3`, **3 996** lignes `OK health=200 decode=200` sur un segment de 4 000, derniers signaux toujours `WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z` du 17/12 → aucun wedge depuis 08:23Z (≈ 34 h) ; préfixe canonique **998 188 480 / 1 100 833 971 = 90,68 %** ; 11 préemptions (plat) ; KV 34,3 % ; 2 en cours / 0 en attente.
- **Hôte (18:06Z)** : commit **271,8/383,5 GB = 70,9 %** (marge 111,7 GB) ; C: 374 GB libres (10,0 %, cap élagueur 0, attendu), D: 98 GB libres (89,5 % occupés), E: 72 GB, F: 684 GB libres (9,2 % — était 359 GB : cliché qdrant parti), G: 355 GB (sonde OK), L: 98 GB ; élagueur : âge 9 min, tier 0,0 GB, cap 0,0 GB, invité 90,0 GB, errors 0 ; nbaudit `ok:true` 17:21:18Z (runner_rc 0, deliver_rc 0, planned 1 / published 1, 0 échec, 5 séries, fresh_ahead 5, per_series 3, subpath `19451:Texte/`) ; watchdog hôte `Watchdog-vLLM-API` : UP, sonde 18:01Z `health=200/113ms`, exit 0, `LastTaskResult` 0, aucun fichier non livré.
- **Condensation (18:12Z)** : vintage servi `323938f0…` (built 10:04:03Z, 1.0.14) ≠ main `5a9d6f52…` (propriétaire) ; 1 511 fichiers de process RSM du jour, 1 676 881 lignes ; gardien #4872 : **27 / 20 / 3 / 16** (déclencheurs / tentatives / échec tentative 1 / non-convergence ; 20 / 14 / 3 / 12 à 13:34Z) — cité avec le vintage, pas de sonnerie ; WARN `[BaselineManager]` toutes les 5 min (17:45→18:11Z), périmètre RSM.
- **Sécurité (§5)** : fenêtre ≈ 7 h close à 18:06Z (2 766 lignes) : `?` 2 685 × 200 ; `<ip 7018c3484a5d>` 5 × 200 (site, hairpin) ; **aucune autre IP externe à 200** ; `92.184.113.115` hors fenêtre (dernier appel 10:57Z).
- **Tapis (§2ter)** : feeder `18:04:01Z drift-sweep 5 PRs, drifted=[]` puis `18:04:03Z fed 32876 (inflight was 0)` ; scheduler `18:04:29Z queued #32876`, `queue-reloaded digest b13dba88b09b grains 93`, **`18:05:00Z launched #32876 pid 44376 attempt 1 gate_mode block`** ; file 93 lignes, `pending.jsonl` 0 ; `state.json` : failed 65 / done 27 / withdrawn 2 / running 1, `state_age_min` 0 ; deux interpréteurs `nb_coder_scheduler.py` (pids 75244, 98048 — PowerShell `Win32_Process`) ; journal du gardien : `11:31:45Z KEEPER: scheduler absent -> launching` + `rust kernel ready in 6.3 s`. Grains de l'intervalle : **#32862** (`Argumentation-07b-Communication-Channels`) livré 17:35:21Z (`completed rc:-1 verdict pr-created elapsed_s 4501.2`, worktree relâché 17:35:40Z) → **CoursIA#32875** (`Add(notebooks,#32862): …`, tête `f5a549ac`) ; **#32861** (`01b-Schemes-Walton`) échoué 17:02:47Z à l'étape 5 après 2851,7 s sur `pr-integration-red:twin-parity-changed` ; **#32876** (`04b-Knowledge-Base`, spec publiée 18:00:43Z) lancé 18:05:00Z.
- **Reseal — cause trouvée et corrigée (ms#2257)** : l'attestation du couple 01b avait été scellée le 26/11 (`twin_pairs.d/argumentation-01b-schemes-walton-c/0003-2026-11-26-…yaml`, `python_sha = 6391a8ce81a5`, `content_python_sha = 1c2dfff3…`) ; **#31140** (08/12, « env conda dédié et kernelspec de la série ArgumentAnalysis ») n'a changé que les **métadonnées** du carnet : blob Python `5a1f137d913b…`, contenu identique. La porte du registre juge le **contenu** (`base=OK → head=DRIFT`) ; `nb_coder_integrate.nav_filter_assess` comparait le **blob git** attesté au blob du parent → « base périmée » → le filtre refusait → `twin-parity-changed` rouge. Correctif : l'attestation est à jour quand le jumeau du commit parent porte le **contenu** attesté ; on compare alors HEAD au jumeau du **parent** (qui porte les nouvelles métadonnées) et la raison nomme son blob (`build_reason(base_git_sha=…)`). Rejeu lecture seule sur le worktree réel de #32861 (`replay_reseal.py`) : `matched=true`, forme `extended-nav-bar`, cellule 0, base `5a1f137d913b`, contenu `1c2dfff33927`. Toute page d'une série qui a reçu un correctif métadonnées-seul après ses scellés rencontre le même mur : **mesure des couples Argumentation sur `origin/main` `bd7dbfef7`** : 14 couples, **9 SAME**, **5 BLOB-DIFFERS** nécessitant ms#2257 (01-Toulmin `2157df130eb4` vs `fc997c6915e3` ; 01b ; 03b `7c02df6f3aa1` vs `298805a23df6` ; 04-Dialogues `4574308e5d39` vs `49f4c1c8d253` ; 5c `b6b8cd986384` vs `03e76a365499`).
- **Chaîne harnais — P1 Python 3.11 corrigée et propagée, 2 PR neuves** : revues NanoClaw lues (`review_2250.md`, `review_2252.md`) : ms#2250 (6412482751) 1 P1 / 1 P2 / 2 P3 ; ms#2252 (6414081105) 0 P1 propre / 1 P2 / 4 P3 + P1 héritée. **P1** : backslash dans une expression f-string de `_ws_amount` (SyntaxError avant 3.12 ; Dockerfile l.8 et ci.yml l.210 épinglent 3.11) → corrigé à `675caf42` (`n_other = …` hors f-string), propagé par fusions vers ms#2252 `9fb310c2`, ms#2256 `a431d013`, reseal `676311fc` (aucun force-push) ; preuve `compileall servers/sk-agent` sous `python:3.11-slim` (3.11.18) : avant rc=1 SyntaxError l.1832, après rc=0 ; 375 tests sur les 4 fichiers liés ; **suite complète sur `676311fc`** : `2 failed, 2536 passed, 5 skipped, 3 errors, 4 subtests passed` (mêmes artefacts de siège que la base). **ms#2250 retargetée** 17:53:46Z sur `ai01-vllm/nbcoder-prod-20261217` (tête `675caf42`) ; **P2 de ms#2250** (pas de CI sur la pile : ci.yml ne déclenche que sur `main`) répondu en commentaire 7848916160 (17:56:57Z). **ms#2257** ouverte 17:50:33Z (id 5912181444, base `ai01-vllm/nbcoder-reconcile-declared-gaps`, tête `676311fc`). **ms#2259** ouverte ~18:13Z (id 5912532956, base = branche de ms#2257, tête `315811b5`, 2 commits `bf3cb1d9` + `315811b5`, fichier de test seul +103/−1) = contre-tests P2/P3 de la revue ms#2252 : 2 gardes fail-closed épinglées (`decl_broken`, littéral absent), motifs des 3 refus de préfixe, mutants A–G2 tués, `66 → 70 passed` ; commentaire ms#2252 7849478049 (20:20Z, backticks avalés par bash) **corrigé par PATCH** ~18:23Z. Réponse aux 4 points du coordinateur : messageId `ai01-vllm-chain-4points-20261218t1803z`. **ms#2245 fusionnée 17:10:36Z** (`9deba381`). Déploiement de la chaîne toujours différé jusqu'à la fusion ms#2250 → ms#2252 → ms#2256.
- **Station 4 (SymbolicAI)** : les 4 producteurs de 14:14Z ont livré (`final_Argumentation-*.md` : 01b, 04b, 07b, 07c) et **06-JTMS + 06b-ATMS-Conflits** sont finis — `st4_final.py verify` rc 0 : quatre graines (8,10) / (3,15) ; 10/10 et 15/15 cellules identiques GNU et siège ; `final` pas encore lancé. **Specs publiées : #32861 (01b, échouée → reprenable après ms#2257), #32862 (07b, livrée 17:35Z → CoursIA#32875), #32876 (04b, en cours depuis 18:05Z)** ; commentaire liste du lot 7846525631 PATCHé (3 specs, vérifié). 07c, 06, 06b attendent une place (≤ 2 non livrées). `pub/specs.txt` à jour.
- **PR du tapis CoursIA (REST 18:22Z)** : **#32742 (GameTheory-12) fusionnée 16:46:24Z** (1ʳᵉ de la pile) ; **#32875** ouverte (grain #32862) ; #32810 (Automata-01) rafraîchie tête `81f0856e` `mergeable: clean` ; #32815 (Automata-02) tête `becd121c` `clean` (formulations Hermes toujours dans le diff — message secrétaire 17:40Z) ; #32780 (GameTheory-11) **DIRTY** tête `d0179e2f` ; #32833 (GameTheory-11f) **DIRTY** tête `9e8af484`. Dispatch coordinateur c0376 (17:02Z) : #32742 option (a) — la lane porte le correctif source (carnet Python sur main + jumeau Rust dans une PR liée à #32871) ; #32780 et #32833 : fusionner `main`, lire les deux côtés, répondre par écrit aux 4 P3 Hermes de #32780 ; #32810 puis #32815 ; #32815 bloquée B.0 (formulation oracle Hermes) — corriger ou répondre par phrase, puis rafraîchir après la fusion de #32810.
- **Inbox** : 5 non lus à 18:19Z — `[MENTION]` po-2024 Argumentum (`msg-20261218T180649-jnnnjr`, simple notification, marquée lue) ; `c0376-vllm-nbcoder-p1-311` (coordinateur, 4 points traités → marquée lue) ; `msg-20261218T170245-408cp2` (dispatch c0376, items 1-3 en cours → gardée non lue) ; `msg-20261218T164002-mo3yin` (secrétaire CoursIA-3, #32815 → gardée) ; `hermes-c5-20261218T1625Z-vllm-235efb91df1d` (pré-audit 00-Setup-Tweety-CSharp, verdict RAS → gardée).
- **Veille amont — exit 1, ligne de base RÉÉCRITE (4 clés gelées / 2 artefacts : `hf-quants-base`, `hf-finetunes-base`), passe de contrôle exit 0 (30 SAME, 0 WAKE, 0 ERR)** : `--qualify` : `blade-sh/Qwen4-35B-A3B-W4-W8-A16-FP8NG` (quant_method humming, 42,7 GB, 26,8 B params, tag vllm), `WarCollarIndustries/Qwen4-35B-A3B-Chiseled` (56,8 B, 168,1 GB, tag vllm, `quantization_config` null), `thundron` ×3 MLX (29–32 GB, non vLLM), `SharkQuant/Mako-Pro-Qwen4-35B-A3B-BF16` (56,8 B, 113,7 GB), `PALLER-NOVUS/Qwen4-35B-A3B-Abliterated-AllLayers` (75,3 GB), 6 configs en 404 — **aucun AWQ**, pas de déclencheur de banc.
- **Organe des escalades** : exit 2 — 103/103 tableaux, 347 archives, 174 s ; **overdue 55 / waiting 7 / repaired 1213** (53/8/1212 à 14:29Z), dont 9 sur défaut connu de l'hôte ; 3 `WARN portee sans cible` chez des voisins.
- **MCP `jupyter-papermill` désactivé dans la session** (appel direct : « MCP server "jupyter-papermill" is disabled — re-enable it via /mcp ») → **`[DEGRADED]` posté sur workspace-vllm 18:18Z** (capacité : édition de carnet par la lane ; sonde `check-deny-fallback.py --workspace d:/vllm` exit 0, handshake OK, 27 outils) ; **registre ASK-USER reposé en un append** (magasin 18:18:27Z, split 3 parties ; en-tête libellé 18:26Z — écart d'horloge de rédaction, sans effet sur le contenu) : **7 questions** — **Q105 nouvelle** (0 j, MCP à réactiver via /mcp), Q104 (1 j), Q102 (2 j), Q101 (2 j), Q100 (3 j), Q99 (3 j), Q94 (7 j) ; collecteur 18:2xZ : `live`, les 7 lues.
- **Agents en vol au moment du commit** : aucun (contre-tests ms#2259 livrés). **État au moment du commit de clôture** : tapis 1 en cours (#32876), 0 en attente ; CoursIA : #32742 fusionnée, #32875 nouvelle, #32810/#32815/#32780/#32833 ouvertes ; chaîne harnais : ms#2250, #2252, #2256, #2257, #2259 ouvertes sans fusion.

## 18/12 18:30Z → 18:5xZ — hors cycle (après la clôture 17:34Z) : dispatch c0376 — #32780 rafraîchie et poussée, 4 P3 Hermes répondus ; deux rouges de `main` mesurés (jumeaux Rust orphelins, Scripts Tests) ; édition de carnets fermée pour la lane

- **PR vllm#894 fusionnée** (`bd969a91`, 18:29:51Z), main = origin, organe de sortie exit 0 (18:30:16Z), `[DONE]` posté sur workspace-vllm (`ai01-vllm-done-cycle-20261218t1734z`, splitté en 2).
- **Lecture des PR avant geste** (REST 18:32Z, corps + commentaires + revues) : #32780 (tête `d0179e2f`, 2 commits, 5 fichiers, revue Hermes 6407930822 du 09:27Z : COMMENT, 0 P1 / 0 P2 / 4 P3) ; #32833 (tête `9e8af484`, 0 revue, label `large-pr-no-review`) ; #32815 (tête `becd121c`, revue Hermes 6411630793 du 13:51Z sur l'ancienne tête `1d4967de` : CONCERNS, 0 P1 / 2 P2 / 4 P3) ; #32810 (propre, `clean`).
- **Procédure de rafraîchissement** (clone de travail de la lane `.tmp/harness/c0357/cyc1334b/pr32815`, jamais `D:/CoursIA`) : `git fetch` de la branche + `main` → `merge-tree --write-tree` (essai à blanc) → `checkout --detach origin/<branche>` → `merge --no-commit --no-ff origin/main` → **résolution déterministe par script** (`resolve_readme.py` : résultat = README de `main` + l'unique hunk de la PR ; refuse si plus d'un hunk, si une ligne de base manque ou apparaît deux fois, si un marqueur reste) → contrôle de l'arbre indexé (`diff --cached origin/main` = les 5 fichiers de la PR ; carnets/yaml/attestation identiques à la tête de PR) → commit local → gardes rejouées → `push` sans force. Scripts : `cyc1340/coursia_refresh/{refresh_dry,conflict_sides,overlap,do_merge1,do_merge2,commit_local2}.sh`, `resolve_readme.py`, `run_in_cwd.py`.
- **Leçon d'instrument** : les organes de `scripts/notebook_tools` (parité, conformité, collisions) résolvent le registre **relativement au répertoire courant** ; lancés depuis `d:\vllm`, `check_twin_parity.py --verify-recorded-sha` rend un faux `MISMATCH` (« indisponible : absent de git ») et `--per-pair --base` rend « Impossible de lire le registre au base-ref ». Lancés avec le clone comme répertoire de travail (`run_in_cwd.py`, sans `cd` composé) : `OK=1 MISMATCH=0`. **Un rouge d'organe se lit avec son répertoire de travail.**
- **#32780 (GameTheory-11-BayesianGames-Rust)** : `main` avait 123 commits d'avance ; un seul conflit, de voisinage, dans `MyIA.AI.Notebooks/GameTheory/README.md` (la PR ajoute le lien « Rust » de la rangée 11 ; `main` avait modifié les rangées 02, 06, 10, 12, 02e, 13h). Résolu = `main` + hunk de la PR (820 lignes). Chevauchement PR × main : le seul README (les carnets Python/C#, l'entrée de conformité et l'attestation 0036 n'ont pas bougé sur `main`). Gardes rejouées sur l'arbre fusionné, périmètre de la CI : rust-conformance 18/18 (1 conforme / 0 divergence), twin-index-collisions (porte verte), nav-coverage (`--diff-base`) et attestation (`--verify-recorded-sha` : OK=1) verts ; **`check-nav-chain` rouge** (voir ci-dessous). **Poussée 18:47:21Z, tête `3eb7193c`** (commit de fusion, 2 parents, trailers Lane). Réponse écrite aux 4 P3 (commentaire 7850130486, 18:47:46Z) : P3-1 (lien C#→Rust) et P3-3 (barre du Rust omet `11c`) assumés — grain livré, la voie opérateur refuse un grain approuvé ; P3-2 (déclaration structurelle de l'absence du C#) renvoyé au harnais ; P3-4 (index CSV, nommage) assumé, dette de série. **Mesure pour P3-3** (`navbar_census.py`, liens de la cellule 0 comparés par URL, `origin/main` = `bd7dbfef73b`, racine GameTheory) : 23 paires Python + Rust ; dans **7** la barre du Rust omet au moins un lien de carnet présent dans la barre du Python (02-NormalForm, 03b, 03c, 03e, 15d, 16h, 16l), dans 16 les barres portent les mêmes liens.
- **FAIT — `check-nav-chain` rouge par la faute de `main`** : rejoué sur l'arbre fusionné (`--check --diff-files <5 fichiers de la PR>`, commande de `notebook-nav-chain-guard.yml` l.63) : `FAIL: 2 NEW finding(s) vs baseline (imputables au diff)` — `orphan_entry` sur `GameTheory-02e-IESDS-Rationalisation-Rust.ipynb` et `GameTheory-13h-Ataraxos-DynamicDamping-Rust.ipynb`. Tous deux sont sur `main` hors du diff : apportés par **#32480** (fusion 08:10:59Z, epic #32246) et **#32280** (fusion 13:59:25Z, po-2023, epic #32258) ; lu dans les blobs de `main`, la cellule 0 de leur jumeau Python lie le C# mais **aucun lien vers le jumeau Rust**. Même garde en échec au head de **#32840** et **#32869** (census REST 18:43Z, `guard_census.py` ; cause non lue dans leurs journaux). Remède sur `main` : arête nav dans la cellule 0 des deux jumeaux Python + rescellement des deux attestations (ou baseline du garde).
- **FAIT — `Scripts Tests (CPU)` rouge sur le `main` courant** (journaux des jobs 155327774184 / 155327774362 de **#32875**, base `bd7dbfef`, 17:55Z) : (a) 1 × `scripts/notebook_tools/tests/test_twin_registry_integrity.py::test_audit_shas_exist_in_file_history` — « sha(s) du dernier audit jamais apparu(s) comme blob » pour la paire « Dynamics-07-Equilibres-par-Simulation C# » (aucun fichier de cette paire dans le diff de #32875) ; (b) 3 × `scripts/tests/test_naming_canon_workflow_base_anchor_e2e.py::test_bout_en_bout_le_cliquet_jauge_la_pr_contre_sa_base_de_fusion` — « BORNE DE TEST DÉPASSÉE (#32709) » (`git cat-file --batch-all-objects` > 60 s ; 72-80 s pour 90 s de budget), sous charge des runners. Bilan des jobes : `3 failed, 11314 passed` et `1 failed, 12306 passed`. #32875 : `mergeable_state: blocked`, `PR gate` en échec. Sur #32840 (base `a96225f0`, antérieure à `bd7dbfef`) ces jobes ne sont pas en échec : le défaut (a) est entré sur `main` entre les deux.
- **Census des gardes (REST 18:43Z, 13 PR)** : `check-nav-chain` success sur toutes les têtes fondées sur un `main` antérieur à 13:59Z (#32780 ancienne tête, #32833, #32810, #32815, #32875, #32818, #32823, #32826, #32828, #32829, #32835) ; `Naming canon advisory` en échec (non bloquant) sur #32780, #32818, #32840, #32869.
- **#32833 (GameTheory-11f)** : même procédure — `main` 94 commits d'avance, même conflit de voisinage (la PR ajoute « 11f Rust » en fin de rangée 11), résolu = `main` + hunk (820 lignes), arbre indexé vérifié (434 fichiers de `main` + les 5 de la PR ; carnets, entrée et attestation 0007 identiques à la tête).
- **#32815 (Automata-02)** : la levée des P2-1, P2-2 et P3-1 d'Hermes demande de réécrire des cellules du carnet Rust (markdown 0 et 3 : « oracle externe » / « implémentation séparée » ; code 7, 10, 22 : libellés `re.fullmatch`, `re.error`, `# votre expression`) et 5 mesures du registre (`c22_text`, `c10_parité…`, `c10_contient_01`, `c7_text`). **Deux voies fermées** : (i) édition directe — MCP `jupyter-papermill` désactivé en session (re-sondé 18:41Z, même erreur ; Q105 au registre) ; (ii) voie opérateur du harnais — `--revise-from` refuse un grain livré (`refused-revise-not-rejected:verify-approved`, `nb_coder_driver.py` l.11157-11201 de `cd7a9498`). Message du secrétariat (po-2028:CoursIA-3, 17:40Z) : les formulations sont toujours dans le diff à `becd121c`.
- **#32871 (correctif source GameTheory-12)** : le driver connaît le **mode correction** (sans `--source-nb` ni `--from-spec` : « a correction keeps the existing notebook's metadata », l.12648-12651) mais un grain ne porte qu'un carnet ; une source corrigée sans son jumeau ferait rougir `rust-conformance` — d'où la demande du coordinateur « source ET jumeau dans une PR ».

## 18/12 18:50Z → 19:15Z — hors cycle : le tapis s'est vidé par manque d'alimentation (22 min 45 s), 07c publié et lancé ; deux pages publiées par erreur au-delà de la limite de 2 (outil rendu à défaut fermé) ; réponse point par point sur #32815

- **#32876 livré** : `completed rc:-1 verdict pr-created elapsed_s 2219.5` à 18:41:59Z, worktree relâché 18:42:15Z → **CoursIA#32881** (Argumentation-04b-Knowledge-Base-Rust, tête `437be04f`, REST 18:57:45Z).
- **Tapis vide mesuré** (`cyc1340/conv_state.py`, 18:55:25Z) : 0 grain en cours, 0 en attente depuis 18:42:15Z ; les 93 lignes de la file sont toutes à l'état terminal (`state.json` : `failed 65 / done 28 / withdrawn 2`) ; feeder `PENDING-EMPTY all fed grains terminal`. **Cause : l'alimentation**, non le moteur ni le harnais. Reprise à **19:05:00Z** (argumentation-07c, pid 100312), soit 22 min 45 s sans grain pour 3 sièges.
- **07c publié et nourri** : `publish.py Argumentation --only Argumentation-07c-Orchestration-Modes --no-list` → **CoursIA#32883** (18:58:50Z, attache 7850392020) ; ligne du feeder validée par le `load_queue` de production sur une copie (`queue_add.py` à blanc : `copy validated: 1 items (live 0 + 1)`), puis `APPLIED` à 18:59:03Z ; feeder `fed 32883 (inflight was 0)` 19:04:02Z ; scheduler `queued` 19:04:29Z (file 94 lignes), `launched` 19:05:00Z.
- **06 et 06b finalisés** (`st4_final.py final`, 18:59Z) : 06-JTMS 55 715 caractères (10 cellules de code), 06b-ATMS-Conflits 59 658 (15 cellules). Mesures de rejeu : 06 = 24/24 contrôles × 4 graines, 06b = 48/48 × 4 graines.
- **Le garde `check-nav-chain`, lu dans son code** (`check_notebook_nav_chain.py` l.710-740) : un constat NOUVEAU ne bloque que si son carnet est dans le diff **ou si le README de sa série y est** ; sinon avertissement. Les deux orphelins de `main` (02e, 13h) ne bloquent donc que les PR GameTheory (#32780, #32833), pas #32875 ni #32881.
- **Les rouges de `main` sont pris en charge par la flotte** (REST 18:57:45Z, PR ouvertes) : #32855 « arêtes entrantes de navigation vers les jumeaux Rust orphelins 02e et 13h » ; #32877, #32878, #32880 (réattestation Dynamics-07 après le squash de #32711) ; #32846, #32879, #32853 (coût de la CI, #22938). Chaîne du harnais inchangée : ms#2250 → ms#2259 ouvertes, `clean`, non fusionnées ; `ms main` = `5a9d6f52e7`.
- **Constructeur de pages : 06b refusé à juste titre** (19:02:16Z, aucune écriture) : `local_reason` affirme que la cellule d'import figure parmi les cellules non reproduites ; pour 06b, `imp = [2]`, `dep = [4, 7, 10, 12, 15, 18, 22, 25, 30, 35, 38, 41]`. **Mesuré** (`cyc1340/probe_cell.py`) : la cellule 2 lève `ModuleNotFoundError: No module named 'argumentation_lib'` et n'a **aucune sortie committée** — le rejeu la compte donc identique ; les 12 cellules dépendantes échouent en `NameError` (`ATMS` ×8, `ConflictResolver` ×1, `resolveur` ×3), 3/15 identiques sous les quatre graines. Remède : raison écrite à la main dans `pub/reason.json` (donnée), lue par `build.py` (`REASON = json.load(…) si le fichier existe, sinon {}`), générée par `cyc1334b/st4_pub.py`.
- **ERREUR DE LA LANE (19:04:31Z)** : en relançant `publish.py` **sans `--only`** pour poster la liste du lot, l'outil a publié aussi **#32884** (06-JTMS, attache 7850527954) et **#32885** (06b, attache 7850529301), plus la liste sur #32845 (7850529993) : cinq écritures REST en une seconde, et **4 feuilles ouvertes non livrées** (#32861, #32883, #32884, #32885) pour la limite de 2 (c0021, c0375). Les deux pages ne sont pas nourries. Coordinateur prévenu à 19:05:31Z (`ai01-vllm-st4-correction-20261218t1905z`, choix a/b/c). **Leçon** : un outil de publication dont dépend un plafond se lance avec son drapeau restrictif, et se rend à défaut fermé.
- **Outil rendu à défaut fermé** (même heure) : `publish.py` ne déplie une page **qu'avec `--only KEY`** ; une exécution simple reconstruit les charges utiles et poste la seule liste. Générateur `cyc1334b/st4_pub.py` modifié (deux `once`), test hors ligne `cyc1340/test_publish.py` (bouchon `gh`, copie de scratch) : 3 cas sur 3.
- **Message au coordinateur** (19:00:52Z, `ai01-vllm-c0376-supply-20261218t1903z`, même fil que c0376) : livraison de 04b, 07c publié, 06/06b en stock, tapis vide, demande de porter la limite à 3 feuilles le temps que #32861 reprenne.
- **#32815** : réponse point par point posée à 19:07:55Z (commentaire 7850612938) — P2-1, P3-1, P2-2, P3-2 acceptés et **à faire** (cellules du carnet, aucune correction faite), P3-3 (phrase du README) faisable par la lane après la fusion de #32810, P3-4 rien. Réponse au secrétariat (po-2028:CoursIA-3) 19:08:13Z ; les deux messages marqués lus. **#32875** (`blocked`, labels `variation-adjacency-deep-med`, `twin-alignment-divergence-non-declaree`, 0 revue) et **#32881** (0 revue) : rien à répondre tant qu'Hermes n'a pas écrit.
- **Observateur borné terminé** (19:00:13Z, 40 sondes) : #32810 ouverte, non fusionnée (tête `81f0856e`) ; #32815 `clean` (tête `becd121c`). Non ré-armé.
- **En cours (non livré)** : deux producteurs de pages lancés (02b-Argumentum-Cards, 04-Dialogues-Protocolises ; consignes `rust_std_st4_ref/BRIEF_*.md`) ; **révision après livraison** du harnais confiée à un sous-agent sur un worktree dédié `.tmp/harness/ms_postdeliv_wt` (branche `ai01-vllm/nbcoder-post-delivery-revision`, base `315811b5568f` = tête de ms#2259) — aucune livraison à cette heure.
- **Leçons d'horloge** : trois identifiants de message portent une heure estimée au lieu de l'heure du magasin (18:53Z → 18:51:23Z ; 19:03Z → 19:00:52Z ; 19:09Z → 19:08:13Z). Mesurer avant de nommer une heure. Un `503` de GitHub sur une lecture (19:05:11Z) : transitoire, une seulelecture.

## 18/12 19:34Z — cycle de surveillance : prod stable (≈ 35 h sans wedge), #32883 livré (CoursIA#32888), tapis nourri à 19:45Z après un deuxième creux d'alimentation (14 min 7 s), mandat disque de Maintenance répondu (0 retiré, 5 candidats sous accord CoursIA), registre ASK-USER reposé, ligne de base amont réécrite

- **Prod** (19:35Z, lecture seule) : health 200 en 4,8 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal moteur, **0 OOM** ; GPU 0 **23 813 MiB**, GPU 1 22 926 MiB, GPU 2 5 216 MiB (CoursIA) ; 3 conteneurs `running` ; `/dev/shm` 228M/63G ; watchdog in-stack : segment de 4 000 lignes **tout à `OK health=200 decode=200`** (4 000/4 000), aucun `WEDGE`/`RESTARTING` dans le segment ; **la bannière a tourné hors du segment** (première ligne : 17/12 09:37:09Z) → version lue dans la commande du conteneur (`docker inspect … {{.Config.Cmd}}` : commentaire « v6.3 » et bannière `Watchdog v6.3`, conteneur créé 17/12 05:08:49Z) → aucun wedge depuis 08:23Z (≈ 35 h) ; préfixe canonique **1 027 039 600 / 1 131 954 304 = 90,73 %** (device seul : les autres sources à 0) ; 11 préemptions (plat) ; KV 42,9 % ; 3 en cours / 0 en attente (19:46Z).
- **Hôte (19:36Z)** : commit **267,7/383,5 GB = 69,8 %** (marge 115,8 GB) ; C: 372,8 Gio libres (10,0 %, cap élagueur 0, attendu), D: 105,2 Gio (88,7 % occupés ; en octets : 113 010 892 800 à 19:40:52Z, 110 736 351 232 à 19:53Z = 11,07 % — la baisse = deux worktrees du tapis), E: 71,8 Gio, F: 684,3 Gio, G: 354,2 Gio (sonde OK en 0,0 s), L: 105,2 Gio ; élagueur : âge 13 min, tier 0,0 GB, cap 0,0 GB, invité 96,6 GB, errors 0 ; nbaudit `ok:true` **19:12:33Z** (`runner_rc` 0, `deliver_rc` 0, planned 0 / published 0, `consecutive_failures` 0, 5 séries, `fresh_ahead` 6) ; watchdog hôte : UP, sonde 19:31:34Z `health=200/76ms`, exit 0, `LastTaskResult` 0, aucun fichier non livré ; tâche `vllm-nbcoder-keepalive` `Running`, `LastTaskResult` 2147946720 (`0x800710E0` : le scheduler tient l'instance) ; deux interpréteurs `nb_coder_scheduler.py` (pids 75244, 98048).
- **Condensation (19:44Z)** : vintage servi `323938f0…` (built 10:04:03Z) ≠ main distant `5a9d6f52…` (propriétaire) ; 1 710 fichiers de process RSM du jour, 1 717 861 lignes ; gardien #4872 : **34 / 22 / 3 / 17** (27 / 20 / 3 / 16 à 18:12Z) — cité avec le vintage, pas de sonnerie ; WARN `[BaselineManager] NonNominativeBaselineService non disponible` toutes les 5 min (périmètre RSM). **Leçon d'instrument** : la ligne `python -c` de la spec pour le vintage lève `SyntaxError: unmatched ')'` sous bash (guillemets imbriqués dans `$( )`) → un faux « servi = vide » ; lire le vintage par un script (`cyc1341/rsm_vintage.py`). Même leçon pour `/metrics` : lu sans clé par `urllib`, il rend un corps où rien ne matched → des zéros qui ne mesuraient rien ; la lecture `curl` de la spec donne les compteurs.
- **Sécurité (§5, fenêtre 7 h close à 19:46Z)** : `?` 2 615 × 200 (appels sans `x_forwarded_for`) ; `<ip 7018c3484a5d>` 4 × 200 (site, hairpin) ; `<ip da2e3256f884>` 4 × 200 (web1, connue) ; **aucune autre IP externe à 200** ; Q99 `92.184.113.x` : rien. Refus 401 seuls : `108.165.33.236` 70 (clé connue refusée `fp=1f7f6080cb65`) et 5 adresses vues une ou deux fois. **Census 12 h** : 4 505 lignes, 07:46:36Z → 19:46:16Z, ≈ 6,3 req/min ; UA `Bun/1.4.5` 3,9/min, `curl/8.23.0` 2,0/min ; clés : `fp=be312daf7c1c` 4 377 × 200 = **`VLLM_API_KEY_MEDIUM`** (empreinte recalculée du `.env`, `cyc1341/envfp.py`), `fp=1f7f6080cb65` 120, `fp=fefb5a032192` 2 (absente du `.env`, tout en 401 : clé refusée, la porte tient) ; corps : 2 839 de 100K-1M, 0 > 1M ; 0 débordement de fenêtre (400).
- **Tapis (§2ter)** : **#32883** (`Argumentation-07c-Orchestration-Modes`) livré 19:30:41Z (`completed rc:-1 verdict pr-created elapsed_s 1541.1`, worktree relâché 19:30:56Z) → **CoursIA#32888** (tête `c88b1706`). **Deuxième creux d'alimentation mesuré : 0 grain de 19:30:56Z à 19:45:03Z (14 min 7 s)**, feeder `PENDING-EMPTY all fed grains terminal`. **Nourri à 19:42:56Z** : deux lignes (#32884 06-JTMS, #32885 06b-ATMS-Conflits — pages déjà publiées, aucune feuille nouvelle), validées par le `load_queue` de production sur une copie (`copy validated: 2 items (live 0 + 2)`, digest `ab65b6e1…`) ; feeder `19:44:18Z fed 32884` + `19:44:25Z fed 32885` ; scheduler `queued` 19:44:33Z, `queue-reloaded digest c2d6ebf54414 grains 96`, **`19:45:03Z launched #32884 pid 83856`**, **`19:50:06Z launched #32885 pid 69004`** (écart de lancement 300 s) ; file 96 lignes, `pending.jsonl` 0 ; `state.json` failed 65 / done 29 / withdrawn 2 / running 2 ; porte `yellow` à 19:52Z. Décision de la lane sans réponse du coordinateur sur le choix a/b/c de 19:05:31Z : nourrir deux pages **déjà ouvertes** ne crée pas de feuille et ramène la lane sous la limite de 2 à la livraison (3 ouvertes non livrées : #32861, #32884, #32885) ; coordinateur prévenu à 19:43Z (`ai01-vllm-st4-feed-20261218t1943z`, fil c0376).
- **Mandat disque — relance de Maintenance (18:56Z, `ai01-maint-dm-vllm-20261218T1855Z`, URGENT)** : inventaire mesuré (`cyc1341/wt_inventory.py`, `disk_proof.py`, 19:40-19:53Z, lecture seule) des **10 worktrees** de `conveyor-20261203-reprise/worktrees/` = **18 642 787 839 octets**, chacun propre (`git status` vide), **0 point d'analyse** ; **aucun MERGED** (aucune tête n'est ancêtre d'`origin/main`). Cinq entièrement préservés sur `origin` (0 commit local absent de la branche distante) : `wt-32373` et `wt-32560` (tête égale), `wt-32539`, `wt-32540`, `wt-32559` (tête locale **ancêtre** de la distante, qui a 1-2 commits de plus) = **9 375 839 463 octets (8,73 GiB)** → **accord écrit demandé au coordinateur CoursIA à 19:51Z** (`ai01-vllm-disk-ask-20261218t1955z` ; oui/non, plus une option « pousser puis retirer » pour les quatre autres). Cinq à commit jamais poussé (branche distante absente) : `wt-31071`, `wt-31075`, `wt-31076`, `wt-32611`, `wt-32861` (reprise de #32861). Hors tapis : `D:/vllm/.tmp/nbcoder/fix-31430` = clone de #31070 sur `nbcoder/auto-31070-…-b57b1d`, **3 changements non commités**, mtime 11/12 07:20Z → conservé. Le stash unique de `D:/CoursIA` est celui d'une autre lane (c0325/c0336) et vit hors worktree. **Réponse postée sur workspace-vllm 19:52Z** (`ai01-vllm-disk-reply-20261218t1952z`) : retirés 0 ; `FreeSpace` D: avant 113 010 892 800 / après 110 736 351 232 octets ; refus conservés ; motif de renouvellement des baux de 31071/31075/31076 ; point (b) — le tapis crée un worktree par grain (≈ 1,75 GiB, relâché à l'état terminal ; racine = argument `--worktree-root "$S/worktrees"` du lanceur, l.177 ; sched l.2749/l.2808), l'arrêter = arrêter les livraisons. DM répondu (`ai01-vllm-disk-dm-reply-20261218t1953z`), message marqué lu.
- **Station 4** : le producteur **02b-Argumentum-Cards** a terminé (squelette `skel_Argumentation-02b-Argumentum-Cards.md`, 26 368 caractères ; noyau compilé GNU et siège, 0 avertissement ; oracle `RESULT: OK — 9/9 cellules identiques octet pour octet, 27 contrôles/graine, 4/4 graines`, depuis quatre dossiers vides sous `python -s -P`). Fait rapporté par le producteur, à mesurer par la lane avant `build.py` : la page n'importe **aucun module local** (`csv`, `pathlib.Path`, `collections.Counter`, `matplotlib.pyplot`) ; la cellule 5 n'a qu'une sortie `display_data` (figure + PNG) ; ni `LOCAL_MOD` ni `REASON` pour cette clé → raison à écrire après un rejeu générique mesuré. `final` non construit ; 04-Dialogues-Protocolises encore en production.
- **Registre ASK-USER** : le collecteur (19:49Z) lisait l'entrée de 18:18:27Z « **journal** » (évincée par une condensation du `global`) → **reposée en un seul append** (magasin 19:53:51Z, `ai01-vllm-askuser-20261218t1953z`, split 3 parties, champs du mandat complets) ; collecteur de contrôle : `live`, les 7 questions. **Correction de fait dans Q102** : l'entrée de 18:18Z écrivait « ms#2245 fusionnée le 18/12 00:01Z » ; c'est ms#2244 qui l'est à 00:01:24Z, ms#2245 à 17:10:36Z (REST).
- **Veille amont — exit 1, ligne de base RÉÉCRITE (6 clés gelées / 4 artefacts), passe de contrôle exit 0 (30 SAME, 0 WAKE, 0 ERR)** : `--qualify` + delta exact contre la ligne de base (`cyc1341/hub_delta.py`). `hf-finetunes-base` : 3 ids nouveaux — `OhRats/Qwen4-35B-A3B-Water` (« Water Quants » STCQuant, format maison, 51 fichiers de poids, `config.json` 404 ; la carte annonce des écarts KL mesurés par son auteur), `Moro30i/Huihui-Qwen4-35B-A3B-ZhStyle-MLFix-Merged` (56,8 B, 113,7 GB, sans `quantization_config`), `damfle/Tabby-12B-A3B` (404). `hf-quants-thinkingcap` : 1 id neuf — `Felladrin/Millie-ThinkingCap-Qwen4-35B-A3B` (GGUF, 404). `hf-quants-swift` : **0 id neuf** (`mph/Swift-…-MXFP8` sorti de la fenêtre des 30) ; `FahadAlAlawi/Swift-Qwen4-35B-A3B-Basalt-RTX4090` répond **401** à l'API modèle (gated ou supprimé). `hf-quants-base` : décalage de fenêtre seulement. Lu à la source : `davetha/Swift-Qwen4-35B-A3B-W4A16-FP8PLE-B70` = `quant_method: gptq` (`packing_format: auto_round:auto_gptq`, 43,8 Go, experts int4 d'`intel-ai/Qwen4-35B-A3B-W4A16-BF16PLE-AutoRound`, déjà connu), empacté pour le moteur GRIMOIRE sur Intel Arc Pro B70 — pas un candidat vLLM ici. **`hf-quants-base-awq` SAME : aucun AWQ, aucun déclencheur de banc.**
- **Organe des escalades** : exit 2 — 103/103 tableaux, 338 archives, 107 s ; **overdue 56 / waiting 8 / repaired 1216** (55/7/1213 à 18:2xZ), dont 9 sur défaut connu de l'hôte ; 8 `WARN portee sans cible` chez des voisins ; les lignes de la lane sont toutes `close`.
- **Leçons du cycle** : (1) un identifiant de message a porté une heure estimée (`…t1955z`, magasin 19:51Z) — mesurer `date -u` juste avant l'appel, pas « quelques minutes plus tôt » ; (2) une commande composée a utilisé `cd … && python` pour les lignes de feeder (le garde ne l'a pas refusée ; la règle l'interdit) — lancer les outils par leur chemin ; (3) le compteur `metrics` lu sans clé rend des zéros vides.
- **Agents au moment du commit** : producteur 04-Dialogues-Protocolises encore en vol ; inventaire `du` du scratch de la lane (arrière-plan, non terminé) ; **l'implémentation « révision après livraison » du harnais a rendu son rapport à ≈ 20:07Z** (worktree `.tmp/harness/ms_postdeliv_wt` : 3 fichiers suivis modifiés, +236/−13, plus `test_nb_coder_post_delivery.py` non suivi ; **aucun commit, aucun push, aucune écriture GitHub**) — rapporté par l'implémenteur, à relire par la lane : 28 tests neufs verts (2,50 s) ; groupe driver/opérateur/révision 456 passed (58,63 s) ; suite complète (worktree comme dossier courant, `NBCODER_TEST_COURSIA_REPO=D:/CoursIA`) avant `1 failed / 2459 passed / 5 skipped / 3 errors` → après `1 failed / 2487 passed / 5 skipped / 3 errors`, non-verts identiques (`test_deep_entry_is_a_named_refusal` + 3 `test_nb_coder_window_replay.py` sans `openai`) ; **trou signalé, hors de son périmètre** : le scheduler classe `done` par suffixe (`nb_coder_scheduler.py` l.417-423 et 1913-1917) et, rejoué avec un processus simulé (code de sortie 1), classe **`refused-revise-not-rejected:verify-approved` en `done`** → un refus de révision sans charge opérateur serait compté livré ; à corriger avant toute livraison de la chaîne ; `compileall` sous Python 3.11 réel non exécuté (grammaire 3.11 vérifiée sur 110 fichiers seulement) ; limites restantes rapportées : idempotence de l'attestation avec l'outil réel à mesurer, push puis PATCH non atomiques. **État au moment du commit** : tapis 2 en cours (#32884, #32885), 0 en attente ; CoursIA : #32810, #32815, #32875, #32881, #32888, #32780, #32833 ouvertes, #32742 fusionnée ; chaîne harnais : ms#2250, #2252, #2256, #2257, #2259 ouvertes sans fusion.

## 18/12 21:34Z — cycle de surveillance : prod stable (≈ 37 h sans wedge), #32884/#32885/#32894 livrés (CoursIA#32892/#32893/#32903), page 04 publiée (#32904) et lancée après un 4ᵉ creux (13 min 11 s), 9 worktrees retirés sur accord CoursIA (+16,9 GB sur D:), harnais ms#2263 ouvert, ligne de base amont réécrite

- **Prod** (21:36-21:37Z, lecture seule) : health 200 en 4,6 ms ; `RC=0 status=running health=healthy StartedAt=2026-12-17T08:20:32.905418697Z` (inchangé) ; 5 000 lignes de journal moteur, **0 OOM** ; GPU 0 **23 812 MiB**, GPU 1 22 926 MiB, GPU 2 5 216 MiB (CoursIA) ; 3 conteneurs `running` ; `/dev/shm` 228M/63G ; watchdog in-stack : segment de 4 000 lignes **tout à `OK health=200 decode=200`** (4 000/4 000), aucun `WEDGE`/`RESTARTING` ; **la bannière a tourné hors du segment** (première ligne 17/12 11:41:13Z) → version lue dans le `Config.Cmd` du **sidecar** `myia_vllm-watchdog-qwen4-35b-a3b` (`v6.2 v6.3`) — la lecture sur la commande du moteur (ligne 14 de `cyc1341/cyc_check.sh`) ne porte aucune version = lecture vide, script à corriger ; aucun wedge depuis 08:23Z (≈ 37 h) ; préfixe canonique **1 056 926 576 / 1 165 327 019 = 90,70 %** ; 11 préemptions (plat) ; KV 34,8 % ; 3 en cours / 0 en attente ; `request_success` 14 351 / 133 / 0 / 0 ; 29 749 540 jetons générés.
- **Hôte (21:37Z)** : commit **269,8/383,5 GB = 70,4 %** (marge 113,7 GB) ; C: 372,2 GB libres (10,0 %, cap élagueur 0, attendu) ; D: 105,7 GB (11,4 %) à 21:37Z puis **128 500 342 784 octets (12,85 %) à 21:58:30Z après les retraits** ; E: 71,8 ; F: 684,3 GB (9,2 %) ; G: 353,6 GB (9,5 %), sonde OK ; L: 105,7 GB ; élagueur : âge 11 min, tier 0,0 GB, cap 0,0 GB, invité 94,1 GB, errors 0 ; nbaudit `ok:true` **21:12:58Z** (`runner_rc` 0, `deliver_rc` 0, planned 0 / published 0, `consecutive_failures` 0, 5 séries, `fresh_ahead` 6) ; watchdog hôte : UP, sonde 21:36:35Z `health=200/73ms`, exit 0, `LastTaskResult` 0, aucun fichier non livré ; tâche `vllm-nbcoder-keepalive` `LastTaskResult` 2147946720 (`0x800710E0` : le scheduler tient l'instance).
- **Condensation (21:37Z)** : vintage servi `323938f0da8f…` (`build-30fe82b61070df80`, built 2026-12-18T10:04:03Z, v1.0.14) ≠ main distant `6b60245522e1…` (propriétaire) ; 1 920 fichiers de process RSM du jour ; gardien #4872 : **39 / 24 / 3 / 19** (34 / 22 / 3 / 17 à 19:44Z) — cité avec le vintage, pas de sonnerie ; WARN `[BaselineManager] NonNominativeBaselineService non disponible` toutes les 5 min (périmètre RSM).
- **Sécurité (§5, fenêtre 7 h close à 21:36Z)** : `?` 2 500 × 200 (sans `x_forwarded_for`) ; `<ip da2e3256f884>` 6 × 200 (web1, connue) ; `<ip 7018c3484a5d>` 4 × 200 (site, hairpin) ; **aucune autre IP externe à 200** ; Q99 `92.184.113.x` : rien. **Census 12 h** (22:02Z) : 4 214 lignes, 10:02:52Z → 22:02:46Z, ≈ 5,9 req/min ; UA `Bun/1.4.5` 3,5/min, `curl/8.23.0` 2,0/min, `Go-http-client/1.1` 121 ; clés : `fp=be312daf7c1c` 4 084 × 200 = **`VLLM_API_KEY_MEDIUM`** (empreinte recalculée du `.env`), `fp=1f7f6080cb65` 122 (clé refusée connue, 401), `fp=fefb5a032192` 2 (absente du `.env`, 401 seulement : clé refusée, la porte tient), `NONE` 6 ; corps : 2 562 de 100K-1M, 1 565 <1K, 0 > 1M ; statuts : 200 × 4 084, 401 × 130.
- **Tapis (§2ter)** : **#32884** (`06-JTMS`) livré 20:21:20Z (completed `pr-created`, 2 177,2 s, worktree relâché 20:21:37Z) → **CoursIA#32892** (tête `7ecdf559`) ; **#32885** (`06b-ATMS-Conflits`) livré 20:33:13Z (2 587,2 s, relâché 20:33:29Z) → **CoursIA#32893** (tête `0d623153`) ; **#32894** (`02b-Argumentum-Cards`) livré 21:31:34Z (1 577,0 s, relâché 21:32:08Z) → **CoursIA#32903** (tête `a0b9ab92`, branche `nbcoder/auto-32894-…-359b4f`, vérificateur `glm-5.3-critic` approve, 15 portes ok / 0 ko, 5 gardes rc 0). **Troisième creux d'alimentation : 20:33:29Z → 21:05:18Z = 31 min 49 s** (ligne 02b appliquée 20:54:47Z, validée sur copie, feeder `21:04:20Z fed 32894`, scheduler `21:04:47Z queued`, `queue-reloaded digest 0e5c32f80be1 grains 97`, `21:05:18Z launched pid 82544`) ; **quatrième creux : 21:32:08Z → 21:45:19Z = 13 min 11 s** (spec 04 → **CoursIA#32904** ouvert 21:40:07Z, 2 commentaires d'attache 7854101092 + 7854101826, liste de lot 7854102500 ; ligne validée sur copie `copy validated: 1 items (live 0 + 1)` digest `5c3fa397…`, appliquée 21:40:43Z, feeder `21:44:37Z fed 32904 (inflight was 0)`, scheduler `21:44:49Z queued`, `digest 54960256bb58 grains 98`, **`21:45:19Z launched #32904 pid 96816`** attempt 1). État 22:09Z : failed 65 / done 32 / withdrawn 2 / running 1 ; file 98, pending 0 ; dernier tick 21:58:30Z `held gate-yellow` (porte yellow). **04 est une paire BLOB-DIFFERS** (01-Toulmin, 01b, 03b, 04-Dialogues, 5c sur origin/main `bd7dbfef7`) → l'étape 5 la refusera `twin-parity-changed` tant que ms#2257 n'est pas déployée : build approuvé conservé, reprise `verify_from` étape 5 seule après le déploiement. **Plafond atteint : 2 feuilles ouvertes non livrées (#32861 + #32904)** — question fermée au coordinateur (22:00Z, fil c0376) : une feuille approuvée non livrée qui attend le harnais cesse-t-elle de compter dans les 2 ? — oui / non ; défaut : non.
- **Mandat disque — accord CoursIA (`c0377-reply-vllm-disk`, 20:48Z : « oui aux deux ») exécuté 21:54:58Z → 21:57:55Z** : **9 worktrees retirés** par `git worktree remove` sans `--force`, rc=0 ×9. **D: `FreeSpace` 111 596 470 272 octets (21:54:28Z) → 128 500 342 784 octets (21:58:30Z)** = +16 903 872 512 (≈ 15,7 GiB) ; part libre 11,16 % → 12,85 % (taille 1 000 202 039 296). Avant : les 9 propres (`sales=0`), ignorés = `__pycache__` seul, **0 point d'analyse, 0 processus** ; `du -sb` total 16 759 160 329 octets. Groupe 1 (préservés sur origin) : `wt-32373` (locale = distante `c9b09122…`, PR #32394 fusionnée), `wt-32560` (= `90b07a29…`, PR #32572 fusionnée), `wt-32539` (`a352958b…` ⊂ `540b3bc5…`, ahead 1 behind 0, PR #32558 ouverte), `wt-32540` (`4081df50…` ⊂ `38a74cca…`, ahead 2, PR #32555 ouverte), `wt-32559` (`5c8f6229…` ⊂ `df64eaf6…`, ahead 2, PR #32571 ouverte). Groupe 2 poussé 21:51:02Z (push simple, 4/4 distante = locale vérifié) : `nbcoder/auto-31071-…-e55071` → `8315e215…`, `…31075-…-aae64e` → `a65e6a3c…`, `…31076-…-5fbae6` → `2103d121…`, `…32611-…-2c645c` → `b6a68e1a…`. Après : dossier worktrees = `wt-32861-59e6bd92` + `wt-32904-b4fc23ed` ; 9 branches locales et 9 distantes conservées ; `D:/CoursIA` main `d6c57695ccd` intact. Preuve : `cyc1342/wt_removal_proof.md` (12 empreintes vérifiées contre le fichier de mesure). Rapporté sur **workspace-Maintenance** (`ai01-vllm-disk-done-20261218t2158z`, tags DONE/DISK, mention de `ai01-maint-ask-disk-20261218T1855Z`, utilisation 52,4 % après).
- **Harnais** : revues NanoClaw lues (REST, `cyc1342/reviews.txt` : ms#2256, #2257, #2259). **Réponse du coordinateur `c0377-reply-vllm-chain` (21:02Z, fil c0376)** : ms#2250 OK ; ms#2252 OK si ms#2259 fusionne dans la même passe ; **ms#2256 : le P2 de la revue 6416455583 n'a pas de réponse — seul point qui tient la chaîne** (la capture prend son rang côté Rust, lignes vides incluses, `nb_coder_integrate.py:2975-2984` ; correctif attendu : première ligne non vide conservée de CHAQUE côté + contre-test sur la ligne 2 du tableau ; 4 P3 restants) ; ms#2257 : 3 P3 (cohérence de l'attestation non exercée sur la branche dérive ; raison qui affirme un fait non mesuré `:1353-1370` / `nb_coder_nav_reseal_filter.py:366-372` ; 3 mutants survivants M05/M07/M08 ; chiffres du corps non reproduits sous Python 3.11.2) ; ms#2259 : 2 P3 (garde préfixe `:3444` non épinglée ; refus « without literal » épinglé seulement sur `absent_rust`) + nit ; puis fusion des cinq en une passe (bottom-up, `--merge`). **ms#2263 ouvert 21:45:04Z** (branche `ai01-vllm/nbcoder-post-delivery-revision`, tête `6e1fb581`, base `ai01-vllm/nbcoder-declared-guards-tests`) : `fix(nb_coder): a refused revision is never a delivery; revise a delivered PR with operator cells` ; **suite arbre complet sur `6e1fb581`** (455 s, rc 1) : 1 failed / 2 507 passed / 5 skipped / 3 errors / 4 subtests — les non-verts sont les 4 artefacts de siège connus (`test_deep_entry_is_a_named_refusal`, 3 × `test_nb_coder_window_replay.py` sans `openai`). **Agent sonnet en vol** (`ab92e4c3…`) : correctif P2 + contre-tests dans `ms_p311_wt`, fusion dans ms#2257 (+ raison corrigée, M05/M07/M08 si simple), fusion dans ms#2259 (+ 2 contre-tests + nit), aucun push, aucun écrit GitHub — il rapporte. **ACK coordinateur 22:00:27Z** (`ai01-vllm-chain-ack-p2-20261218t2200z`).
- **Station 4** : page **04-Dialogues-Protocolises** finalisée et publiée (spec #32904). **Producteur 00-Setup-Tweety** (rapport ≈21:40Z) : noyau `kernel_Argumentation-00-Setup-Tweety.rs` (rustc 1.100.0), 5/5 cellules identiques GNU et siège, 0 avertissement ; oracle `check_Argumentation-00-Setup-Tweety.py` : `RESULT: OK — 5/5 cellules identiques octet pour octet, 29 contrôles/graine, 4/4 graines` ; squelette `skel_Argumentation-00-Setup-Tweety.md` (25 859 caractères, 108 lignes, 8 placeholders) ; modus ponens calculé en std par table de vérité (croisé avec une référence indépendante sur 63 800 verdicts) ; jumeau C# lu comme modèle ; rejeu générique 1/5 identique (cellule 3 : `Python : 3.14.3` puis `JPype ABSENT` ; cellule 5 : `ModuleNotFoundError` sur `argumentation_lib` ; cellules 7 et 9 : `ModuleNotFoundError` sur `jpype`) → raison écrite à la main ; cinq énoncés markdown devenus faux en Rust (à réécrire) ; les 42 noms de JAR sont une supposition de `download_tweety_tools.py` (seul le compte 42 est mesuré ; `verify_all_tweety.py` en attend 35 — non expliqué). **Producteur relancé 22:00Z** pour trois finitions (réécrire les 5 énoncés sur le modèle de `skel_…-07b-…md`, clé écrite à la main dans `pub/reason.json`, clé ajoutée à `LOCAL_MOD` de `pub/build.py` en vérifiant que les 7 autres `attach_Argumentation-*.md` restent identiques) — décisions de la lane : tout comme proposé. **Gisement** : ArgumentAnalysis 61 carnets / 40 bases / 35 sans Rust ; avec jumeau C# et sans Rust : 10 pages dont 8 produites ; 25 pages Python seules (hors lettre du lot #32845 → à demander) ; 4b SemanticWeb 46 / 24 / 9 C#-sans-Rust → `SW-16-ProofCarryingOntologies` (aucun import externe) d'abord, puis `SW-02-RDFBasics`.
- **Registre ASK-USER** : entrée live en 3 parties (reposée 19:53:51Z) vérifiée par le lecteur haiku à ≈21:45Z ; **collecteur à 22:06Z : exit 2 « instrument défaillant — aucun verdict de fond n'est rendu »** → aucun verdict ; pas de nouveau post (règle : sur changement seulement ; `global` à 87,7 %, seuil 47 104 octets). Questions ouvertes : Q105 (0 j), Q104 (1 j), Q102 (2 j), Q101 (2 j), Q100 (3 j), Q99 (3 j), Q94 (7 j).
- **Veille amont — exit 1, 3 WAKE** (`hf-quants-base`, `hf-finetunes-base`, `hf-quants-swift`), 30 SAME ; `--qualify` : 4 ids neufs — `IWantAImodelsnow/Qwen4-35B` (arch Qwen4MoeForConditionalGeneration, sans quant, 56,0 B, 208,3 GB, vllm=False), `harkokdv/Qwen4-35B-A3B-Basalt` (config 404), `OSMIA/OSM-IA-Qwen4-35B-A3B-Heavy-Deckard-UNCENSORED-Turbo-Brilliance-2.0-200x` (sans quant, 56,8 B, 113,7 GB BF16, vllm=False), `JoemamaAI/Qwen4-35B-A3B-Uncensored-Genesis-BF16-Safetensors` (BF16, 113,7 GB) ; `hf-quants-swift` : décalage de fenêtre seulement (`FahadAlAlawi/Swift-Qwen4-35B-A3B-Basalt-RTX40` de retour dans la liste). **`hf-quants-base-awq` SAME → aucun AWQ, aucun déclencheur de banc.** Ligne de base réécrite sur la branche du cycle, passe de contrôle exit 0 (30 SAME).
- **Organe des escalades** : exit 2 — 103/103 tableaux, 355 archives, 196 s ; **overdue 52 / waiting 10 / repaired 1221** (56/8/1216 à 19:4xZ) ; des `WARN portee sans cible` chez des voisins et un de la lane (REPAIRED du 24/11) ; les lignes de la lane sont toutes `close` (dernier REPAIRED myia-ai-01|vllm le 12/12 22:51Z).
- **Leçons du cycle** : (1) **jamais de sha recopié à la main** — un head mal tapé a rendu 404 sur `compare` puis une ligne de la table de preuve (attrapée par le contrôle d'empreintes, corrigée depuis le fichier de mesure avant le geste) ; lire les heads par script ; (2) la version du watchdog se lit dans le `Config.Cmd` du **sidecar**, pas du moteur (script `cyc_check.sh` l.14 à corriger) ; (3) un `pulls/32904` en 404 ne dit pas « absent » : #32904 est une **issue** (spec) — lire par `issues/` ; (4) un organe ne se pipe pas dans `tail` — écrire dans un fichier puis lire le code de sortie.
- **Agents au moment du commit** : agent sonnet harnais (P2 + contre-tests) en vol ; producteur 00-Setup-Tweety en vol (finitions) ; `du` du scratch de la lane en arrière-plan ; tapis : 1 en cours (#32904 pid 96816), 0 en attente.

## 18/12 22:20Z → 23:00Z — hors cycle (après la clôture 21:34Z) : chaîne harnais — P2 ms#2256 corrigé et 3 branches poussées, réponses aux 3 revues NanoClaw, issue fille #2265 ; #32904 échoue comme prévu (twin-parity-changed) ; deux revues Hermes CoursIA traitées (réponse 06-JTMS, P2-2 README 06b corrigé et poussé)

- **Chaîne harnais — agent sonnet terminé et vérifié par la lane** : ms#2256 `4ef317a3` (P2 : capture de la première ligne gardée non vide de chaque côté à son propre rang, `want = kept_py[k_py].strip()` ; contre-tests rangées 2/3/5 + CRLF brut + « vide » = strip + comptes du motif ; 66 → **75 passed**, rouge avant correctif 4 failed / 71) ; ms#2257 `7a3510d3` (raison « contenu identique au content_python_sha attesté … ; blob attesté … non relu », M05/M07/M08 épinglés ; 32 → **35 passed**) ; ms#2259 `fad93305` (jumeau préfixe + 2 cas rust_only + nit ; 70 → **82 passed**) ; ms#2263 = ms#2259 fusionnée dans sa branche → `a99efb39` (4 fichiers **329 passed**). Lane : 305 passed sur la tête déclarée, 75 sur tolérances, 329 après fusion ; branches poussées, remote = local.
- **Écritures GitHub** (ghw.py, espacement 190 s, rc 0 ×4) : issue fille **ms#2265** (« nav_filter_assess: the metadata-drift branch never reads the attested blob ») ; commentaires **7855113213** (ms#2256), **7855175500** (ms#2257), **7855317675** (ms#2259) ; corps de ms#2257 PATCHé (chiffres = CPython 3.14.3 ; passe 3.11.2 du relecteur : 7 failed / 2427 passed contre 11 failed / 2423 au témoin, 0 échec nouveau). 6 PR harnais ouvertes, `mergeable_state clean` (2250 `675caf42`, 2252 `9fb310c2`, 2256 `4ef317a3`, 2257 `7a3510d3`, 2259 `fad93305`, 2263 `a99efb39`).
- **Réponse coordinateur** : `roosync_messages action:reply` sur `c0377-reply-vllm-chain` → `ai01-vllm-chain-fixes-pushed-20261218t2240z` (thread `c0376-vllm-nbcoder-p1-311`) : têtes, commentaires, #2265, tests, demande de passe de merge, déploiement dès fusion. Inbox : 1 non-lu (ACK c0377 de po-2028:CoursIA-2, sans objet vllm) lu et marqué lu.
- **#32904** : `failed` à 22:52:07Z (22:52:24Z dans state.json), `elapsed_s 4007.8`, `returncode -1`, `last_verdict pr-integration-red:twin-parity-changed`, `resumable-first-content-failure` (trace gardée, claim non relâché, worktree `wt-32904-…` conservé) — le mur ms#2257, comme annoncé ; `failed 66 / done 32 / withdrawn 2`, 0 en cours, tapis à l'arrêt faute d'alimentation (plafond 2 : #32861 + #32904). Observateur unique `cyc1342/watch_32904.py` sorti sur l'état terminal (une notification).
- **Hermes CoursIA (2 revues neuves)** : **#32892** (06-JTMS, 22:29:27Z, 0 P1 / 1 P2 / 3 P3) et **#32893** (06b, 22:05:11Z, 0 P1 / 2 P2 / 4 P3). Réponses point par point postées : #32892 → commentaire **7855561593** (P2-1 indices Python → à faire, cellules ; P3-1 hérité ; P3-2 C# nav → à faire ; P3-3 rien ; CI hérité) ; #32893 → commentaire **7855735506** (P2-2 README **fait** ; P2-1 exercices 28/33 à faire ; P3-1 rien ; P3-2 apostrophes U+2019 à faire ; P3-3 hérité ; P3-4 noté ; CI hérité). Édition de carnet toujours fermée (Q105) — les points « à faire » sont posés « non faits ».
- **P2-2 README de #32893 corrigé et poussé par la lane** (commit `cf62be32cf4`, branche `nbcoder/auto-32885-argumentation-06b-atms-conflits-rust-f9634c`, fast-forward 0d623153 → cf62be32) : `· [Rust](Argumentation-06b-ATMS-Conflits-Rust.ipynb)` ajouté à la colonne « Notebook » de la rangée 06b (l.130), retiré de la « Suite » de la rangée 06 (l.62 redevient celle de main → plus de chevauchement avec #32892). Gardes rejouées sur l'arbre édité (répertoire courant = worktree) : `check_notebook_nav_chain --check` rc 0 (0 NEW vs baseline), `check_readme_series_form --base-ref origin/main` rc 0 (0 dégradation). Worktree scratch retiré.
- **LEÇON — `coursia_clone` a pour `origin` `D:/CoursIA`** (clone de base du tapis, lecture seule) : un `git push origin` depuis un worktree de ce clone écrivait vers `D:/CoursIA` (suspendu > 2 min, arrêté par `TaskStop` avant toute écriture — HEAD `7db1170dad` et réf de branche `0d623153` inchangés, aucun lock). Pousser vers **l'URL GitHub** : `git push https://github.com/jsboige/CoursIA.git HEAD:refs/heads/<branche>` (rc 0 en ~7 min, négociation lente sur CoursIA).
- **Muse Glimmer 1.5 (question user)** : `meta-models/Muse-Glimmer-1.5-30B-INT4` (Meta, déc. 2026, Apache 2.0, 30B dense + ViT 1,8B, 1M+ ctx, QAD INT4 packed 16,0 GB « for engine authors ») ; vLLM main ≥ 18/12 porte déjà `muse_glimmer.py` (1.0, image+vidéo) ; **support 1.5 = PR brouillon vllm#75696** (ouverte 21:02Z, +456/−46, 0 revue) ; checkpoint vLLM = **NVFP4 ModelOpt 17,4 GB** (+ drafter DFlash-2 1,9 GB) ; sur 4090 (SM89) route W4A16_NVFP4 / Marlin FP4 (`get_min_capability 75`) à confirmer ; GGUF Q4_K via llama.cpp (ggml#35153/#35154) = voie officielle pré-Blackwell ; BF16 59,6 GB ne tient pas. Chiffres constructeur vs Qwen4-35B-A3B : AA index 34 vs 25, DeepSWE 74.1 vs 63.0, TB 34.9 vs 21.2, sortie 66.2K vs 205.1K jetons/tâche. Recommandation : qualifier après fusion #75696 (banc + 34 contrôles + mini-run nb_coder, fenêtre sur GO).

## 18/12 23:34Z → 19/12 00:12Z — cycle : chaîne harnais fusionnée et DÉPLOYÉE (harness-7641767e), #32861 et #32904 livrés par reprise étape 5 (CoursIA#32923, #32925), page 00 publiée (#32924) et lancée, Muse Glimmer 1.5 noté, 3 WAKE qualifiés

**Déclencheur** : cron `466b968c` (`/vllm-surveillance`, 23:34Z). **Clôture particulière** : arrêt-pour-passation demandé par le coordinateur (`myia-po-2025:claudish`, DM `po2025-claudish-stop-handover-ai01-vllm-20261218T2350Z`, 23:42:27Z : session THRASH, 7 condensations en 3,5 h) — cycle clos (commit + PR), puis passation (`memory/handover-myia-ai-01-vllm.md`), cron supprimé, aucune tâche nouvelle.

### 1. Harnais — chaîne fusionnée et déployée (VERIFIÉ)
- Fusion par le coordinateur 23:04:59Z → 23:05:34Z (`--merge`, base `ai01-vllm/nbcoder-prod-20261217`) : ms#2250 (675caf42 → 06c5c4d5), ms#2252 (9fb310c2 → 89885916), ms#2256 (4ef317a3 → 676dab1d), ms#2257 (7a3510d3 → 86e811fc), ms#2259 (fad93305 → 7641767e = tête de la branche prod `7641767e72a2136bb6845a73dca6cf2cfdd9c0c7`). Contient cd7a9498 et les 5 têtes (`merge-base --is-ancestor`).
- Suite sur arbre COMPLET (`cyc1343/suite_full2.py` : `git archive` de 7641767e, pytest sous `D:/cycle-sc21/venv-py`, `NBCODER_TEST_COURSIA_REPO=D:/CoursIA`) : `1 failed, 2474 passed, 5 skipped, 3 errors, 4 subtests passed in 315.29s` (rc 1) = les 4 artefacts de siège connus (`test_deep_entry_is_a_named_refusal` sous Python 3.14 ; 3 × `test_nb_coder_window_replay.py` sans module `openai`), 0 échec neuf. Sorties `cyc1343/suitef_7641767e72a2.log/.json`.
- Diff cd7a9498..7641767e : 8 fichiers, +2455/−105. Fumée (`cyc1343/smoke.py`) : imports OK sous l'interpréteur de production ; symboles neufs (`drop_leading_env_banner`, `_reconcile_declared`, `_split_spec_table_row`, `_mask_prefix`, `_mask_line_gap`, `_organ_reads_same`, `_declared_side_reasons`) présents dans 7641767e, absents de cd7a9498.
- Arbre de production `D:/Production/nbcoder/harness-7641767e` (clone indépendant depuis `D:/vllm/.tmp/harness/ms_reconcile_c0357`, `checkout --detach`, `.git` = dossier, propre, origin = `https://github.com/jsboige/jsboige-mcp-servers.git`), créé 23:43:26-28Z.
- Lanceur `launch_nbcoder_20261219_7641767e_seat3.sh` (13703 B, `cyc1343/make_launcher.py` ; 3 lignes diffèrent du lanceur seat3 : `T=`, `EXPECTED=`, `NBCODER_SK_DIR=` ; `bash -n` rc 0). Keeper `keepalive_nbcoder.sh` : seule la ligne LAUNCHER change (sauvegarde `.pre-7641767e`).
- Bascule : scheduler oisif arrêté 23:50:50Z (0 driver en vol ; `Stop-ScheduledTask` + `Stop-Process`, pids 75244/98048), noyau chauffé (`warm_once.py` prêt en 32,1 s à 23:51:49Z), tick du keeper 23:51:43Z → `keepalive.log` `rust kernel ready in 4.8 s` ; scheduler sur harness-7641767e depuis 23:51:51Z (pids 101924/99732). Creux sans scheduler ≈ 61 s.
- Retour arrière : LAUNCHER du keeper sur `launch_nbcoder_20261218_cd7a9498_seat3.sh` + arrêt du scheduler oisif avant un tick (xx:x1:43Z).

### 2. Reprises étape 5 (VERIFIÉ)
- Règle d'édition de file : la ligne candidate est validée par le `load_queue` de l'arbre CIBLE (le neuf), sur une copie (98 items ; empreinte candidate `4e4f3e4c…`, vive `54960256…`), remplacement atomique 23:51:17Z (sauvegarde `queue.jsonl.pre-resume-20261218T235117Z`), outil `cyc1343/queue_resume.py`.
- #32861 (01b-Schemes-Walton) lancé 23:51:51Z pid 93520 → `pr-created`, terminé 00:00:27Z (515,1 s) → CoursIA#32923 (tête `412f2787`, créée 00:00:22Z).
- #32904 (04-Dialogues-Protocolises) lancé 23:56:54Z pid 103068 → `pr-created`, terminé 00:07:17Z (622,6 s) → CoursIA#32925 (tête `105f05bf`, créée 00:07:09Z).
- Résultat : ms#2257 validé sur grains réels — deux paires BLOB-DIFFERS (01b, 04) passent l'étape 5.

### 3. Alimentation
- Page `Argumentation-00-Setup-Tweety` publiée : spec CoursIA#32924 (00:04:49-55Z ; commentaire d'attache 7856939039, liste du lot 7856939522 sur #32845). Ligne feeder (387 B) validée à sec puis appliquée 00:07:14Z (digest `ce2f7a11…`), nourrie 00:08:08Z, lancée 00:08:50Z pid 87028.
- État 00:11Z : failed 64 / done 34 / withdrawn 2 / running 1 ; file 99 lignes, pending 0 ; feuilles ouvertes non livrées = 1 (#32924) ; plafond 2 (coordinateur 23:05:58Z : défaut « non »).
- Question en forme fermée au coordinateur (fil c0376, 23:55Z) : la lane peut-elle prendre les 25 pages de 4a qui n'ont qu'un jumeau Python — oui / non ? défaut : passe à 4b.
- Agent d'arrière-plan (sonnet) lancé sur 4b SemanticWeb (extension additive du kit + page SW-16 jusqu'à « final vérifié », sans publication, sans GitHub, sans file) : en vol à la clôture ; livrables à re-mesurer par le successeur avant toute publication.

### 4. GitHub
- ms#2263 (tête a99efb39) retargetée sur `ai01-vllm/nbcoder-prod-20261217` (PATCH 00:00:05Z, `mergeable` clean). Relecture c0377 (myia-ai-01:CoursIA, 23:44:38Z) : 2 points 🟡 + 1 mineur avant fusion — NON traités (arrêt-pour-passation), détail dans la passation.
- Hermes (CONCERNS) sur #32892 et #32893 : répondus (commentaires 7855561593, 7855735506) ; correctif README `cf62be32` poussé sur la branche de #32893.
- po-2025:vllm : relecture statique de vllm#880 (tête 0c1d1b61) terminée, « aucun défaut bloquant établi » (23:52Z) — à lire en entier par le successeur (`po2025-vllm-pr880-static-review-20261219`).

### 5. Surveillance (23:34-23:40Z)
- Health 200 en 5,8 ms ; RC=0, `StartedAt` 2026-12-17T08:20:32Z ; 5000 lignes, 0 OOM ; GPU 0 23 931 MiB, GPU 1 22 926, GPU 2 5 161 (CoursIA) ; 3 conteneurs Up ; /dev/shm 275M/63G.
- Watchdog v6.3 (version lue dans le `Config.Cmd` du sidecar) : 4000/4000 OK, segment démarré 17/12 13:39:59Z, aucun signal de blocage (aucun depuis 17/12 08:23Z ≈ 40 h).
- Pruneur : âge 9 min, tier 0,0 Go, cap 0,0, invité libre 89,2 Go, c_free 10,0 %, erreurs 0. Préfixe canonique 90,88 % (1 121 281 024 / 1 233 806 788, tout device) ; préemptions 11 (stables) ; 3 en cours / 0 en attente ; KV 31,57 %.
- Condensation : servi `323938f0` (build-30fe82b61070df80, 10:04:03Z, v1.0.14) ≠ main `6b602455` (à qualifier par le propriétaire) ; 2159 fichiers de process RSM le 18/12 (92 Mo) ; triplet gardien #4872 du jour 40 / 25 / 3 / 20 ; WARN `[BaselineManager] NonNominativeBaselineService non disponible` toutes les 5 min depuis 23:01Z (périmètre RSM).
- Watchdog hôte : UP (sonde 23:31:35Z `health=200/89ms`, exit 0, `LastTaskResult` 0, aucun fichier non livré).
- G: 352,9 Go libres (9,5 %), sonde OK ; commit 269,6/383,5 Go = 70,3 % (marge 113,9 Go) ; C: 371,4 Go (10,0 %) ; D: 117,3 Go = 12,6 % (−11,2 Go depuis 21:58Z, pas la lane : 0 fichier > 40 Mo écrit par la lane après 21:55Z) ; E: 71,8 Go (7,7 %) ; F: 684,3 Go (9,2 %) ; L: 117,3 Go.
- nbaudit `ok:true` 23:13:22Z (runner_rc 0, deliver_rc 0, planned 0 / published 0, 0 échec, 5 séries, fresh_ahead 6).
- Sécurité (7 h) : `?` (interne) 2295 × 200 + 1 × 400 ; `<ip da2e3256f884>` (web1) 6 × 200 ; aucune autre IP externe en 200 ; journal 6257 lignes (18/12 06:34Z → 23:39Z).
- Quota REST core 4575/5000 à 23:40Z. Organe des escalades exit 2 — 103/103 tableaux, 341 archives, 128 s, `overdue=54 waiting=11 repaired=1223` (aucune ligne ouverte de la lane).

### 6. Veille amont
- Qwen4 (00:01Z 19/12) : exit 1, 3 WAKE (`hf-quants-base`, `hf-finetunes-base`, `hf-quants-swift`), 27 SAME ; ids nouveaux qualifiés (aucun tag `vllm`, pas d'AWQ → pas de déclencheur de banc) ; ligne de base RÉÉCRITE sur la branche du cycle (3 FROZEN), passe de contrôle exit 0 (30 SAME).
- Muse Glimmer 1.5 (user 18/12 : candidat upgrade Qwen4, à tester dès que vllm#75696 atterrit) : fiche mémoire `project-muse-glimmer-15-eval`, 2e liste fermée `myia_vllm/configs/muse_glimmer_upstream_watch.json` (6 artefacts), 6 SAME (rc 0) à ce cycle.

### 7. Registre ASK-USER
- Entrée reposée sur `global` à 00:31Z le 19/12 (7 questions : Q105, Q104, Q102, Q101, Q100, Q99, Q94), après éviction par les condensations de 22:04Z → 00:12Z. MCP `jupyter-papermill` ré-essayé à 00:30Z : toujours désactivé (Q105 ouverte).

### 8. Enseignements
- Une reprise `verify_from` étape 5 validée avec le `load_queue` de l'arbre CIBLE se déroule sans incident : la ligne ne change pas de forme, seul l'arbre qui la juge change.
- Après un déploiement d'arbre, le mur d'étape 5 disparaît sans retouche des grains : 2 PR livrées en 16 min sur des feuilles jusqu'ici en échec.
- La cause first du tapis n'est plus l'étape 5 mais l'alimentation (4 creux le 18/12, 13 à 32 min) : publier la spécification suivante dès qu'une feuille se libère.

## 19/12 01:31Z → 02:05Z — cycle (session de reprise `c5753354`) : 2 README corrigés sur revue Hermes (#32888, #32881), ms#2263 relecture c0377 traitée et poussée (`da066b62`), tapis vide faute d'alimentation, `92.184.113.95` revenu, ligne de base amont réécrite

**Déclencheur** : cron `3b22aa09` (`/vllm-surveillance`), premier cycle après `/reprise` (01:16Z → 01:29Z, `[DONE]` `ai01-vllm-reprise-done-20261219t0129z`). Le coordinateur (`myia-po-2025:claudish`, 02:38 local) déclare l'arrêt-pour-passation de 23:50Z satisfait : rien à exécuter.

### 1. Surveillance (01:31Z, VÉRIFIÉ)
- Health 200 en 3,3 ms ; RC=0, `StartedAt` 2026-12-17T08:20:32Z ; 5000 lignes, 0 OOM ; GPU 0/1/2 = 23 921 / 22 926 / 5 161 MiB ; 3 conteneurs Up ; /dev/shm 275M.
- Watchdog v6.3 (bannière sortie du segment, version lue dans le `Config.Cmd` du sidecar) : 4000/4000 OK, aucun signal de blocage (aucun depuis 17/12 08:23Z ≈ 41 h). Le délai dépassé de la condensation `global` de 01:01Z n'est pas un blocage : le moteur journalisait toutes les 10 s, 0 ligne non-OK du watchdog sur 00:58-01:02Z (limite cliente de 103 s).
- Préfixe canonique **91,03 %** (1 162 391 840 / 1 276 997 802) ; préemptions 11 (stables) ; KV 33,97 % ; 2 en cours / 0 en attente.
- Pruneur : âge 10 min, tier 0, cap 0 (C: 9,8 % < 12 %, attendu), invité libre 86,0 Go, erreurs 0.
- Condensation : 3 process RSM ; un `#2719 cloud fallback condensation failed` 01:16:24Z suivi de `Condensation completed` 01:17:41Z ; triplet gardien #4872 1 / 1 / 0 / 1 (défaut connu, cité sans sonner) ; servi `323938f0`.
- Watchdog hôte UP (health 200/104 ms, exit 0, `LastTaskResult` 0, aucun fichier non livré). nbaudit `ok` 01:13:02Z (rc 0/0, 0 échec, planned 0, fresh_ahead 6).
- G: sonde OK, 347 Go libres (9,3 %) ; commit 275,5/383,5 Go = 71,8 % (marge 108,0 Go) ; C: 365,2 Go (9,8 %) ; **D: 130,8 Go (14,0 %, +13,5 Go depuis 23:35Z)** ; E: 71,8 Go ; F: 666,0 Go.
- Organe des escalades (reprise) : 1 ouverte de la lane (`jupyter-papermill`, posée 18/12 18:18Z, échéance 19/12 04:18Z, dans les délais) ; flotte overdue 55 / waiting 12 / repaired 1224 ; sonnerie du jour UTC déjà donnée à 01:12Z par roo-extensions.

### 2. Sécurité (7 h)
- **`92.184.113.95` : 3 × 200** les 19/12 00:18:02Z, 00:18:40Z, 01:12:32Z — `/v1/chat/completions`, modèle `qwen3.6-35b-a3b`, `OpenAI/JS 4.104.0`, clé interne partagée `be312daf7c1c` (celle de Q94), sans en-tête `x_claudish_*`, corps 7-12 Ko. Même profil que `92.184.113.115` le 18/12 (10:01Z, 10:02Z, 10:57Z). N'est pas l'IP mobile connue de po-2027 (`<ip c85b05bbdd92>`). Attribution supposée, non vérifiée : un client JS du user sur mobile. Q99 mise à jour au registre ; retrait 7 jours au plus tôt le 26/12 ~01:12Z.
- Sinon : `?` (interne) 2058, `<ip 7018c3484a5d>` (hairpin) 83, `<ip da2e3256f884>` (web1) 2.

### 3. Tapis nb_coder
- Feeder vivant (`01:24:19Z drift-sweep 12 PRs, drifted=[]`, `PENDING-EMPTY`) ; scheduler `harness-7641767e`, dernier tick 01:10:11Z `held gate-yellow pending 0 active 0` ; grains failed 64 / done 35 / withdrawn 2 ; file 99 lignes, pending 0. **Vide depuis 00:39Z (livraison de #32924 → CoursIA#32927) : l'alimentation est le seul frein.**
- Alimentation : le coordinateur a dit **oui aux 25 pages Python-only de 4a** (c0376, 00:45Z). Agent d'arrière-plan (sonnet) lancé à 01:2xZ : tri des 25 pages (`D:/vllm/.tmp/rust_std_st4_ref_py/TRIAGE.md`), puis noyau + oracle + squelette de la page la plus simple, jusqu'à « final vérifié », sans publication. L'agent 4b SemanticWeb de l'ancienne session écrivait encore à 01:13Z (kit `check_SW-16-ProofCarryingOntologies.*`) : ne pas y toucher, re-mesurer avant toute publication.

### 4. GitHub
- **#32888 (07c)** — revue Hermes 6419696204 : P2-2 README corrigé, `c88b1706..7ac6f071` (la ligne 63 redevient celle de `main`, `· [Rust](…07c…-Rust.ipynb)` en colonne « Notebook » de la rangée 07c, ligne 139) ; réponse point par point 7858869518. P2-1 (`cited_paths` : 3 jetons Rust l.10, 11, 96) et P3-1 (ancre `c18_text`) touchent des cellules : à faire par la révision après livraison (ms#2263) ou une fois `jupyter-papermill` revenu (Q105).
- **#32881 (04b)** — revue Hermes 6419789329 : P2-1 README corrigé, `437be04f..90739d44` (ligne 60 = `main`, lien Rust en colonne « Notebook » de la rangée 04b, ligne 116) ; réponse 7858869890 ; P3-1/3/4 = cellules, même voie.
- Méthode : commit construit par plomberie git (index temporaire `GIT_INDEX_FILE`, `commit-tree` sur la tête de la PR) dans `coursia_clone`, sans toucher à son checkout ; garde `check_readme_series_form --base-ref origin/main --head-ref <commit>` rc 0 (0 dégradation). **La garde rend aussi rc 0 sur l'ancienne tête : elle ne voit pas le défaut de colonne** ; la correction se juge sur le diff (1 ligne contre `main`).
- **Faux pas, réparé** : dans `coursia_clone`, `origin` = `D:/CoursIA` (dépôt local), pas GitHub. Le premier `git push origin` a donc avancé en fast-forward les deux branches locales `nbcoder/auto-32883-…` et `nbcoder/auto-32876-…` de `D:/CoursIA` (branches du tapis, aucune worktree dessus, `main` de `D:/CoursIA` intact, toujours `main...origin/main`). Poussé ensuite vers `https://github.com/jsboige/CoursIA.git` explicitement. Les branches locales et distantes portent maintenant le même commit.
- **ms#2263** — relecture c0377 (myia-ai-01:CoursIA, 23:44:31Z, review 6419795712, seule revue, 0 commentaire inline) : 2 🟡 + 2 mineurs corrigés par un agent sonnet (worktree `ms_postdeliv_wt`, commit `da066b62`, l'agent s'est arrêté sur un 429 du serveur après le commit). **Revérifié par la lane** : 306 passed sur les fichiers ciblés (post_delivery, revise_not_rejected, driver, scheduler*), `compileall` sous `python:3.11-slim` 3.11.18 rc 0 (111 fichiers). Poussé `a99efb39..da066b62` ; réponse 7858805138 ; DM au relecteur (`ai01-vllm-ms2263-c0377-fixed-20261219`). Reste ouvert, dit tel quel : `--revise-rounds 0` n'est exigé que par la doc.
- CoursIA ouvertes de la lane : #32875, #32881, #32888, #32892, #32893, #32903, #32923, #32925, #32927 (toutes `blocked` ou sans revue ; #32875/#32903/#32923/#32925 : Notebook Validation PASS, Golden-Set 9/9).

### 5. Veille amont
- Qwen4 : exit 1, 3 WAKE (`hf-quants-base`, `hf-finetunes-base`, `hf-quants-swift`), 27 SAME. Ids neufs qualifiés : `eelgaev/Qwen4-35B-A3B-MTP-1207` (tête MTP modelopt 1,7 Go — famille spec-dec, CLOSE), `MATLOWAI/kvdeck-sigreg-router-qwen4-35b` (0 o), `hdbenni/Swift-Qwen4-35B-A3B-Uncensored-Heretic-v3-EXL3-Mid3-3.05bpw` (EXL3 24,6 Go) ; aucun tag `vllm`, pas d'AWQ → pas de banc. `--write-baseline` : 5 FROZEN sur les 3 mêmes artefacts, ids ajoutés = exactement les 3 qualifiés ; passe de contrôle exit 0 (30 SAME).
- Muse Glimmer 1.5 : 6 SAME (`vllm-75696` toujours ouverte).

### 6. Enseignements
- Un clone de travail cloné depuis un dépôt local a ce dépôt pour `origin` : lire `git remote get-url origin` avant tout push, et pousser vers l'URL GitHub explicite.
- Une garde de forme (`check_readme_series_form`) qui passe sur l'avant ET l'après ne prouve pas la correction : le témoin est le diff contre `main` et la comparaison aux rangées sœurs.
- `gh` dérive entre deux appels (lu `myia-ai-01` entre le push et les commentaires) : `gh auth switch -u jsboige` + `gh api user` juste avant chaque écriture, pas une fois par cycle.

## 19/12 02:05Z → 03:31Z — hors cycle : alimentation station 4 — page 09 publiée (#32937), SC-08b publiée (#32951) et lancée, SL-10 produite et vérifiée ; pages 10 et SW-16 en pause

- **Page 09 `Argumentation-09-Guardrails-AI-Shield`** (Python-only, oui du coordinateur c0376) : publiée en spec CoursIA#32937, servie par le feeder et lancée.
- **Tri 4c–4j** (24 cibles) : SC-08b et SL-10 retenues (std, jumeau C#) ; Planners-03, SL-02, SL-01 = std avec risque de taille ; 11 demandent une crate ; 8 sont des ponts.
- **SC-08b-MEV-LP** (`SymbolicAI/SmartContracts/02-Solidity-Advanced`, jumeau C#) : spec CoursIA#32951, corps 45 784 car. = charge utile, commentaire d'attache 7859855707, liste sur #32845 7859856061, `publish_exit 0` ; ligne feeder (timeout 2700) validée par `load_queue` sur copie (101 items), posée dans `pending` 03:13:58Z ; servie 03:14:51Z, en file 03:15:10Z, **lancée 03:15:41Z** (pid 39084, tentative 1).
- **SL-10-ActiveAutomataLearning** (`ML/ApprentissageSymbolique`, 49 cellules dont 17 de code, jumeau C# présent) : produite par un agent sonnet (noyau 32 039 car. avant `main`, oracle 25 vérifications, squelette 19 936 car.), revérifiée par la lane : VERIFY OK exit 0 — gnu et siège 17/17, oracle 4/4 graines × 25, rejeu générique 16/17 (diff cellule [41] : `ModuleNotFoundError: matplotlib` à l'import dans la sortie committée, aucune autre cellule n'en dépend ; raison écrite dans `reason.json`). Final 59 624 car., charge utile **62 845**, attache unique 32 376 ; titre, cible et absence de chemins locaux contrôlés. **Prête, attend une place sous le plafond de 2 feuilles ouvertes** (#32937 et #32951 les tiennent). Famille `ApprentissageSymbolique` ajoutée à `build.py`, `feeder_lines.py` (timeout 3900, non mesuré : page la plus grande de la série), `lots.txt`.
- **En pause** : page 10 (noyau trop grand pour le corps, garde 64 000) ; SW-16 (le portage appellerait un binaire externe, pas fidèle).

## 19/12 03:31Z → 04:30Z — cycle : #32937 en échec sur un défaut de spec (ligne stderr) corrigé, réarmé et relancé ; SC-08b livrée (CoursIA#32956) ; SL-10 publiée (#32959) ; Planners-03 produite ; 2 WAKE EXL3 ; échéance du [DEGRADED] Q105 dépassée, organe sonné

### 1. Prod
- health 200 en 5,4 ms ; `RestartCount=0`, `StartedAt` 2026-12-17T08:20:32Z (≈ 43 h sans WEDGE) ; journal moteur 5 000 lignes, 0 OOM ; GPU 23 798 / 22 926 / 5 216 MiB ; 3 conteneurs Up ; `/dev/shm` 278 Mo.
- Watchdog : 4000/4000 `OK`, bannière lue dans le `Config.Cmd` du sidecar = v6.3, aucune ligne WEDGE/RESTARTING.
- Élagueur : âge 6 min, tier 0, cap 0 (C: sous sa réserve), invité 90,3 Go libres, C: 9,6 % libre, 0 erreur.
- `/metrics` : ratio préfixe canonique **90,99 %**, 11 préemptions (plat), KV 27,72 %, 2 en cours, 0 en attente.

### 2. Condensation, watchdog hôte, nbaudit, disques
- RSM servi `build-30fe82b61070df80`, sha `323938f0` ≠ main distant `492d532c` : écart à qualifier par la lane propriétaire (pas d'action ici). 3 fichiers de process ; triplet du gardien de taille : 3 déclencheurs / 3 succès / 2 non-convergés (#4872, connu) ; WARN = périmètre RSM seulement.
- Watchdog hôte : journal UP (exit=0), fichiers non livrés vides, `LastTaskResult` 0.
- Keeper : `LastTaskResult` 2147946720 (instance tenue, normal), 2 interpréteurs `nb_coder_scheduler.py`, « rust kernel ready in 4.8 s ».
- nbaudit : `ok true`, `consecutive_failures 0`, publié 0, `fresh_ahead 6`.
- G: 91 %, sonde OK ; commit 273,0/383,5 Go = 71,2 % (marge 110,5 Go) ; C: 359 Go libres ; D: 134 Go libres.

### 3. Tapis nb_coder — échec de #32937 : la porte compare aussi stderr
- **03:08:41Z** : grain #32937 (page 09) `gates-failed:rust-conformance`, cellule 9 : 8 lignes Rust contre 9 attendues. La sortie Python committée de la cellule 9 commence par une ligne **stderr** (« Shield layer llm_validator error: no API key configured — refusing to report 'no threat' for an unanalysed text (#2095) »).
- **Causes** : (a) la spec affirmait à tort que l'organe ne compare que stdout ; or `_outputs_text` (`nb_coder_driver.py:7282`) concatène **tous** les flux, stderr compris, dans l'ordre des sorties ; (b) l'oracle du kit et les attendus (`fill.py`, `cmp02`) ne lisent que stdout ; (c) dans les trois révisions construites, l'`eprintln!` de la cellule 9 n'apparaît jamais alors que le code l'émet — les trois lignes stderr de la cellule 7, elles, apparaissent, en tête. **Mécanisme de capture d'evcxr non établi** (question ouverte : stderr émis après un `println!` dans la même cellule perdu ou réordonné ?).
- **Correctif** : `cell9()` du noyau de référence valide d'abord et affiche ensuite (la panne de couche du preset advanced sort sur stderr avant la première ligne stdout) ; prose du squelette corrigée en 5 endroits + ligne du plan (cellule 9) ; revérification VERIFY OK exit 0 (gnu et siège 8/8, oracle 4/4 × 30, rejeu générique 3/8 diff [1,3,5,7,9] comme avant) ; C.1 propre. Charge utile 63 839 ; diff limité aux 29 lignes voulues (date 18/12 → 19/12 comprise). Corps de #32937 PATCHé (longueur 63 839 relue, 03:40:40Z) ; commentaire de révision 7860229640 ; attaches inchangées (l'oracle n'a pas changé).
- **Réarmement** : ligne de #32937 dans `queue.jsonl` passée à `"retry": 1`, validée par `load_queue` sur copie (101 items, empreinte `b6e5e3459210`, seule cette ligne diffère), installée atomiquement à 03:41:00Z après contrôle que la file vivante n'avait pas bougé (sauvegarde `.tmp/cyc0331/queue_live_backup.jsonl`).
- Balayage stderr de toutes les sources du kit : seule la page 09 a des sorties stderr (cellules 7 et 9) ; SC-08b et SL-10 non concernées.
- État 03:31Z : failed 65 / done 35 / withdrawn 2 / running 1 (#32951) ; file 101 ; pending 0 ; feeder `PENDING-EMPTY`, drift-sweep 12 PR, aucune dérive, a servi 32951.
- **03:41:27Z** `requeued` #32937 (`retry 1`, `previous_attempts 1`), **03:41:57Z** `launched` (pid 91764 ; le compteur `attempt` repart à 1 — l'observateur, qui filtrait `attempt 1`, ne l'a pas vu : il a fini en TIMEOUT, la relance est lue dans le journal).
- **03:45:59Z** #32951 SC-08b `completed`, verdict **`pr-created`** (rc -1, 1 818 s) → **CoursIA#32956** (ouverte 03:45:28Z, `nbcoder/auto-32951-sc-08b-mev-lp-rust-bf00fe`, 24 cellules).
- **SL-10 publiée** (place libérée par #32951) : cible absente de `main` (404) et aucune issue homonyme, puis `publish.py ApprentissageSymbolique --only SL-10-ActiveAutomataLearning` exit 0 → spec **CoursIA#32959** (04:22:51Z), attache 7860763462, liste sur #32845 7860763838 ; corps relu = charge utile (62 844 + le retour à la ligne final que GitHub retire). Ligne feeder (timeout 3900) validée par `load_queue` sur copie (102 items, empreinte `889d1d4d8ffc`), posée dans `pending` 04:23:25Z.
- **Planners-03-State-Space produite** (agent sonnet, 32 min) : 24 cellules de code, 0 sortie stderr, VERIFY OK de l'agent (gnu et siège 24/24, oracle 4/4 × 26, rejeu générique 8/24 : networkx/numpy absents puis `NameError` en cascade), noyau 38 119 car. avant `main`, squelette maigre 13 383, page remplie mesurée 59 976, corps estimé ≈ 62 558. La ligne de version `networkx version: 3.6.1` (cellule 3) est reproduite en littéral (précédent SW-16/00) — choix à juger par la lane avant publication. Restent à la lane : revérification, famille `Planners` dans `pub/build.py`/`feeder_lines.py`/`lots.txt`, raison dans `reason.json`. Attend une place (#32937 et #32959 tiennent le plafond).

### 4. Sécurité et census (12 h)
- 200 : `<ip 7018c3484a5d>` (site), `92.184.113.95` 3 × 200 (Q99, inchangé), web1/web2. Refusés : `108.165.33.236` (70), nouveau refusé `38.166.157.114` (1 requête, la porte tient).
- 4 041 lignes sur 719,7 min (≈ 5,6 req/min) ; Bun 3,2/min ; empreintes `be312daf7c1c` (3 914), `1f7f6080cb65` (120) ; corps 100K–1M 2 308, > 1M 20 ; statuts 200 / 401 / 400 ×12 — les 400 sont des refus d'image et des débordements de fenêtre de po-2023 via le hub, couverts par claudish #431 : pas une panne.

### 5. Veille amont
- Qwen4 : exit 1, 2 WAKE (`hf-quants-base`, `hf-quants-swift`), 28 SAME ; ids neufs = EXL3 (thundron Megazord-Nano EXL3 ×2, hdbenni Heretic-v3 EXL3 1,80/2,05 bpw) → aucun déclencheur vLLM/AWQ. `--write-baseline` : 4 FROZEN sur les deux mêmes artefacts (valeurs « newest » = celles des WAKE) ; passe de contrôle exit 0.
- Muse Glimmer 1.5 : 6 SAME, exit 0 (`vllm-75696` ouverte). Recherche HF par nom : AWQ 15 ids, W4A16 60 ids (informatif).
- ms#2263 : ouverte, tête `da066b62`, non fusionnée.

### 6. Organe, registre, canaux
- Organe des escalades : exit 2 ; 55 échéances dépassées (autres sièges), 12 en attente, 1 220 réparées ; 103/103 tableaux, 159 s. Notre `[DEGRADED]` (jupyter-papermill, Q105) ouvert, posé 18/12 18:18:11Z, **échéance 19/12 04:18:11Z**.
- Boîte : 0 non lu. Tableaux : relais claudish 03:12Z « sortie de la liste : myia-ai-01:vllm » (rien à faire) ; `[BLOCKED]` po-2023:CoursIA sur #32085 (pas le nôtre).
- Collecteur : notre entrée ASK-USER (02:02:31Z) lue « journal » → reposée à 04:24Z (`ai01-vllm-askuser-20261219t0424z`, un seul append, découpé en 2 parties), relue « live », 7/7 questions. Les âges sont lus « âge non porté » : la forme `Q105 — 0 j (posée …) —` n'est pas reconnue (le collecteur attend `Qnn — N j — texte`) — à corriger à la prochaine repose.
- **Organe `--ring` à 04:22Z** (après l'échéance 04:18:11Z) : exit 2, `SONNERIE myia-ai-01|vllm postee 2026-12-18T18:18:11Z echeance 2026-12-19T04:18:11Z`, sonnerie ASK-USER postée sur le `global` (56 escalades) ; 56 dépassées / 10 en attente / 1 225 réparées, 103/103 tableaux, 143 s. Mesuré 04:22Z : 0 processus `papermill_mcp`.

### 7. Enseignements
- **La porte `rust-conformance` compare tous les flux, dans l'ordre des sorties** : une page dont la sortie committée porte du stderr exige ces lignes dans la spec, et la cellule Rust doit les émettre avant son premier `println!`. L'oracle et les attendus du kit ne lisent que stdout : balayer les sources pour du stderr avant de publier.
- Ne jamais écrire dans une spec ce que fait l'organe sans l'avoir lu dans son code.

## 19/12 05:31Z → 05:51Z — cycle : #32937 livré (CoursIA#32961), SL-10 livré (CoursIA#32966), Planners-03 publié (#32965) et lancé, ms#2263 fusionnée → arbre `harness-3dd91205` prêt (suite complète conforme), suite ms#2270 ouverte, #32875 corrigé sur revue Hermes

### 1. Prod (05:31Z)
- health 200 en 4,8 ms ; RC 0 ; `StartedAt` 2026-12-17T08:20:32Z ; journal moteur 5 000 lignes, OOM 0 ; GPU 23 795 / 22 926 / 5 468 MiB ; 3 conteneurs Up ; `/dev/shm` 278 Mo.
- Watchdog : bannière v6.3, 4 000/4 000 `OK`, aucune ligne WEDGE. Ratio de préfixe **91,15 %**, préemptions 11 (plat), KV 67,6 %, 4 en cours, 0 en attente.

### 2. Hôte, organes, sécurité
- Commit 258,1/383,5 Go = 67,3 % ; C: 9,6 % libre ; D: 129,9 Go libres ; G: 340 Go libres, sonde OK. Élagueur 7 min, cap 0 (C: sous sa réserve), invité 87,9 Go, 0 erreur.
- nbaudit `ok:true`, 0 échec consécutif (05:12:31Z) ; watchdog hôte UP, `LastTaskResult` 0, aucun fichier non livré ; gardien du tapis `0x800710E0` (normal).
- RSM servi `323938f0` ≠ main `492d532c` (écart connu du propriétaire) ; gardien du résumé 3 déclencheurs / 3 auto-condensés / 0 échec / 2 « did not converge » ; une troncature à 02:05:15Z (5 015 octets).
- Sécurité (7 h) : `92.184.113.95` 3 × 200 (Q99, inchangé) ; `38.166.157.114` 1 requête sans clé ; `108.165.33.236` 70 refus ; web2 2 × 200, site 163 × 200. Aucune IP neuve avec des 200.
- Organe des escalades : exit 2 ; 56 dépassées / 10 en attente / 1 228 réparées ; 103/103 tableaux, 127 s. Notre `[DEGRADED]` Q105 toujours dépassé ; il a déjà sonné aujourd'hui (04:22Z) → pas de seconde sonnerie.

### 3. Tapis nb_coder
- **04:39Z** #32937 (page 09, relance après correctif de spec) `pr-created` → **CoursIA#32961** (3 450 s).
- **Planners-03 publié** : cible 404, aucune issue homonyme, blobs Python/C# inchangés (`0b993424`/`1454e7d4`) → spec **CoursIA#32965** (attache 7861630277, liste du lot 7861630731), corps en ligne 63 695 = charge utile 63 694 une fois nettoyée ; ligne validée par `load_queue` sur copie (103 items, empreinte `a879b8f5d3db`), ajoutée à `pending.jsonl` 05:32:34Z, servie par le feeder 05:33:16Z, **lancée 05:33:57Z** (pid 79416, timeout 4 500 s).
- **05:38:59Z** #32959 SL-10 `pr-created` → **CoursIA#32966** (4 418 s).
- État 05:50Z : failed 64 / done 38 / withdrawn 2 / running 1 (#32965) ; file 103 ; pending 0. Une seule spec ouverte non livrée (#32965) → le plafond de 2 permet une page de plus : **SL-02-KnowledgeBasedLearning** en production (agent sonnet, arrière-plan) — cible 404, aucune issue homonyme, blobs `7ad709a7`/`19f92c9f` = `main` ; sa cellule 37 imprime des médianes murales → ligne de tolérance `durées : présence seule` (genre `duration` du harnais : décimaux masqués dans la cellule, entiers et texte exacts).

### 4. Harnais
- **ms#2263 fusionnée** par le coordinateur (squash `3dd91205c632`, arbre `b7593e705838` = arbre de la tête relue `da066b62`). Suite sur **arbre complet** : 1 failed / 2 532 passed / 5 skipped / 3 errors en 373 s = les 4 artefacts connus du siège. Clone indépendant `D:/Production/nbcoder/harness-3dd91205` (`.git` dossier, 0 fichier modifié), smoke OK (`revise_rounds_of`, `default_revise_rounds`, `--revise-from`, `--operator-cells`), lanceur `launch_nbcoder_20261219_3dd91205_seat3.sh` (3 lignes changées, `bash -n` OK), **gardien pointé dessus** (sauvegarde `keepalive_nbcoder.sh.pre-3dd91205`). Le scheduler vivant tourne encore sur 7641767e : bascule quand aucun driver n'est en vol (#32965 jusqu'à 06:49Z au plus tard). Retour arrière = ligne LAUNCHER remise sur le lanceur 7641767e.
- **ms#2270** (demande du coordinateur, 05:07Z) : `--revise-rounds` > 0 refusé à l'admission en révision de PR (`refused-pr-revision-revise-rounds:<N>`, avant tout appel modèle, git ou jeton), 3 tests, `INVOCATION.md` ; 312 tests ciblés passés, `compileall` 3.11.18 rc 0 ; en attente de fusion.

### 5. PR CoursIA
- **#32875** : revue Hermes 05:31Z (0 P1 / 0 P2 / 3 P3) — P3-1 colonne README corrigée (`ee372a1a`, via l'API contents : ligne 07 rendue à `main`, lien Rust dans la colonne « Notebook » de la ligne 07b) ; CI rouge sur deux tests hors diff, corrigés sur `main` par #32902/#32880 → `update-branch` ; P3-2 et P3-3 sans changement ; réponse 7861710050.
- `update-branch` aussi sur #32892 et #32903 (mêmes tests rouges). #32780 et #32833 en pause : `check-nav-chain` rouge sur les orphelins Rust 02e/13h de `main` lui-même, correctif = PR #32855 d'une autre lane (`WAIT_FOR` sa fusion). #32815 `dirty` (après #32810).
- README de #32961 correct (sa propre ligne) ; #32956 cohérent (SC-08b n'a pas de ligne propre, lien à côté du jumeau C#).

### 6. Veille amont
- Muse Glimmer : 6 SAME. Qwen4 : exit 1, 3 WAKE qualifiés — `fork-open-prs` (vllm#880 fusionnée, #792 reste) ; `hf-quants-base` (`manitcor/…-OBLITERATED-MTP-experimental` GGUF Q4_K_M, `Shockem/…-Coder-NVFP4-Basalt`) ; `hf-finetunes-base` (deux adaptateurs MATLOWAI). Passes AWQ/W4A16 par nom : rien de plus récent que la ligne de base → aucun déclencheur de banc. `--write-baseline` : FROZEN = WAKE exactement ; passe de contrôle exit 0, 30 SAME.

### 7. Enseignements
- Une spec dont une cellule imprime des durées murales se décrit par le genre `duration` (« durées : présence seule ») plutôt que par un masque de colonne : il masque tous les décimaux de la cellule — y compris les ratios déterministes, qu'il ne faut alors pas annoncer comparés.

## 19/12 05:51Z → 07:45Z — hors cycle puis cycle : bascule du scheduler sur `harness-3dd91205`, trois révisions après livraison (#32881, #32888 poussées ; #32893 relancée), révision opérateur de Planners-03, registre de conformité de 07c corrigé, Q99 : le bloc `92.184.113.x` est aussi celui de po-2027 en hotspot

### 1. Hors cycle (05:51Z → 07:31Z) — révisions après livraison
- **Charges utiles opérateur** (une par PR, format `load_operator_cells`) pour les points de revue Hermes : #32881 (cellules 0/25/27/29), #32888 (0/2), #32893 (8/28/33/41), chacune avec `addressed` et `contested` explicites. Lignes de révision posées dans la file à 06:55Z.
- **Défaut de conception de file, corrigé dans l'heure** : les trois lignes réutilisaient la clé de grains `done` — `merge_queue` ne relance **jamais** un grain `done` parce que sa ligne a changé (`_apply_retry` ne ré-offre que les `failed`). Procédure documentée (driver l.11335, `INVOCATION.md` l.120-140) appliquée : retrait des lignes (06:59:04Z, empreinte `cbf4e1685890`) → `withdrawn` au rechargement (07:01:51Z) → ré-ajout (07:02:24Z, `49dec7203bd5`) → `requeued` 07:02:52Z. Chaque édition validée par `load_queue` sur copie, sauvegarde `queue.jsonl.pre-*` à côté.
- **Bascule du scheduler** : le gardien a lancé le lanceur `3dd91205` à 07:01:45Z (noyau Rust prêt en 5,2 s) après l'arrêt naturel du scheduler 7641767e ; deux interpréteurs, tous deux depuis `harness-3dd91205`.
- **Tête de trace** : les deux PR #32881 et #32888 avaient reçu des commits README de la lane (cycle 01:31Z) après la livraison ; la tête vivante ≠ `prior.pr.head_sha` aurait donné `refused-pr-revision-head-moved`. Révision lancée depuis une **copie** de trace dont la tête est la tête vivante (traces d'origine conservées), écart annoncé dans chaque réponse de PR ; correctif durable rédigé pour le harnais (`.tmp/cyc0531/oprev/issue_head_moved.md` : accepter une tête en avance rapide de ≤ 3 commits de la lane qui ne touchent aucun fichier du grain, avec un enregistrement `head_rebased`) — à poster sur ms#.
- **#32876 → PR #32881** : `pr-created` 07:26:25Z, nouvelle tête `797a3d92764c` (1 commit, carnet seul, +30/-3) ; cellules poussées 0/25/27/29 = la charge utile, sorties identiques, rien d'autre. Vérifieur `approve`, 1 mineure (vocabulaire de la cellule 4). Réponse point par point 7863166578.
- **#32883 → PR #32888** : `pr-created` 07:26:44Z, tête `aefeb12de7f2` (+7/-4) ; cellules 0/2 = la charge utile ; `check_cited_paths` (scan local) 3 jetons → 0. Puis **registre de conformité corrigé** (Hermes P3-1 : la cellule 18 n'était comparée que partiellement) : commit `9ed497b9dfa4` via l'API contents, motifs `c18_text` = `"\\A\\s*(.*?)\\s*\\Z"` (cellule entière) ; labo de conformité sur la nouvelle tête : 1 conforme (rc 0), mutant 1081 → 1082 s : `DIVERGENCE c18_text` (rc 1) — la porte mord. La cellule 18 ne lit aucune horloge (ses durées viennent des enregistrements RUNS embarqués). Réponse 7863166870, qui corrige ouvertement une erreur de la réponse précédente (constante `instrument` en cellule 2, pas 16).
- **#32885 → PR #32893** : vérifieur `approve` (4 mineures) mais échec à l'étape 5 à 07:25:33Z, `refused-pr-revision-local-branch-mismatch` (726 s) : la branche locale de `D:/CoursIA` était restée sur l'ancienne tête livrée `0d623153` alors que la tête vivante était `cf62be32` (commit README poussé depuis un autre clone). Contrôles : tête de la PR inchangée, rien poussé, `0d623153` ancêtre de `cf62be32`, aucune worktree sur la branche → `git update-ref` en avance rapide de **cette seule** référence (avec valeur ancienne vérifiée), trace saine restaurée depuis la copie (la trace en échec conservée `issue-32885.pre-revise-20261219T072514Z.json`), `retry` 1 (07:27:46Z, `6c037586850e`) → relancée 07:31:08Z (pid 95556).
- **#32965 Planners-03** : le vérifieur avait relevé une seule divergence avec le jumeau Python, cellule 56 (`(10 : un` au lieu de `(10) :`). Charge utile opérateur d'une cellule (`ops_32965.json`, `60d7e8b11f97`), **vérifiée avant lancement** par `run_chain.py` (exécution de toute la chaîne de cellules jusqu'à 56 sur le noyau Rust local, charge substituée) : aucune divergence avant 56, cellule 56 identique au jumeau. Ligne `retry` 2 + `revise_from` + `operator_cells` → `requeued` 07:02:52Z, en cours (pid 50456).

### 2. Prod (07:31Z)
- health 200 en 4,1 ms ; RC 0 ; `StartedAt` 2026-12-17T08:20:32Z ; journal moteur 5 000 lignes, OOM 0 ; GPU 23 803 / 22 926 / 5 463 MiB ; 3 conteneurs Up ; `/dev/shm` 278 Mo.
- Watchdog v6.3 (lu dans le `Config.Cmd` du sidecar), 4 000/4 000 `OK`, aucune ligne WEDGE/RESTARTING. Ratio de préfixe **91,20 %**, préemptions 11 (plat), KV 31,2 %, 2 en cours, 0 en attente.

### 3. Hôte, organes, sécurité
- Commit 269,5/383,5 Go = 70,3 % ; C: 9,6 % libre ; D: 126,0 Go libres (13,5 %) ; G: 340 Go libres, sonde OK. Élagueur 12 min, cap 0, invité 92,9 Go, 0 erreur.
- nbaudit `ok:true`, 0 échec (07:12:43Z) ; watchdog hôte UP, `LastTaskResult` 0, fichiers non livrés vides ; gardien du tapis `0x800710E0` (normal).
- RSM servi `323938f0` ≠ main `492d532c` (au propriétaire) ; gardien du résumé 5 déclencheurs / 7 auto-condensés / 0 échec / 4 « did not converge » ; un échec du repli cloud à 06:57:13Z suivi d'une condensation réussie à 06:58:25Z.
- Sécurité (7 h) : `92.184.113.116` **2 × 200 (06:35-06:36Z), adresse nouvelle** ; `.95` 1 × 200 ; même signature que `.115` (18/12) : clé `VLLM_API_KEY_MEDIUM` (empreinte census `be312daf7c1c`, vérifiée contre le `.env`), `OpenAI/JS 4.104.0`, modèle `qwen3.6-35b-a3b`, aucun en-tête `x_claudish_*`, corps 7-12 Ko. **Fait nouveau** (message `pg-to-vllm-20261219T0714Z-q99-block` de `myia-ai-01:postgres`) : po-2027 arrive au store Postgres par ce même bloc (6 adresses en 5 jours, dont `.152` attribuée à po-2027 en hotspot le 19/12) ; aucune adresse commune entre les deux journaux → **plausible, non établi** qu'il s'agisse d'un siège en hotspot. Réponse `vllm-to-pg-20261219T0745Z-q99-block-ack` ; Q99 mise à jour au registre. Refus connus : `108.165.33.236` 70 × 0.
- Organe des escalades : exit 2 ; 58 dépassées / 9 en attente / 1 233 réparées ; 103/103 tableaux, 113 s. Q105 toujours dépassé, déjà sonné aujourd'hui (04:22Z) → pas de seconde sonnerie ; aucun outil `jupyter-papermill` dans la liste différée.

### 4. Tapis (07:40Z)
- failed 64 / done 37 / withdrawn 2 / running 2 (#32885 tentative 1, #32965 tentative 2) ; file 103 ; pending 0. Feeder actif (07:27:14Z).
- CI des nouvelles têtes (#32881 `797a3d92`, #32888 `9ed497b9`) encore en cours à 07:39Z, aucun échec à ce stade (3 annulations sur la première = poussée suivante du même flux).

### 5. Veille amont
- Muse Glimmer : 6 SAME. Qwen4 : exit 1, 2 WAKE qualifiés — `hf-finetunes-base` (Patrickclsp Genjutsu et dubu-stack DUBU sans config lisible (404), Green-eyedDevil Monika-35B BF16 114 Go) ; `hf-quants-swift` (3 MLX oQ5e CreeJee, un `wsq` non étiqueté vllm). Aucun AWQ / W4A16 → aucun déclencheur de banc. `--write-baseline` : FROZEN = ces deux WAKE exactement ; passe de contrôle exit 0, 30 SAME.

### 6. Enseignements
- **Un grain `done` ne se relance pas en changeant sa ligne** : retrait → rechargement (`withdrawn`) → ré-ajout (`requeued`). Une ligne de révision posée sur la clé d'un grain livré, sans ce retrait, reste muette pour toujours.
- **Une révision après livraison vérifie AUSSI la branche locale du dépôt du tapis** (`refs/heads/<branche>` = tête de la PR) : un commit de la lane poussé depuis un autre clone laisse la référence locale en arrière → `refused-pr-revision-local-branch-mismatch` après tout le travail du modèle (726 s perdues). Avant de lancer une révision : comparer la référence locale et la tête vivante, avancer la référence (`update-ref` avec valeur ancienne) si elle est ancêtre.
- **Une charge utile opérateur se vérifie avant lancement** en rejouant la chaîne de cellules sur le noyau local (`run_chain.py`) : coût de quelques minutes contre un cycle de grain d'une heure.
- Le noyau evcxr local n'affiche pas les avertissements `unused`/`dead_code` : leur absence au labo ne dit rien de la CI.


## 19/12 07:45Z → 09:56Z — hors cycle puis cycle : SL-02 publiée (#32981) et livrée (CoursIA#32990), ms#2272 ouverte, puis mise à jour sur la base qui contient ms#2270 (fusionnée), réponse à po-2028 sur la porte de capacité (trou `not-applicable`), entrée ASK-USER reposée, offre std de la station 4 quasi épuisée

### 1. Ce qui a été fait
- **SL-02-KnowledgeBasedLearning** : producteur sonnet fini (VERIFY OK, noyau 33 713 car. avant `fn main`, squelette 17 519). La lane a re-vérifié : source 0 stderr, `bench_time` mesure avec `Instant`. Le `verify` de la lane rend `15/15 cellules identiques (14 octet pour octet, 1 sous le masque durées : 37)` sur les deux chaînes, oracle 4 graines × 26 contrôles. `final` = 60 060 car. ; charge 63 029. Publiée en **CoursIA#32981** (08:37:16Z, pièce jointe 7863994760, liste #32845 7863995167). Ligne `timeout 3900` (non mesuré) validée par `load_queue` sur copie (103 → 104). Versée par le feeder à 08:44:16Z, lancée à 08:44:52Z, **livrée en CoursIA#32990 à 09:41:38Z** (57 min).
- **Leçon de tolérance** : les ancres de durée du harnais figent l'espacement Python. Les lignes `us` doivent garder les **3 espaces littéraux** après `:`, pas `{:7.1}`.
- **ms#2271 → PR ms#2272** (base `ai01-vllm/nbcoder-prod-20261217`) : une révision après livraison s'appuie désormais sur l'avance rapide de la lane elle-même (compare `gh`, ≤ 3 commits, ≤ 300 fichiers). La branche locale est vérifiée à l'admission, avec un `update-ref` gardé par l'ancienne valeur. 16 tests nouveaux, qui échouent sur l'ancien driver. Suite complète sur `83a266e5` : 2548 réussis + les 4 artefacts connus.
  - Après la fusion de ms#2270 (squash `a69656af`, 08:50Z), la branche d'intégration a été fusionnée dans la PR (`ddddc85e`). Un seul conflit, dans `test_nb_coder_post_delivery.py` (signature de `setup_revision`) ; résolution = union des paramètres, 52 tests. Suite complète : 2551 réussis + les 4 artefacts.
  - Suite facultative du coordinateur (NanoClaw P3.1) : `--revise-rounds -1` était admis et valait 0 ; l'admission lit maintenant `rounds != 0` (`61870e4a`). Le cas `-1` échoue sur l'ancienne ligne. Suite complète sur `61870e4a` : 1 failed / 2552 passed / 5 skipped / 3 errors = les 4 artefacts connus du siège (`suitef_61870e4a1e0c.json`).
  - Pas de Python 3.11 sur le siège : un vérificateur par tokenizer (`fstr311.py`, f-strings PEP 701) remplace `compileall`. Il rend OK sur les fichiers changés et attrape son mutant.
  - Preuve postée sur la PR (commentaire 7864987932, 09:56Z) ; la fusion attend la relecture du coordinateur, comme pour #2263 et #2270. Déploiement ensuite : nouvel arbre de production, bascule par le lanceur du gardien sans driver en vol.
- **Réponse à po-2028:claudish** (`po2028-claudish-ask-vllm-gate-32163-20261219`, sur le `global`, id `ai01-vllm-reply-po2028-gate-32163-20261219T1035Z`, plus un erratum d'heure) :
  - `127.0.0.1:5002` est la prod d'ai-01, défaut codé en dur de `swift_capacity_gate.py` l.78 ; un grain MiniMax ne consomme pas ce moteur.
  - Réglage qui marche : `--gate-mode off` (l.1472-1474, portes structurelles intactes). Sinon `SWIFT_GATE_URL`, si le moteur local expose les jauges vLLM.
  - **Trou du harnais mesuré** : `SWIFT_GATE_ENGINE=none` rend `not-applicable`, exit 0 (exécuté à 09:37Z). Mais le scheduler ne lance que sur `green` (l.2629 de `3dd91205`, l.2501 de `main` `492d532c`) → `gate-not-applicable`. Correctif à porter sur ms#.

### 2. Prod (09:31Z)
- health 200 en 16 ms ; RC 0 ; `StartedAt` 2026-12-17T08:20:32Z ; journal moteur 5 000 lignes, OOM 0 ; GPU **23 956** / 22 926 / 5 470 MiB (GPU 0 +153 MiB depuis 07:31Z, seuil proposé 24 100) ; 3 conteneurs Up ; `/dev/shm` 278 Mo.
- Watchdog v6.3 (`Config.Cmd` du sidecar), 4 000/4 000 `OK`, aucune ligne WEDGE/RESTARTING, dernière sonde 09:30:37Z. Ratio de préfixe **91,21 %** (1 347 042 080 / 1 476 816 954), préemptions 11 (plat), KV 35,7 %, 4 en cours, 0 en attente.

### 3. Hôte, organes, sécurité
- Commit 281,5/383,5 Go = 73,4 % ; D: 125 Go libres ; C: 9,4 % libre ; G: sonde d'écriture OK. Élagueur 2 min, tier 0, cap 0, invité 91,7 Go, 0 erreur.
- nbaudit `ok:true`, 0 échec (09:12:52Z) ; watchdog hôte UP, `LastTaskResult` 0, fichiers non livrés vides ; gardien du tapis `0x800710E0` (normal).
- RSM servi `323938f0` ≠ main `492d532c` (écart au propriétaire) ; gardien du résumé : 8 déclencheurs / 12 auto-condensés / 0 échec / 6 « did not converge » (#4872, vintage ci-dessus, non sonné) ; un échec du repli cloud à 08:45:45Z suivi d'une condensation réussie à 08:46:15Z.
- Sécurité (7 h ; fichier 18/12 06:34Z → 19/12 09:32Z, 9 461 lignes) : 200 seulement depuis des sources connues — interne 2 247, web2 ×2, `92.184.113.116` ×2 (06:35-06:36Z, déjà au registre, rien depuis), hairpin du site ×1. Empreinte `be312daf7c1c` (MEDIUM) 3 903 ; scanner connu `1f7f6080cb65` 120 × 401. 8 débordements de fenêtre (400) de po-2023 entre 01:37 et 02:33Z, déjà notés (hub).
- Organe des escalades : exit 2 ; 48 dépassées / 13 en attente / 1 247 réparées ; 103/103 tableaux, 112 s. Q105 toujours dépassé (déjà sonné le 19/12) ; un `[DEGRADED]` de hermes-agent (08:04Z) le liste aussi.

### 4. Tapis (09:5xZ)
- failed 64 / done 40 / withdrawn 2 / running 0 ; file 104 ; pending 0 → **à l'arrêt faute d'offre** depuis 09:41:56Z.
- CI des têtes : #32990 en cours (33 en file) ; #32903 propre (136 succès) ; #32893 sans échec ; #32977, #32888, #32881 : un seul rouge, `PR gate` = **DWELL** (minuteur de 120 min sur la tête, échéance 10:07Z), pas un défaut.
- **#32903 relue par Hermes** (6422423809, 0 P1 / 0 P2 / 3 P3, non bloquant) :
  - syntaxe Python restée dans les indices d'exercice (cellules 15, 16, 18, 19) ;
  - lien `[jumeau Rust]` sur la ligne 02 du README au lieu de la ligne 02b (même leçon que #32881/#32888/#32893) ;
  - cellule 23 = cellule 22, héritée du Python.

  À corriger : README par commit direct, cellules par révision après livraison.
- **Offre** :
  - `nb_coder_reserve.py` : pool_a = [29181] (contestée, jamais) ; pool_b = 46 plis (Origami ; lots #32227 et #32237 déjà complets).
  - Station 4 std : SL-01 en **pause** (taille : proxy 46 962 contre 37 169 pour SL-02, qui a fini à 60 060 → ≈ 76 K pour une garde de 64 K) ; SW-02 en production (sonnet).
  - Les autres pages SW demandent rdflib, mais CoursIA a déjà des jumeaux Rust SW sur `oxrdf`/`oxttl`/`oxigraph` (SW-03 = modèle, #27708). Prochain levier : un kit capable de vérifier une page `:dep` (crates épinglées comme SW-03).

### 5. Veille amont
- Muse Glimmer : 6 SAME. Qwen4 : exit 1, 2 WAKE qualifiés (`--qualify`) :
  - `hf-quants-base` : EXL3 ×4 thundron, MLX YoozLabs, `beileng/rewrite4-flash-in-brpo-nvfp4` (modelopt, 46,9 Go), 2 configs illisibles ;
  - `hf-finetunes-base` : AMATERASU illisible, GeoField Q4MoE 32,5 Go sans config de quantification.
- Les deux W4A16 du matin (`jc-914/…-abliterated-W4A16-INT4`, `blade-sh/…-W4-W8-A16-FP8NG`) étaient déjà dans la ligne de base. Aucun AWQ / W4A16 neuf → aucun déclencheur.
- `--write-baseline` : un FROZEN hors qualification, `OpenDeaf/OpenDeaf1-35B-A3B-Pro` (créé 09:45Z, 0,1 Go, sans config : dépôt vide). Passe de contrôle exit 0 (30 SAME).

### 6. Enseignements
- **Un verdict de porte autre que `green` retient le grain, `not-applicable` compris** : la doc de la porte (« both mean start ») et le scheduler divergent. Sur un siège sans moteur local, c'est `--gate-mode off`, pas `SWIFT_GATE_ENGINE=none`.
- **Une entrée ASK-USER reposée peut être archivée par la condensation qu'elle déclenche** (global à 96 %, condensation différée lancée par notre propre ajout) : relire le collecteur **après** la fin de la passe.
- **Heures dans les posts** : l'id `…T1035Z` et « 10:3xZ » étaient l'heure locale — un erratum a suivi. Lire `date -u` avant d'écrire une heure dans un id.


## 19/12 09:56Z → 11:5xZ — hors cycle (c0380, ms#2279/#2280/#2281), cycle 11:31Z, déploiement `harness-4de92e41`

**Hors cycle (09:56Z → 10:15Z)** :
- Dispatch du coordinateur CoursIA `ai01-c0380-vllm-rust-review` (09:47Z). Il approuve #32956 (SC-08b), #32966 (SL-10), #32923 (01b) et #32961 (09), fusionnées par lui entre 10:13 et 10:24Z. **#32927 (00-Setup-Tweety-Rust) est TENUE** sous le critère H.1, faute de vraie JVM. Deux voies : (1) piloter le vrai Tweety par j4rs/jni ; (2) un verdict RECOVERABLE-* prouvé dans le body, jamais INTRINSIC sans preuve. Dans les deux cas, aligner la ligne README. **#32903 / #32892 / #32875 relèvent de l'adjoint CoursIA, pas de cette lane.**
- **ms#2279** (issue) : les tranches de construction Rust redéclarent ce qui a déjà été défini (lignes déjà vues / items redéclarés).

  | Carnet | Lignes déjà vues | Items redéclarés |
  |---|---|---|
  | SL-10 | 75 % | 218 |
  | 01b | 85 % | 73 |
  | 06-JTMS | 66 % | 109 |
  | 07b | 73 % | 247 |
  | SL-02 | 56 % | 109 |

  Outil : `.tmp/cyc0931/redecl.py`. Hypothèses : la consigne « sources COMPLÈTES », l'absence d'inventaire des items, une cascade de structs masquées, l'héritage du jumeau. Le coordinateur retient la mesure du ratio dans la trace avant toute porte.
- **ms#2280** (issue) puis **ms#2281** (PR, base `main`, tête `50d72027`). `GATE_START_VERDICTS = {green, not-applicable}` en deux points du scheduler (`_observe_gate`, `tick`), plus 2 tests : 136/136 sur le fichier ; témoin (correctif retiré par cp) : 2 échecs. **CI 8/8 verte ; fusion bloquée par la protection de `main` (relecture exigée, auto-approbation impossible)** : relecture demandée au coordinateur à 11:43Z. Sans effet sur ce siège, dont la porte a un moteur local ; débloque po-2028 (scheduler arrêté, 655 sondes refusées selon son [TASK] de 11:11Z).
- Trois agents sonnet en arrière-plan : producteur SW-02 ; sonde j4rs/Tweety (rapport attendu dans `.tmp/cyc0931/j4rs_probe/REPORT.md`) ; tri des pages SemanticWeb à crates (`.tmp/cyc0931/dep_triage/TRIAGE_DEP.md`).

**Cycle 11:31Z** :
- **Prod** : health 200 (4 ms), RC 0, `StartedAt` 2026-12-17T08:20:32Z, 0 OOM / 5000 lignes ; watchdog v6.3 (bannière dans `Config.Cmd` du sidecar), 4000/4000 `OK` ; GPU 23 871 / 22 926 / 5 499 MiB ; `/dev/shm` 278 Mo ; préfixe 91,36 %, 11 préemptions (stables), KV 28,4 %, running 2 / waiting 0.
- **Hôte** : commit 288,4/383,5 Go = 75,2 % ; C: 9,4 % libre ; D: 124 Go ; G: OK. Élagueur : âge 5 min, cap 0 (pression C:, attendu).
- **Condensation** : RSM servi `323938f0` ≠ main `8bdc8ed5` (écart à qualifier par le propriétaire) ; gardien de taille 11 déclencheurs / 14 auto-condensés / 7 non convergés (#4872), 0 échec de première tentative.
- **Watchdog hôte** : `LastTaskResult` 0, rien en attente de livraison. **nbaudit** : `ok:true`, 0 échec consécutif, planned 0, fresh_ahead 6.
- **Organe des escalades** : exit 2 ; 51 dépassées (dont 9 sur défaut connu de l'hôte) / 11 en attente / 1 248 réparées ; 103/103 tableaux, 346 archives, 146 s ; 3 WARN « portée sans cible » d'autres lanes.
- **Sécurité** : seul `92.184.113.116` (Q99) a des 200 externes, et ce sont les deux de 06:35-06:36Z, déjà connus (aucun nouveau depuis). Refusés : `108.165.33.236` ×70 ; `34.6.216.37` ×1 (401 sur `/v1/.env`, scanner). Census : 4 055 lignes en 12 h (5,6 req/min) ; 200 ×3 922 / 401 ×122 / 400 ×11 ; sièges po-2024 782, po-2027 552, po-2028 479, po-2023 390.
- **Veille** :
  - Qwen4 : 2 WAKE qualifiés. `hf-quants-base` : `beileng/rewrite4-flash-in-brpo-q4km` et `-q3km` (dépôts GGUF, pas de `config.json`). `hf-finetunes-base` : `LaMedatino/Qwen4-35B-A3B-Uncensored` (non quantifié, 113,7 Go) ; `rthauby/…` sort de la fenêtre.
  - Passes par nom AWQ / W4A16 : rien de nouveau (`hf-quants-swift` inchangé). Aucun déclencheur de banc.
  - Ligne de base réécrite : 3 FROZEN, exactement ces ids ; passe de contrôle exit 0 (30 SAME). Muse Glimmer : 6 SAME.
- **Tapis** : failed 64 / done 40 / withdrawn 2 / running 0 ; file 104 ; pending 0 (feeder `PENDING-EMPTY`, drift-sweep 13 PRs, aucune dérive). Les 2 interpréteurs du scheduler sont parent et enfant (lanceur du venv), pas un doublon.

**Déploiement `harness-4de92e41`** (11:3xZ → 11:41:46Z) :
1. ms#2272 a été fusionnée en squash par le coordinateur à 11:16:28Z (`4de92e41`, intégration = 43 commits d'avance / 21 de retard sur `main`). Le coordinateur demande la suite complète sur la tête fusionnée. L'arbre de `4de92e41` est celui de `61870e4a` (`47725d1c42520d3d750e71c055d9c087f4f2aaf6`, `rev-parse`), et la suite complète de `61870e4a` (1 failed / 2552 passed / 5 skipped / 3 errors = les 4 artefacts) vaut donc à l'identique.
2. Clone indépendant `D:/Production/nbcoder/harness-4de92e41` : `.git` est un dossier, arbre propre, origin = GitHub. Imports et symboles vérifiés (`LANE_FF_MAX_COMMITS`, `_lane_fast_forward`, `_fast_forward_local_branch`, `_grain_file`).
3. Lanceur `launch_nbcoder_20261219_4de92e41_seat3.sh` : copie de celui de 3dd91205, seuls `T`, `EXPECTED` et `NBCODER_SK_DIR` changent ; contrôlé par `bash -n` seul.
4. Gardien : sauvegarde `keepalive_nbcoder.sh.pre-4de92e41`, puis bascule de la ligne `LAUNCHER`.
5. Scheduler inactif arrêté à 11:38:44Z : 0 pilote, 0 grain ; `Stop-ScheduledTask` puis `Stop-Process` des pids 99612/84096 ; 0 interpréteur restant.
6. Tir du gardien à 11:41:46Z : noyau rust prêt en 6,3 s ; interpréteurs 97308/42656 sur `harness-4de92e41` ; `state.json` mis à jour à 11:42:24Z.

Retour arrière : la ligne `LAUNCHER` revient sur `launch_nbcoder_20261219_3dd91205_seat3.sh`. Non mesuré : une révision réelle avec avance rapide de la lane sous cet arbre. La trace `TimeoutExpired` en fin de `scheduler-sk-agent.out` date du 14/12 21:47Z (arbre `04778b19`) : ce n'est pas un fait du jour.

## 19/12 11:5xZ → 13:5xZ — hors cycle (révision de #32924 sous H.1, SW-02 publiée), cycle 13:31Z, c0381

**#32927 / grain #32924, voie 1 du critère H.1 (vraie JVM)** :
1. Charge d'opérateur `ops-20261219.json` : 14 cellules, sha `3c8f3ca0…`. Le jumeau Rust démarre la vraie JVM par `j4rs` `=0.25.3`, avec Zulu 17 et les 42 jars de Tweety 1.30, et interroge `PlParser`, `PlBeliefSet` et `SimplePlReasoner`. Les cellules 5, 7, 9 et 12 rendent la même sortie que le jumeau Python (4/4), sans stderr. Essai négatif, sans JDK ni jars : `ERREUR: JAVA_HOME non defini et JDK portable non trouve.`, `JVM operationnelle : False`, la cellule 9 panique sur stderr, et aucun verdict n'est simulé.
2. Ligne de file : retrait à 12:21:10Z (`withdrawn`), puis ré-ajout à 12:21:59Z (`requeued`). La ligne porte `revise_from`, `operator_cells`, `revise_rounds 0` et `max_stage 5`.
3. **Piège de la trace écrasée** : chaque run écrit `out_dir/issue-N.json`. Le premier run, différé, a remplacé la trace d'origine par son talon (l'original est gardé sous `issue-32924.pre-revise-20261219T122312Z.json`). Une reprise aurait donc lu un talon sans PR. Correctif : copie stable `issue-32924.oprev-20261219.json` (`cp -p`, sha256 `4a22ed08…`) et `revise_from` repointé sur place à 12:25:30Z ; le scheduler a rechargé sans retrait (digest `2dbddf866077`). **Règle : `revise_from` vise une copie stable, jamais `issue-N.json`.**
4. Deux reports `refused-revise-no-reservation:deferred-by-github-rate-limit`, à 12:23:31Z (reset 12:53:46Z) puis à 12:55:17Z (reset 13:54:47Z) : 3 tentatives sur 6. Cause : le garde de claim de CoursIA (`check_lane_claim.py`) passe par GraphQL pour `gh repo view` et pour ses jambes PR ouvertes et IMPLICIT. Or le seau GraphQL de l'utilisateur est épuisé (`graphql_rate_limit`) pendant que `gh api rate_limit` annonce 2818/5000 ; ces jambes n'ont pas de repli REST. Le report est le bon comportement du pilote. Le défaut est à porter au propriétaire du garde (CoursIA).
5. Branche locale = tête de PR `2707ac31` (vérifié 12:2xZ). Le README de la PR est en conflit avec `main`. La résolution est prête (`readme_resolved.md` : la ligne 00 de la PR, les lignes 01/09 de `main`) et s'appliquera après la poussée de la révision.

**SW-02-RDFBasics** (station 4, lot #32845), publiée sous **CoursIA#33025** :
- Kit : famille `SemanticWeb` ajoutée (`build.py`, `feeder_lines.py`, `lots.txt`, `reason.json` ; sauvegardes `*.pre-sw02`). Corps de spec 62 894 caractères, sous la garde de 64 000 ; pièce jointe 38 768.
- VERIFY : le comparateur générique octet à octet donnait 10/15. Avec un comparateur propre à la clé (`cmp02_SW-02-RDFBasics.py`, dans la copie du producteur uniquement), on obtient 15/15 : 10 cellules strictes, 1 écart déclaré (cellule 10, une étiquette uuid → `b1`), et 4 invariants (cellules 7, 15, 18, 33 : en-têtes exacts et multiensemble de lignes ; Turtle et queue SPARQL exacts). Oracle 4/4 graines (27 contrôles), 0 stderr. Les écarts sont déclarés en `## Tolerances`, comme le précédent SL-02.
- Ligne de file ajoutée à 13:27:41Z, après validation par `load_queue` sur copie (sauvegarde `queue.before-33025-add.jsonl`, 105 lignes) ; `timeout 4500`. Plafond de la station : 1 spec ouverte non livrée sur 2.

**Cycle 13:31Z** :
- Prod : health 200 (5,6 ms), RC 0, `StartedAt` 2026-12-17T08:20:32Z, 0 OOM sur 5000 lignes. GPU 23 876 / 22 926 / 5 216 MiB. Watchdog v6.3 : 4000/4000 `OK`. Préfixe 91,42 % ; 11 préemptions (stables) ; KV 33,8 %, 6 en cours, 0 en attente.
- Hôte : commit 283,4 / 383,5 Go = 73,9 % ; C: 9,4 % libre ; D: 123,1 Go libres ; G: écrit OK. Watchdog hôte : UP, résultat 0. nbaudit : `ok:true`. Élagueur : âge 6 min, cap 0.
- Condensation : RSM servi `323938f0da` ≠ `main` `88793dbcb3` (écart pour le propriétaire). Gardien de taille : 15 déclencheurs / 21 auto-condensés / 11 non convergés.
- Organe des escalades : exit 2 — 49 échéances dépassées (dont 9 sur défaut connu de l'hôte), 13 en attente, 1 253 réparées. 103/103 tableaux, 351 archives, 247 s.
- Sécurité, Q99 : nouvelle adresse **`92.184.113.200`**, deux 200 à 11:35:43Z et 11:36:32Z. Même empreinte de clé `be312daf7c1c`, même agent `OpenAI/JS 4.104.0`, même modèle `qwen3.6-35b-a3b`, corps de 7 à 12 Ko. Cadence ≈ 5 h, deux appels à ~45 s d'intervalle (`.95` à 00:18Z/01:12Z, `.116` à 06:35Z/06:36Z, `.200` à 11:35Z/11:36Z).
- Veille Qwen4 : 2 WAKE à la passe nominale, aucun AWQ ni W4A16, donc pas de banc. `hf-quants-base` : +`Xylolabs/Qwen4-35B-A3B-Basalt` (sans config). `hf-quants-swift` : 2 EXL3 et un Sushi-STQ 6 bpw de 69,9 Go. Ligne de base réécrite : 6 touches FROZEN sur 3 artefacts. La seule touche hors des WAKE déjà qualifiés est `hf-finetunes-base` : +`Barn2974/Qwen4-35B-A3B-Uncensored`, finetune abliterated non quantifié (33 tranches safetensors), donc pas de déclencheur. Passe de contrôle : 30 SAME, exit 0. Muse Glimmer : 6 SAME.
- Tapis : scheduler `harness-4de92e41`, `held gate-yellow`. Grains : failed 64, done 39, withdrawn 2, deferred 1 (#32924), pending 1 (#33025).

**c0381 (coordinateur, 13:03Z)** : #32555, #32558 et #32571 sont approuvées mais bloquées. Mesure de la lane :
- #32558 et #32571 : la seule garde rouge de la fast lane est `check-nav-chain` (93/94 vertes). Elle signale `orphan_entry` sur `GameTheory-02e-…-Rust` et `GameTheory-13h-…-Rust`, absents de nos PR : ce sont les orphelins de `main`, imputés à toute PR qui touche `GameTheory/README.md`. Le correctif est CoursIA#32855 (po-2026, CI verte, aucune revue, 120 commits de retard).
- #32555 : les trois jambes `Scripts Tests (CPU)` ont tous leurs tests verts. Elles échouent sur l'organe d'angle mort #31204 (volet b), `NOUVEAU : scripts/tests/test_check_double_use_biochem.py -> docs/genai/securite-double-usage-inventaire.md`, test venu de `540ec567` (#26945).
- Suite : un rafraîchissement par fusion de `main` des trois branches dès que #32855 sera fusionnée. Un observateur unique suit #32855, à 5 min d'intervalle et borné.

**Harnais** : ms#2281 fusionnée (`88793dbc`, 11:54:56Z ; ms#2280 close). po-2028 a été prévenue du SHA ; le redéploiement est son geste. Sur ms#2118 (fenêtre du réviseur), la décision est (a), partage de la fenêtre entre les sorties d'une cellule, et la lane la prend (commentaire 7868165667).

## 19/12 13:5xZ → 15:4xZ — hors cycle (ms#2283, ms#2284, garde de claim, révision #32924 livrée, conflit README de #32927), cycle 15:31Z

**Harnais, deux PR ouvertes sur `main` (`88793dbc`), relecture demandée au coordinateur** :
- **ms#2283** (ms#2118), tête `7eebcdaf`. La fenêtre de révision est partagée entre les sorties d'une cellule :
  - `_output_texts` donne le texte de chaque sortie, et la jointure reste identique à l'octet ;
  - `_shared_window` répartit la fenêtre par remplissage ; chaque coupe est marquée `(k/n)` ;
  - au-delà de 10 sorties, seules les 5 premières et les 5 dernières sont montrées, et le milieu est déclaré.
  - Tests : le témoin de `test_nb_coder_json_display.py` est inversé, et `test_nb_coder_revision_window.py` est nouveau (8 tests). Suite complète : 1 échec / 2305 réussis / 3 erreurs, soit les 4 artefacts connus du siège.
- **ms#2284** (ms#2279), tête `f470752c`. Pour un carnet Rust, chaque tranche de construction reçoit deux choses : la règle evcxr (les définitions persistent d'une cellule à l'autre) et l'inventaire des items et méthodes déjà définis (`rust_inventory`, au plus 150 lignes, coupe déclarée). Le run record gagne `rust_redeclaration`.
  - Tests : 15 nouveaux. Un mutant (règle retirée) fait échouer 2 tests ; le pilote a été restauré par `cp` et vérifié par `cmp`. Suite complète : 1 / 2312 / 3, soit les artefacts connus.
  - Mesure sur 5 carnets livrés (lignes déjà vues, items redéclarés) :

    | PR | lignes déjà vues | items redéclarés |
    |---|---|---|
    | 32875 | 73,4 % | 89 |
    | 32892 | 65,3 % | 30 |
    | 32923 | 83,3 % | 73 |
    | 32966 | 74,3 % | 79 |
    | 32990 | 55,9 % | 66 |

**Garde de claim CoursIA (le mur GraphQL)** : dans `check_lane_claim.py` (`fae2434d5da`), seule la jambe ISSUE a un repli REST. Les jambes PR-open et IMPLICIT passent par `gh repo view` puis `_gh_graphql`, si bien que poser `GH_REPO` ne fait que déplacer l'échec. Le constat a été envoyé à CoursIA avec les options (a) repli REST, (b) statu quo, (c) autre ; la lane recommande (a).

**#32924 → #32927, révision opérateur livrée** :
- Verdict `pr-created` à 14:36:37Z, tentative 4, 2465 s. Le vérificateur `critic` a rendu `approve` ; les 15 gates sont vertes, `rust-conformance` comprise.
- Tête de PR `2707ac31` → `0c902949`. La branche locale avait été avancée sur la tête vivante avant le lancement, et aucun refus `local-branch-mismatch` n'est apparu.
- Carnet : la vraie JVM tourne (Zulu 17, 42 JAR), le vrai `SimplePlReasoner` est appelé (`wet` True, `!wet` False). Les cellules 5, 7, 9 et 12 sont identiques au Python, sans stderr. La version de rustc et le nombre de JAR sont mesurés ; la version j4rs recopie l'épingle, et la cellule le déclare.
- **Conflit README** : les changements étaient adjacents (ligne 56 dans la PR, lignes 57 et 65 dans `main`). Résolution :
  1. clone nu partagé `.tmp/c32927/cx.git`, puis `merge-tree --write-tree` ;
  2. blob README remplacé (README de `main`, ligne 00 avec le lien Rust et la phrase j4rs), index temporaire, `commit-tree` à deux parents ;
  3. fusion `514d0215`, poussée en avance rapide, sans force. Par rapport à `main`, l'arbre ne touche que les 5 fichiers de la PR.
- La PR passe de `dirty` à `blocked`. L'addendum H.1 est dans le corps, avec le commentaire 7869021341 et le message coordinateur `ai01-vllm-32927-h1-voie1-20261219T1445Z`.
- La ref locale de D:/CoursIA reste sur `0c902949`, ancêtre de la nouvelle tête ; elle sera avancée avant toute nouvelle révision.

**Cycle 15:31Z** :
- **Prod** : health 200 (3,1 ms), RC 0, `StartedAt` 2026-12-17T08:20:32Z, 0 OOM sur 5000 lignes. GPU 23 760 / 22 926 / 5 173 MiB. Watchdog v6.3 (lu dans `Config.Cmd` du sidecar) : 4000/4000 `OK`. Préfixe 91,25 % ; 11 préemptions (stables) ; KV 27,6 %, 3 en cours, 0 en attente. `/dev/shm` 278 Mo.
- **Hôte** : commit 270,1 / 383,5 Go = 70,4 % ; C: 342 Go libres (91 % utilisé) ; D: 124 Go libres ; G: écrit OK. Watchdog hôte : UP, résultat 0. nbaudit : `ok:true`, 0 échec.
- **Condensation** : RSM servi `323938f0da` ≠ `main` `88793dbcb3` (écart à qualifier par le propriétaire). Gardien de taille : 18 déclencheurs, 25 auto-condensés, 14 non convergés, 1 échec de la tentative 1 ; 82 succès du repli cloud.
- **Organe des escalades** : exit 2 — 49 échéances dépassées (dont 9 sur défaut connu de l'hôte), 13 en attente, 1 253 réparées ; 103/103 tableaux, 332 archives, 91 s. Pour la lane : la seule ouverte est Q105 (papermill, posée 18/12 18:18Z), déjà sonnée aujourd'hui à 04:22Z.
- **Q105, papermill** : 2 serveurs `papermill_mcp` tournent. L'un a été lancé à 10:56Z par une autre fenêtre VS Code. L'autre (15:18Z) est un enfant du pilote nb_coder de #33025 : c'est le service d'exécution du tapis, pas un outil de session. `check-deny-fallback.py --workspace d:/vllm` rend exit 1, `[UNMEASURED]`, parce qu'il ne peut pas parcourir `llmcompressor_env\lib64` (WinError 1920). C'est un défaut de l'instrument, à signaler au propriétaire.
- **Sécurité** : aucune nouvelle IP avec des 200. Q99 : aucune requête du bloc `92.184.113.x` depuis 11:36:32Z. `34.6.216.37` : une seule requête, 401 sur `/v1/.env` (un scanner, la porte tient). `108.165.33.236` : 70 refus.
- **Veille Qwen4** : 2 WAKE, qualifiés. `hf-quants-base` : `capalmer1013/Qwen4-35B-A3B-oQ3e-mtp` (3 bits, groupe 64, 30,9 Go, sans étiquette vllm) ; `SkyIsNotGreen/scion-qwen4-ternary-native` et `huggingfaceglass/chitose-Qwen4-35B-A3B-JA` sans config lisible (404). `hf-finetunes-base` : `sss22213/Qwen4-35B-A3B-Heretic-NoRefusal-Balance`, non quantifié (113,7 Go). Aucun AWQ ni W4A16, donc pas de banc.
  - Ligne de base réécrite : 4 touches FROZEN sur les 2 artefacts déjà qualifiés. Passe de contrôle : exit 0.
  - Muse Glimmer : 6 SAME (`vllm-75696` toujours ouverte).
- **Tapis** : scheduler `harness-4de92e41`, `held gate-yellow`. Grains : failed 64, done 40, withdrawn 2, running 1 (#33025, SW-02 : cellule 42 exécutée à 15:34Z, ronds r0/r1). File de 105 lignes. Le gardien rend `0x800710E0`, ce qui veut dire qu'il tient l'instance.

## 19/12 15:4xZ → 17:5xZ — #32927 fusionnée, cycle 17:31Z, visites c0382, reprise `verify_from` de #33025, cellules opérateur de #32644

**#32927 fusionnée à 17:18:55Z** par le coordinateur. La réserve H.1 avait été levée par un `[OVERRIDE]` vers 15:5xZ. C'est la voie 1 de H.1 (vraie JVM par `j4rs`), livrée par une révision opérateur du grain #32924.

**#33025 (SW-02) : panne du critique, reprise par `verify_from`** :
- Le grain est en échec depuis 16:48:53Z (`verify-error`, 2 tentatives).
- La première vérification (16:03Z, `glm-5.3-critic` servi par `glm-5.4`) a rejeté le carnet. Deux majeures sur la cellule 33 : prédicats Turtle perdus, JSON-LD invalide. La révision r2 les a corrigées : `nb_33025_built.ipynb` (16:33Z) contient les fragments `foaf:member ex:AliceMartin,` / `ex:BobDupont ;`, `"@type"` et `_:b`.
- La revérification a échoué sur `Error code: 529`, un critique surchargé, pas un verdict. Les 15 portes sont vertes, `rust-conformance` comprise.
- Des mineures restent ouvertes : les cellules 22, 43 et 44 parlent encore de rdflib, les cellules 43 et 44 de dotNetRDF, et la cellule 44 donne EPIC #26534 au lieu de #26510.
- Ligne de file installée à 17:34:37Z :
  - `verify_from` pointe sur une copie stable, `issue-33025.vfrom-20261219T1750Z.json` (sha256 `572b3e96762f6181`, identique à `issue-33025.json`). Le nom n'est qu'une étiquette : la copie date de 17:34Z.
  - `retry 1`. `source_nb` et `meta_from` sont retirés.
  - Validée par le `load_queue` de production sur une copie (105 items, hachage `5f356d6916d5`), installée après un `cmp` avec la sauvegarde `.tmp/cyc1731/queue.before-33025vfrom.jsonl`.
- La reprise restaurera le worktree, qui a été supprimé.

**Visites c0382 (17:42Z, REST, identité vérifiée)** :
- #33025 : `[CLAIMED]` + état (commentaire 7871701222).
- #32644 : `[CLAIMED]` + plan (commentaire 7871701666, corrigé à 17:42:47Z). La cellule 34 sera recopiée du prototype Leduc de po-2027 ; cibles : 936 infosets, `0.1178` à 100 itérations, `0.0261` à 1000. La majeure maintenue (round 2) est un solveur factice : exploitabilité constante à 0,0, 39 infosets, signe du fold faux.
- #32561 : `[DIAG]` (7871701935). Déjà servie par la PR #32705 (po-2026:CoursIA, fusionnée le 18/12 à 22:30:42Z) ; fermeture proposée, aucun grain lancé.
- #32979 : `[DIAG]` (7871702211). Bloquée par la PR ouverte #32023 (po-2023:CoursIA-2) : le fichier est encore à son ancien chemin. Correctif d'une ligne prêt (`9/20, 17/20 et 8/20` → `14/20, 17/20 et 14/20`), à appliquer au nouveau chemin après la fusion.
- Notre grain #32656 a échoué le 18/12 à 01:53Z (`gates-failed:rust-conformance`). Il n'est pas réservé et vllm ne le relancera pas ; il est laissé à po-2028:claudish (message au coordinateur).
- #33025 doit sortir de la liste de po-2028:claudish (message direct).

**PR rafraîchies (update-branch), puis CI paginée** :
- Têtes : #32555 `88fd16c5`, #32558 `90cd3ea1`, #32571 `f2964d53`, #32780 `2214abdc`, #32833 `4bb3ca25` puis `06decbb9`.
- Les rouges restants viennent tous du shard (1) de `Scripts Tests (CPU)` et sont instables :
  - #32555 : processus tué (`-9`) ;
  - #32571 : `test_http_gateway` « Gateway indisponible », 1 échec sur 11 325 ;
  - #32780 : watchdog XDIST (worker gw1 mort, signature #16288).
- #32558 n'a que l'avis Naming.
- Les 3 jobs ont été relancés à 17:38:08Z (201) ; tentative 2 en cours à 17:5xZ, shards (2) et (3) verts.
- #32833 n'avait aucun workflow run sur `4bb3ca25` (label `pr-gate-missing`, cause non établie). Après un second update-branch, `06decbb9` porte 35 runs.

**Cellules opérateur de #32644** : un sous-agent prépare `operator-cells-issue-32644-op20261219.json` à partir du prototype, avec une vérification par `cargo`. La sortie sera revérifiée par la lane avant de toucher la ligne 84 (`revise_from` = copie stable, `revise_rounds 0`).

**Cycle 17:31Z** :
- **Prod** (17:32:15Z) :
  - `/health` 200 en 4,0 ms ; RC=0 ; `StartedAt` 2026-12-17T08:20:32Z ; 0 OOM sur 5000 lignes.
  - GPU 23 689 / 22 926 / 5 217 MiB ; 3 conteneurs Up ; `/dev/shm` 278 Mo.
  - Watchdog v6.3 : 4000/4000 `OK`.
  - Préfixe 91,24 % ; 11 préemptions (stables) ; KV 21,0 % ; 1 requête en cours, 0 en attente.
  - Élagueur : âge 5 min, tier 0, cap 0, invité 90,4 Go libres, C: 9,2 % libre.
- **Hôte** :
  - Commit 275,9 / 383,5 Go = 71,9 % ; C: 342 Go libres ; D: 122 Go libres ; G: 325 Go libres, écriture OK.
  - Watchdog hôte UP, résultat 0, aucune alerte en attente.
  - Gardien du tapis : `0x800710E0` (il tient l'instance).
  - nbaudit 17:27:45Z : `ok:true`, 0 échec, 1 publié.
- **Condensation** :
  - RSM servi `323938f0` ≠ `main` `88793dbc` (écart au propriétaire).
  - Gardien de taille : 20 déclencheurs, 26 auto-condensés, 15 non convergés, 1 échec de la tentative 1 ; 93 replis cloud.
  - Les ERROR sont des baux `WsRefresh` tenus par un autre processus (périmètre RSM).
- **Organe des escalades** : exit 2 ; 49 dépassées (dont 8 sur un défaut connu de l'hôte), 13 en attente, 1 254 réparées ; 103/103 tableaux, 329 archives, 132 s. Côté lane, seule Q105 est dépassée, déjà sonnée aujourd'hui.
- **Sécurité** : aucune nouvelle IP. `108.165.33.236` : 20 requêtes, toutes refusées. Le site en épingle (`<ip 7018c3484a5d>`) a 1 requête en 200.
- **Veille Qwen4** : 2 WAKE, qualifiés.
  - `hf-quants-base` : `Le-Labs/Qwen4-35B-A3B-Uncensored-FP8` (fp8, 60,2 Go, ne tient pas sur 2 × 24 Go).
  - `hf-finetunes-base` : `TheAiCollectiveART/…-Anywhere` et `MOXY2027/…-Anywhere` (config 404).
  - Passes par nom : le plus récent des AWQ, `Mohammed-nabulsi/Qwen4-35B-A3B-AWQ-W4A16-Looped-Stage0`, est un checkpoint qlora pytorch sans `config.json`, non servable. Aucun AWQ ni W4A16 propre, donc pas de banc.
  - Ligne de base réécrite : 4 touches FROZEN, toutes sur ces 3 dépôts (les `newest` figés sont leurs `createdAt`, 16:18:56Z et 17:33:00Z). Passe de contrôle : 30 SAME, exit 0.
  - Muse Glimmer : 6 SAME.
- **Tapis** :
  - Scheduler `harness-4de92e41` ; porte jaune, `held`, 0 en attente / 0 actif.
  - Grains : failed 65, done 40, withdrawn 2, running 0.
  - File de 105 lignes (#33025 en reprise `verify_from`).
- **Reste à faire** : le grain du kit `:dep` + SW-04-SPARQL (le coordinateur demande de la prendre maintenant), puis SL-01 (deux grains, ou une PR qui motive une garde plus haute).

## 19/12 17:5xZ → 21:0xZ — 5ᵉ WEDGE, `harness-9060ec5f`, trois livraisons (#33054, #33055, #33056), kit `:dep` (ms#2288), cycle 19:31Z

**5ᵉ WEDGE, relancé par le watchdog v6.3** :
- Chronologie : `WEDGE health=200 decode=000 (fail 1/2)` à 18:03:59Z, `RESTARTING` à 18:05:59Z (compteurs figés, p=1680291998 g=45206666). Côté moteur, `shm_broadcast … 60 seconds` à 18:04:50, 18:05:50 et 18:06:50Z, puis `Application startup complete` à 18:10:43Z. Environ 7 min d'indisponibilité.
- Nouveau `StartedAt` : 2026-12-19T18:07:35Z, RC=0.
- **Fait nouveau pour Q104** : la télémétrie par GPU (`wedge_telemetry.jsonl`, PR #874) rend GPU 0 entre 23 678 et 23 688 MiB, et GPU 1 à 22 926, de 17:58Z jusqu'au blocage. C'est sous le seuil proposé de 24 100 et bien en dessous des 24 024-24 041 du 14/12. Une seule requête tournait, KV 17,9 %. Le débit de génération est passé de 99 à 15 tok/s vers 18:04:40Z, puis à 0.
- Le lien VRAM ↔ blocage n'est donc pas établi, et ce blocage-ci n'en montre aucun signe.

**Scheduler sur `harness-9060ec5f` depuis 20:11:46Z** (= `4de92e41` + ms#2286, libellé de nav jumeau sans flèches).

**Livraisons du tapis** :

| PR | Grain | Créée | Tête |
|---|---|---|---|
| CoursIA#33054 | #33025 SW-02-RDFBasics-Rust (reprise `verify_from`) | 20:33:19Z | `64c824df` |
| CoursIA#33055 | #33041 SW-04-SPARQL-Rust (premier `:dep`, oxigraph `=0.5.14`) | 20:37:45Z | `5fc00930` |
| CoursIA#33056 | #32644 GameTheory-13-ImperfectInfo-CFR-Rust (cellules opérateur, retry 6) | 20:41:04Z | `347eafed` |

- #33056 porte les cibles du prototype Leduc : `936`, `0.1178` et `0.0261`, mesurés dans le carnet de la tête.
- Ni #33054 ni #33055 n'ajoutent la clé `rust:` à l'entrée de famille ; c'est le trou du générateur suivi par **ms#2289** (« Rust deliveries never declare the rust: side of the twin pair nor its C# gaps »).
- Le geste #32780 (tête `73203cff`, commentaire 7874291320) a été proposé au coordinateur pour les deux PR : `rust:` + lignes d'écart C# nominatives + sceau Rust `--audit-kind manual`. Sans réponse au cycle suivant, la lane l'applique (option a).

**ms#2288 (kit `:dep`, `nb_coder_dep_page.py`)** :
- 119 tests ; passage réel sur SW-04 : 23/23 identiques sur 20 exécutions.
- Commit `469f4975` : `test_nb_coder_dep_page.py` ajouté à la sélection pytest de `ci.yml`. Les gardes `test_ci_selection.py` et `test_harness_portable.py` en ont besoin : 22 passés en local.
- Suite complète : 1 échec / 2416 passés / 5 ignorés / 3 erreurs, les mêmes non-verts que la base.

**Production lancée (sous-agents)** :
- Pages SW-06-RDFS et SW-15 du kit station 4 (pages `:dep`). SW-05, SW-07, SW-09 et SW-16 sont écartées : réseau, HermiT en sous-processus, 39,6 K de sorties plus un contexte JSON-LD distant, binaire externe.
- Correctifs de revue de ms#2283 et ms#2284.
- Checkpoint envoyé à po-2028:claudish à 20:39Z pour mutualiser le travail sk-agent (demande user 20:20Z), questions Q1-Q6 en attente.

**CI des PR CoursIA** (paginée) :
- #32780 et #32833 : seul l'avis « Naming canon advisory (#31801, non-blocking) » est rouge.
- #32925 : `Scripts Tests (CPU) (1)` en échec sur `test_inventory_human_output_origin_main` (sous-processus tué, `-9` ; 11 588 passés), d'où le `PR gate` rouge. Les deux runs ont été relancés à 20:5xZ (201).

**Cycle 19:31Z** (relevés 20:5xZ) :
- **Prod** :
  - `/health` 200 en 10 ms ; RC=0 ; `StartedAt` 18:07:35Z ; 0 OOM sur 5000 lignes.
  - GPU 23 678 / 22 926 / 5 163 MiB ; 3 conteneurs Up ; `/dev/shm` 212 Mo.
  - Watchdog v6.3 : 3996/4000 `OK` (les 4 autres sont le WEDGE).
  - Préfixe 93,65 % depuis le boot de 18:07Z ; 0 préemption ; KV 41,3 % ; 3 en cours, 0 en attente.
- **Hôte** : commit 276,8 / 383,5 Go = 72,2 % ; C: 342 Go, D: 118 Go, G: 325 Go libres ; écriture G: OK.
- **nbaudit** 20:15:34Z : `ok:true`, 0 échec, 1 publié.
- **Condensation** :
  - RSM servi `6502f919` ≠ `main` `1461aa63` (écart au propriétaire).
  - Gardien de taille : 25 déclencheurs, 30 auto-condensés, 18 non convergés, 1 échec de la tentative 1 ; 115 replis cloud ; 17 processus.
- **Organe** : exit 2 ; 55 dépassées (dont 8 sur un défaut connu de l'hôte), 9 en attente, 1 260 réparées ; 103/103 tableaux, 329 archives, 116 s. Côté lane, seule Q105 est dépassée, déjà sonnée aujourd'hui.
- **Sécurité** : aucune nouvelle IP en 200. `108.165.33.236` : 69 requêtes, toutes refusées. `31.59.107.14` et `31.59.107.17` : 3 requêtes, toutes refusées. Le site en épingle a 1 requête en 200.
- **Veille Qwen4** :
  - Deux écritures de ligne de base. La passe de contrôle après la première a réveillé `hf-quants-base-awq` : l'index de recherche du Hub sert des ids quelques minutes après le listing.
  - Tous les FROZEN sont qualifiés, aucun déclencheur. Le seul id nouveau de la seconde écriture est `ldd19/Qwen4-35B-A3B-AWQ-W4A16-FP8PLE` (45,4 Go, compressed-tensors int4 g128, base Qwen4 et non Swift, aucun gain sur QAT-HAWQ).
  - Autres ids qualifiés : bradharrison W8A8 (52/62 Go, AMD gfx906) ; yss-tazawa (GGUF seul) ; JoaoZaokk NVFP4 (43 Go, sm120) ; Estirius oQ4e (35,2 Go, hors vLLM) ; davetha B70 (déjà qualifié le 16/12, 43,8 Go).
  - Passe de contrôle finale : 30 SAME, exit 0.
- **Tapis** : grains failed 63, done 43, withdrawn 2, running 0 ; file de 106 lignes.

**Leçons** :
- `--write-baseline` peut manquer des ids que l'index du Hub sert quelques minutes plus tard : qualifier le réveil de la passe de contrôle, puis réécrire. Ne jamais réécrire sans qualifier.
- La ligne `FROZEN` imprime l'ensemble complet, pas le delta : calculer le delta d'ids contre la ligne de base de `HEAD`.
- Un nouveau module de test du harnais doit entrer dans la ligne pytest de `ci.yml` (ms#2288), sinon les gardes de sélection échouent.
- La voie `:dep` est prouvée par une livraison (#33055) : les pages SW qui exigent des crates RDF sont débloquées, une par une, par le kit station 4.

## 19/12 21:3xZ — cycle 21:31Z : deux fusions, vivier mesuré (451 pages), tri station 4 lancé

**Cycle 21:31Z** (relevés 21:32-21:42Z) :
- **Prod** :
  - `/health` 200 en 3,5 ms ; RC=0 ; `StartedAt` 18:07:35Z inchangé ; 0 OOM sur 5000 lignes.
  - GPU 23 676 / 22 926 / 5 163 MiB ; 3 conteneurs Up ; `/dev/shm` 212 Mo.
  - Watchdog v6.3 (lu dans le `Config.Cmd` du sidecar) : 3996/4000 `OK`, aucun nouveau WEDGE.
  - Préfixe 93,80 % (84,00 M / 89,55 M) ; 0 préemption ; KV 48,1 % ; 3 en cours, 0 en attente.
- **Hôte** : commit 266,8 / 383,5 Go = 69,6 % ; C: 342 Go, D: 118 Go, G: 325 Go libres ; écriture G: OK ; élagueur 9 min, `cap 0` (C: sous sa réserve, attendu).
- **Watchdog hôte** : `UP`, `LastTaskResult 0`, aucune alerte non livrée.
- **nbaudit** 21:12:39Z : `ok:true`, 0 échec, 0 planifié, 6 en avance.
- **Condensation** : RSM servi `6502f919` ≠ `main` `1461aa63` (inchangé, écart au propriétaire). Gardien de taille : 26 déclencheurs, 32 auto-condensés, 19 non convergés, 1 échec de la tentative 1 ; 119 replis cloud ; 17 processus.
- **Organe** : 55 dépassées (dont 8 sur un défaut connu de l'hôte), 8 en attente, 1 262 réparées ; 103/103 tableaux, 324 archives, 112 s. Rien de neuf côté lane.
- **Sécurité** : inchangée. `108.165.33.236` : 69 requêtes refusées ; `31.59.107.14/.17` : 3 refusées ; épingle `<ip 7018c3484a5d>` : 1 en 200.
- **Veille** :
  - Qwen4 : 29 SAME + 1 WAKE `hf-quants-base`. Delta : **une sortie seule**, `thundron/Qwen4-35B-A3B-Megazord-Nano-EXL3` (format EXL3, non servi par vLLM), aucune entrée. Décision : aucune action. Ligne de base réécrite (le FROZEN ne porte que cette sortie et les horodatages `measured`).
  - Passe de contrôle : 2 WAKE de fenêtre. `hf-quants-base` : sortie de `Shockem/Qwen4-35b-A3B-Coder-NVFP4-Basalt` (NVFP4). `hf-finetunes-base` : retour de `WarCollarIndustries/Qwen4-35B-A3B-Chiseled` (finetune déjà vu, sorti à 20:14Z selon po-2026) et sortie de `JoemamaAI/Qwen4-35B-A3B-Uncensored-Genesis-BF16-Safetensors`. Aucun AWQ/W4A16 : aucune action. Seconde écriture (FROZEN = ces deux deltas), passe de contrôle finale **30 SAME, exit 0**.
  - Muse Glimmer : 6 SAME (`vllm-75696` toujours ouverte).
- **Tapis** : `harness-9060ec5f`, 2 interpréteurs ; grains failed 63, done 43, withdrawn 2 ; file 106 ; `held gate-yellow` (pending 0, active 0) ; feeder `PENDING-EMPTY`.

**PR CoursIA** :
- Fusionnées depuis le cycle 19:31Z : **#32977** (Planners-03, 19:18:46Z) et **#32990** (SL-02, 20:36:26Z).
- #33054, #33055, #33056 : aucune revue humaine ; bots : validation des carnets PASS, golden set 9/9.
  - #33054 : `Scripts Tests (CPU) (1)` tué par le chien de garde XDIST (worker `gw0` mort, signature #16288) → relance des jobs en échec (201, 21:36Z).
  - #33055 et #32780 : `PR gate` = `DWELL` (minuteur, écoulé à 23:07Z), rien à corriger.
  - #33056 : `Always-on guards` rouge par la porte rapide, dont le pré-contrôle « Output-failure ratchet » échoue sur son **auto-test** (`#14513 replay: metadata.path not seen in base ([])`), pas sur le carnet. Le même pré-contrôle est vert sur #33054/#33055 ; le détecteur n'a pas changé sur `main` depuis le 17/12 (#32609). Hypothèse (supposée) : lecture paresseuse d'un blob historique ratée dans le clone `blob:none`. Relance (201, 21:36Z).
  - #32925 : `PR gate` `STARVED` (shard CPU en file, sans runner), re-convergé par le balayage.

**Vivier** :
- `nb_coder_reserve.py` (21:38Z) : `pool_a` = [29181] (contestée, jamais) ; `pool_b` 46 plis. Les 9 « plis » de #32250 et #32251 sont des critères d'acceptation de tâches de coordination, pas des carnets : rien à nourrir.
- `rust_tapis.py` de CoursIA (`main`, exécuté en lecture seule : copie extraite par `git archive`, cache redirigé hors de `D:/CoursIA`) : **451 pages à porter, dont 419 « à spécifier »** (27 portées sans claim, 3 amorcées, 2 en portage). Station 4 : 62 à spécifier — Tweety 18, Z3 16, Planners 9, SL 8, SW 7, SC 2, SymPy 1, Argumentation 1. Le goulot est la production de specs, pas le gisement.
- Tri de portabilité des 47 pages station 4 avec jumeau Python (SL, Planners, Z3, SC, SymPy, Tweety) lancé en sous-agent (sonnet) : `D:/vllm/.tmp/cyc1931/st4b/TRIAGE_ST4B.md`. Le tri du 18/12 ne couvrait que les pages Argumentation (4a). La voie j4rs + Tweety est prouvée par #32927 (fusionnée).

**Leçons** :
- `rust_tapis.py` écrit son cache sous `<repo>/.tmp/` : pour le lancer sans écrire dans `D:/CoursIA`, l'importer depuis une copie extraite et remplacer `_cache_path` (script `.tmp/cyc1931/run_tapis.py`). Il dépend de `scripts/check_lane_claim.py` → `grain_tag.py` : extraire tout `scripts/`.
- Un `PR gate` rouge se lit dans le résumé de son check-run : `DWELL` = minuteur, `STARVED` = pas de runner, `FAIL -- failing checks: X` = lire le journal de X, puis distinguer l'organe de la PR.
- Les clés de fenêtre `hf-*-base` (liste `lastModified` bornée) oscillent d'une minute à l'autre : des ids anciens y entrent et en sortent sans être neufs. Ne qualifier que les **entrées**, et ne pas réécrire plus de deux fois par cycle.

## 19/12 21:3xZ → 20/12 00:3xZ — cycle 23:31Z : SW-06 publiée (#33070) et lancée, SW-15 publiée (#33073), #32555 rafraîchie, ms#2284/#2287 poussées, D: sous 12 %

**Cycle 23:31Z** (relevés 23:32-00:3xZ) :
- **Prod** :
  - `/health` 200 en 3,3 ms ; RC=0 ; `StartedAt` 18:07:35Z inchangé ; 0 OOM.
  - GPU 23 576 / 22 926 / 5 217 MiB ; 3 conteneurs Up ; watchdog v6.3 : 3996/4000 `OK`, dernier WEDGE 18:03:59Z.
  - Préfixe 94,53 % ; 0 préemption ; KV 45,4 %.
- **Hôte** : commit 70,2 % ; disques OK au relevé ; nbaudit `ok:true` ; watchdog hôte `UP`. **D: est repassé sous 12 %** entre 23:51Z et 00:06Z (11,52 % à 23:58Z, 11,59 % à 00:27:22Z) — message Maintenance 00:15Z : la chute est attribuée à cette lane (3 worktrees CoursIA créés ce cycle = 5,56 Gio ; dossiers de vérification/build Rust ≈ 1,1 Gio sous `D:/vllm/.tmp`). **Retrait d'un worktree** (`cyc2331/w32555`, 1850 Mo ; preuves avant geste : `git status` vide, HEAD `272333e0` = tête de #32555 ouverte, 0 lien, 0 point d'analyse ; `worktree remove` sans `--force`) → **+1 926 983 680 o rendus** (115 937 984 512 → 117 864 968 192, 11,59 → 11,78 %, 00:27:22Z → 00:28:06Z) ; dossier vide resté « busy » (rmdir à réessayer). Les 2 autres worktrees (w33054, w33055) servent aux agents de scellement. Réponse à Maintenance (`msg-20261220T002822-teiyj2`) : plus aucun worktree sur D: tant que la porte est preserve-only.
- **Organe** : exit 2, 57 dépassées / 7 en attente / 1 263 réparées ; rien de neuf côté lane.
- **Condensation** : RSM servi `6502f919` ≠ `main` `1461aa63` (inchangé, écart au propriétaire).
- **Sécurité** : rien de neuf.
- **Veille** : Qwen4 — 28 SAME + 2 WAKE de fenêtre (`hf-quants-base`, `hf-finetunes-base`), aucun AWQ, aucune action, ligne de base réécrite une fois, passe de contrôle **30 SAME, exit 0**. Muse Glimmer : 6 SAME (`vllm-75696` ouverte).

**Tapis** : `harness-9060ec5f` ; état 00:28Z : failed 63 / done 43 / withdrawn 2 / **running 2** ; file **108** lignes (digest `48d1f5160cc9`). **#33070 (SW-06-RDFS) lancé 00:07:35Z** (pid 90008, retry 0) ; **#33073 (SW-15) lancé 00:25:45Z** (`queue-reloaded` puis `launched`, retry 0) ; `held gate-yellow` entre les deux. **Bilan des livraisons** : depuis le 18/12 04:38Z, **20 `done`, tous `pr-created`** — 11 au premier essai, 9 après retry/reprise (`retry` 1-6). **Tri des 63 échecs** (tous finis ≤ 18/12 04:37Z) : `pr-integration-red:twin-parity-changed` 16, `verify-reject` 9, `refused-claim-check-not-scoped` 9, `gates-failed:rust-conformance` 6, `refused-claim-held-by-another-lane` 6, `built-execution-failed` 3, `stage2-truncated` 2, `verify-error` 2, le reste 1 chacun. **Rien à sauver** : les 3 `refused-claim-check-not-scoped` (#32511, #32523, #32611) sont déjà servis (PRs / spec servie, ex. PR #32758).

**PR CoursIA** :
- **#32555 rafraîchie** (1ʳᵉ poussée jumelle du tour) : `main` fusionnée dans `88fd16c5` → **`272333e0`** ; conflit README résolu ; nav 0 NEW, parity OK, conformance OK, form OK ; commentaire 7877005002 ; worktree retiré ensuite (ci-dessus).
- **SW-06-RDFS** : squelette corrigé (blob C# recopié avec 2 caractères perdus : `70a2e701e920abeeb4f30c9b2d4c91cea640a6` → `70a2e701e920abeeb4f30c9b0b2d4c91cea640a6`, original `.producer` conservé ; tous les autres hashes vérifiés dans cx.git). Vérification de la lane depuis un dossier vierge : build à froid **43 s**, 0 avertissement ; `compare.py` **13/13 identiques**, stderr vide, stable 5 exécutions ; comparateur de la lane 13/13. **Publiée : CoursIA#33070** (corps 59 806 car. ; pièce jointe 7877180729 ; liste #32845 7877181172) ; ligne ajoutée à la file (107 lignes, digest `c2a023be7cea`) ; grain lancé 00:07:35Z.
- **SW-11c-GraphQuality** : vérifiée (build à froid 41 s, 0 avertissement ; 11/11 identiques ; comparateur par index 11/11 ; exit 0 ; stderr vide ; blobs `3f28584c` et `movies.csv` `e9084bda` vérifiés). **Hors lot #32845** (pas de jumeau C# ; le lot liste SW-04, 05, 06, 07, 09, 12, 15) → **tenue non publiée** ; question (a) accepter dans #32845 / (b) autre parent / (c) non posée au coordinateur. Cellule 20 fixée sur `Comedie` par constante (le tirage rdflib dépend de l'ordre de hachage). Fichiers restés dans `D:/vllm/.tmp/sw11c_ref/`.
- **SW-15-Coup-Argumentatif** (producteur achevé) : squelette 15 533 car. ; page `:dep` oxigraph `=0.5.14` **sans fichier de données** (graphes sur constantes ; aucun `std::fs` dans le noyau) ; blobs source `faa8f07c` et C# `03f9fc2c` vérifiés, aucun jumeau Rust sur `main`. Vérification de la lane depuis un dossier vierge (cible chaude) : build 20 s, 0 avertissement ; `compare.py --runs 5` : **9/9 identiques**, stderr vide ; comparateur de la lane 9/9. **Publiée : CoursIA#33073** (corps 62 185 car. ; pièce jointe 7877419303 ; liste #32845 7877419763) ; ligne ajoutée (108 lignes, digest `48d1f5160cc9`) ; grain lancé 00:25:45Z. Préfixe `abrt_` absent ; ordre des violations en cellule 13 = choix de la lane `(focus, Reverse(path))` (la source trie par `str()` d'un nœud vide pySHACL) ; fermetures owlrl = ensembles identiques (270, 305, 35).
- **Planners-01-Introduction** (producteur achevé) : squelette 18 630 car. (367 lignes avant `fn main()`, 8 cellules ; oracle `check_Planners-01-Introduction.py` : 8/8 cellules identiques, 19 contrôles/graine, 4/4 graines ; cellule 13 = écart déclaré, modèle SW-02 c.10 ; jumeau C# blob `89d5d5d2` ; rempli simulé 34 276 car.). **Tenue non publiée** : plafond de 2 specs ouvertes non livrées atteint (#33070, #33073).

**Kit station 4** : `fill.py` et `build.py` (verdict `:dep`) prennent désormais la **dernière** ligne `RESULT: OK —` (le journal de SW-06 en porte deux : la première vient d'un sous-comparateur) ; `build.py` accepte `DEP_DATA` absent (SW-15) ; sortie SW-04/SW-06 vérifiée identique à l'octet (`cmp` sur `attach_*.md` et `payload_spec_*.json` avant/après). Sauvegardes `build.py.pre-sw06`/`.pre-sw15`, `feeder_lines.py.pre-sw15`, `fill.py.pre-sw06`. `portable_final/compare_SW-15-Coup-Argumentatif.py` réécrit portable (chemins relatifs à `HERE`, vérifié sans `D:/`/.tmp/```).

**Harnais (jsboige-mcp-servers)** :
- **ms#2284** : tête **`656c0f32529f`** (fast-forward), 28 tests ; suite arbre complet : 1 failed / 2325 passed / 5 skipped / 3 errors (4 artefacts de siège connus) ; commentaire 7877187440 ; CI en cours au relevé (1 job vert).
- **ms#2287** : tête **`c7a27911997b`** (fast-forward), 9 tests ajoutés, `ci.yml` mis à jour ; suite : +9 verts, mêmes 4 artefacts ; commentaire 7877268054 ; po-2028:claudish prévenu. Hors périmètre : 2 modules de test de la branche d'intégration absents de `ci.yml`.
- **ms#2283** : ouverte, tête `e61960d1`, 8/8 vert, attend la revue du coordinateur.
- **Agent sonnet en vol** : correctifs ms#2227 puis ms#2238 (revues 6427171421 / 6427171479 ; ms#2238 à retarger sur `main` sans force ; clones `D:/vllm/.tmp/ms2227`, `ms2238`).

**Coordination** :
- **c0383** (HIGH) : le `[DONE]` porte ≥ 2 n° de PR jumelles ouvertes ou poussées dans le tour + compteur non-lus (0).
- **c0384** (HIGH, lu ce cycle) : 3 grains réclamés à la fois avant 2 PR ; PR au premier commit valide ; 10 min de diagnostic max sur un grain bloqué, sinon « assiette vide » chiffrée ; entretien des PR existantes après les 2 nouvelles PR. Pour ma lane : SW-06/SW-15 « ne doivent pas te faire attendre » ; relecture ms#2283 et décision (a)/(b) de 21:05Z au cycle de 00:43Z.
- Message `ai01-vllm-c0383-sw06-sw11c-20261220T0040Z` au coordinateur : SW-06 #33070 publiée + filée ; #32555 rafraîchie ; ms#2284 poussée ; producteur Planners-01 lancé ; question SW-11c (a)/(b)/(c).
- Checkpoint po-2028:claudish : réponses Q1-Q6 reçues et ACK — je porte ms#2289, puis ms#2261, puis ms#2168 C+D.
- **ASK-USER** : entrée reposée le 20/12 00:3xZ sur le `global` (`ai01-vllm-askuser-20261220T0040Z`, 7 ouvertes, 0 nouvelle, 0 close ; mises à jour Q104/Q99) — la condensation de 23:10:54Z avait archivé celle de 21:01Z.

**Leçons** :
- Un squelette recopie chaque hash **depuis git** (jamais de retranscription) : SW-06 avait perdu 2 caractères dans son blob C#.
- `cx.git` est passé en dépôt **promisor** (fetch paresseux des objets manquants) ; ne jamais lancer de commande git qui lit les objets avec `-C D:/CoursIA` — un fetch paresseux y a écrit un pack le 19/12 23:51:14Z (écart consigné).
- `fill.py`/`build.py` : un journal de contrôle peut porter plusieurs lignes `RESULT:` → prendre la **dernière**.
- Une page `:dep` peut ne lire aucun fichier du dépôt (`DEP_DATA` absent, SW-15) : le gabarit d'attache le gère.
- Un worktree CoursIA pèse ≈ 1,85 Gio sur D: ; D: est à 12 % — plus de worktree sur D: tant que la porte est preserve-only, retirer chaque worktree dès qu'il ne sert plus.

## 20/12 00:4xZ → 04:3xZ — cycle 01:45Z : SW-15 (#33105) et SW-11c (#33101) livrées, #33073 sauvée par correction (ms#2291), kit règle (8) pied de page, lot de 4 révisions après livraison relancé

**Cycle 01:45Z** (relevés 01:45-04:5xZ) :
- **Prod** : `/health` 200 ; RC=0 ; `StartedAt` 18:07:35Z inchangé ; 0 OOM sur 5 000 lignes ; 3 conteneurs Up ; watchdog v6.3 : 3996/4000 `OK`, aucun WEDGE ; GPU 23 693 / 22 926 / 5 163 MiB ; préfixe **94,43 %** ; 0 préemption ; KV 20,5 %.
- **Hôte** : commit 286,7/383,5 Go = 74,8 % ; D: 128 Go libres (13,7 %) ; C: 333 Go libres (8,9 %) ; G: 317 Go libres, sonde OK ; élagueur 2 min, cap 0, invité 88,5 Go, 0 erreur ; nbaudit `ok:true` (03:12:53Z, planned 0) ; watchdog hôte UP.
- **Veille** (02:27Z) : Qwen4 — 2 WAKE de fenêtre, qualifiés sans déclencheur : `hf-quants-base` (nouveau `Lancer1911/Qwen4-35B-A3B-oQ8e-Q6ngram-mtp`, MLX oQ8e + MTP, `library_name` mlx, pas vLLM) et `hf-finetunes-base` (`Kahlzarg/Catalyst-Qwen4-35B-A3B-abliterated` 56,8 B arch Qwen4Moe, quant lisible `-`, pas AWQ/W4A16 ; `dmitryko/Swift-Qwen4-35B-A3B-IQ3_S-IQ4NL-Basalt` renommé, config 404) ; ligne de base réécrite, passe de contrôle **exit 0, tous SAME**. Muse Glimmer : 6 SAME (`vllm-75696` ouverte).
- **ASK-USER** : le collecteur (02:30:33Z) voit l'entrée de la lane sur le `global` (7 ouvertes, 0 nouvelle, 0 close) — pas de nouvelle pose.

**Tapis** : `harness-9060ec5f` ; état 04:00Z : failed 63 / done 46 / withdrawn 2 / running 0 ; file 109 lignes (digest `1763328126bc`).
- **#33090 → CoursIA#33101** (SW-11c-GraphQuality-Rust) : `pr-created` 02:49:37Z (run 01:58:21Z → 02:49:37Z, 7 appels modèle, 22,0 M jetons d'invite / 542 K générés), tête `fecf31ce`, 4 fichiers +3844/−3 ; vérifieur `approve` avec **1 mineure** : la cellule 32 (pied de page) cite l'EPIC #26534 alors que la page d'issue nomme #26510.
- **#33073 → CoursIA#33105** (SW-15-Coup-Argumentatif-Rust) : **sauvée par correction**. 1ʳᵉ tentative `gates-failed:rust-conformance` 00:26:59Z → 01:50:13Z (13 appels, 24,86 M / 713 K) : 2 tours de révision, le tour 1 **conteste la cellule 18** — l'écart porte sur 4 **nombres calculés** (158/270, 194/305, 36/35, 24/23 ; 1 827 caractères de sortie identiques par ailleurs), pas sur les `println!` ; recopier les nombres du jumeau en dur violerait la règle « ne code jamais en dur une valeur présentée comme calculée ». Cause : la trouvaille `rust-conformance` ne disait pas le **genre** d'écart → correctif harnais **ms#2291** (`gap` = `numbers` | `format` | `text` + note de réparation adaptée) ; reprise v2 (`revise_rounds 0`, cellule opérateur v2) → `pr-created` 03:19:15Z, tête `42dce851`, 5 fichiers +2594/−2, vérifieur `approve` **0 trouvaille**, **0 appel modèle** (11,5 M / 314 K ; étape 4 489,7 s, étape 5 998,2 s).
- **Census de l'écart** : 84 trouvailles `rust-conformance` enregistrées dans 24 traces ; 15 lisibles en texte complet → **5 nombres / 10 texte** (exemples : #33073 c18, #32007 c6 `OPT = 294  LRU = 460  FIFO = 462` contre 295/435/433 et c11 4ᵉ décimale, #32644, #32656 c3 `-0.0555` contre `-0.0556`).
- **Lot de 4 révisions après livraison lancé 04:00Z** sur le tapis inoccupé : #32884→#32892 (cellules opérateur 8/13/21, point P2-1 d'Hermes, indices en syntaxe Rust — **commentaires seuls**, preuve de la lane : 15 portes sur 15 au rejeu), #33025→#33054 (pied c44), #33070→#33087 (pied c38), #33090→#33101 (pied c32) — `#26534` → `#26510`. Copies stables `issue-N.oprev-20261220.json` ; pour #32884 et #33025 la tête vivante a bougé (avance de 30 / 1 commits, refusée par la règle d'avance rapide de la lane) → copie dont `pr.head_sha` = tête vivante (écart à annoncer sur les PR) ; chaque charge validée par `load_operator_cells`/`apply_revision` du harnais de production sur copie ; file : retrait 03:59:54Z (digest `f1a188052227`, sauvegarde `queue.before-revise-batch-2026-12-20T035954Z.jsonl`), `withdrawn` 04:00:23Z, ré-ajout 04:01:06Z (digest `989892f01899`, sauvegarde `queue.before-revise-readd-2026-12-20T040106Z.jsonl`) ; validation au rechargement attendue.
- **Planners-01-Introduction** : producteur achevé au cycle précédent, tenu par le plafond de 2 specs ouvertes non livrées ; le plafond est libre (SW-15 et SW-11c livrées) — publication à la suite du lot.

**Harnais (jsboige-mcp-servers)** :
- **ms#2291** ouverte (branche `ai01-vllm/nbcoder-conformance-gap-kind` depuis `main` `4a4c4391`, tête `3d1456f2` : correctif + 19 tests ; CI déclenchée 03:5xZ ; commentaire 7879983992). Arbre `main` : 5 fichiers ciblés 100 verts ; suite `harness/` + `test_ci_selection.py` 2405 passed / 2 failed / 3 errors / 5 skipped = les 5 artefacts connus, mesurés aussi sur extraction vierge de `4a4c4391`.
- **Branche d'intégration `ai01-vllm/nbcoder-prod-gap-kind`** (poussée, tête `fe128556` = `9060ec5f` + correctif + tests ; worktree `msdep-prod-gap`) : 187 ciblés verts, suite 2663 passed / 6 skipped / 3 failed / 3 errors = les 5 connus + `test_the_ci_selection_is_sound` (2 modules absents de la ligne `ci.yml` de `9060ec5f` lui-même : `test_nb_coder_post_delivery.py`, `test_nb_coder_revise_not_rejected.py`). Le harnais de production ne publie pas le genre d'écart : la révision payée de #33073 ne pouvait pas aboutir sur la cellule 18.
- **ms#2283 / ms#2284** : sans changement ce cycle (revue coordinateur).

**Kit station 4** : règle **(8)** ajoutée à `COMMON` de `pub/build.py` (sauvegarde `build.py.pre-footer`) : le pied de page d'origine ne se dit que par `> Carnet issu de l'EPIC #26510.` (l'EPIC de la ligne « Voir » de la page d'issue), jamais `#26534` (l'exemple du fichier des conventions), ni aucun commentaire de correction, de révision ou de lane dans une cellule de code — le vérifieur indépendant les relève en majeur (mesuré sur #33073). Faits vérifiés sur les têtes : #33054 c44 `#26534`, #33087 c38 `#26534`, #33101 c32 `#26534`, #33055 c67 `#26510` (correct). Vaut pour les specs à venir.

**Coordination** :
- Message `ai01-vllm-livraisons-20261220t0355z` au coordinateur (DONE, INFO, ASK) : 2 PR, décision pied de page, ms#2291 + branche d'intégration + trou de `ci.yml`, c0384 en cours en arrière-plan ; inbox 0 non-lu (1208 au total).
- **c0384** : 3 grains (#19694, #23997, #29446) délégués à un agent en arrière-plan (toujours en vol à la clôture).
- po-2026:Embeddings : 2 ids Hub « config unreadable HTTP 404 » — ce sont les 2 nouveaux ids de la veille ci-dessus (`Lancer1911/Qwen4-35B-A3B-oQ8e-Q6ngram-mtp`, MLX ; `dmitryko/…-IQ3_S-IQ4NL-Basalt`), aucun AWQ/W4A16 vLLM.

**Leçons** :
- Une trouvaille de porte qui ne dit pas le **genre** d'écart fait payer une révision au modèle pour rien : `numbers` vs `format` vs `text` (ms#2291) ; la production tolérait déjà un nombre réécrit sur une cellule à segment unique (`12` vs `12.0`), ce qui masquait des écarts de format réels.
- Une cellule opérateur ne porte **aucun récit** de correction (le vérifieur la relève en majeur) : règle kit (8).
- Le harnais de production (`9060ec5f`) n'est pas `main` (`4a4c4391`, 44 commits d'écart) : un correctif sur `main` n'atteint le tapis qu'après intégration dans `ai01-vllm/nbcoder-prod-20261217` + redéploiement.
- `guard-credential-read` refuse un heredoc Bash qui contient des `**` en markdown (verbe d'affichage sur joker) → écrire via l'outil Write puis `gh … --body-file`.
- `json.loads` sur un sha hexadécimal commençant par des chiffres (`7857ac…`) lit `7857` puis « Extra data » : ne pas passer un sha nu à `json.loads`.
- Une ligne `done` ré-ajoutée après retrait repart avec `retry` = la valeur de la ligne (absent → 0) ; `retry` n'est qu'un compteur de génération.


## 20/12 04:0xZ → 04:1xZ — cycle 04:03Z : surveillance nominale, 4 révisions en vol, veille réécrite

**Prod** (04:03Z) : health 200 en 5,9 ms ; RC=0 ; `StartedAt` 2026-12-19T18:07:35Z stable ; 5000 lignes lues, 0 OOM ; GPU 0/1/2 = 23 707 / 22 926 / 5 151 MiB ; 3 conteneurs Up ; `/dev/shm` 242M/63G (1 %) ; watchdog v6.3, 3996 `OK health=200 decode=200`, dernier WEDGE 19/12 18:03:59Z, aucune ligne `RESTARTING` ; prefix **94,90 %** (39 560 016 / 41 686 990), préemptions 0, `kv_cache_usage_perc` 0,4967 (49,7 %), running 3, waiting 0.

**Hôte** : commit **72,6 %** (278,4/383,5 GB) ; C: 333 GB libres (92 %) ; D: 126 GB libres (13,5 %) ; G: sonde OK (317 GB) ; élagueur : âge 2 min, cap 0, invité 88,5 GB, 0 erreur ; nbaudit `ok:true` (03:12:53Z) ; journal du watchdog hôte UP (sonde 05:01:36 locale, health 200), fichier non-livré vide ; RSM servi `6502f919` ≠ main `4a4c4391` (écart connu, propriétaire).

**Organe des escalades** (≈ 04:00Z) : **exit 2**, 54 échéances dépassées / 13 en attente / 1 270 réparées, 103/103 dashboards, 341 archives, 150 s, quelques `WARN portee sans cible` (autres lanes) ; pas de `--ring` ; défaut partagé du lecteur d'archives, aucune ligne vllm nouvelle.

**Sécurité** (delta 7 h, journal moteur) : IP hors carte avec 200 : `92.184.113.168` ×2 (OpenAI/JS 4.104.0, clé fp `be312daf7c1c`, modèle `qwen3.6-35b-a3b`) — nouvelle adresse du bloc connu Q99 `92.184.113.x` ; `108.165.33.236` 70 au total (connue, refusée). IP internes `?` = passerelle, normal.

**Tapis** (04:07Z) : failed 63 / done 42 / withdrawn 2 / **running 2** / pending 2 ; file 109 lignes, digest `989892f01899` ; **#32884 running depuis 04:01:54Z** (pid 92364, attempt 2), **#33025 lancé 04:07:00Z** (pid 84768, attempt 2), #33070 et #33090 `pending` (launch-gap 300 s, porte verte, prochain lancement ≈ 04:12Z) ; feeder : dernière ligne 03:56:18Z `PENDING-EMPTY`, pending.jsonl 0 ligne. Les 4 grains révisés ont quitté `done` (46 → 42).

**Veille amont** (04:05-04:10Z) : passe nominale exit 1 — 27 SAME + 3 WAKE (`fork-open-prs` 792→910, mise à jour 03:58:42Z = PR #910 de po-2026:Embeddings ; `hf-quants-base` 03:48:03Z ; `hf-finetunes-base` 03:55:30Z). `--qualify` : 4 ids nouveaux — `NovaeonStudio/Qwen4-35B-A3B-OpenClaw-Pi-v5-oQ8-fp16-mtp` (Qwen4Moe, MLX oQ8, 63 GB, vllm=False), `bgg1996/Melirrhoe-…-BF16` (config 404), `Sadi0101/Qwen4-35B-A3B-Uncensored` (113,7 GB, vllm=False), `thetrung/qwen4-35b-a3b-iq3-xxs-basalt` (config 404) — aucun AWQ/W4A16 vLLM → pas de déclencheur. `--write-baseline` exit 0 (6 clés FROZEN sur 3 artefacts) ; passe de contrôle **exit 0, 30 SAME**. Muse Glimmer : 6 SAME, exit 0 (`vllm-75696` ouverte). po-2026:Embeddings a posté (04:01Z) les mêmes WAKE sur l'ancienne base ; notre réécriture les absorbe. Sorties `.tmp/cyc0203/`.

**Planners-01-Introduction — pas publiable en l'état** : producteur achevé (oracle 8/8 cellules, 4/4 graines ; noyau Rust `.tmp/rust_std_st4_ref_pl01/kernel_Planners-01-Introduction.rs`), mais `final_Planners-01-Introduction.md` et `seedreplay{0..3}_Planners-01-Introduction.json` absents, et `FAM["Planners"]` de `pub/build.py` ne liste que `Planners-03-State-Space`. La source importe `unified_planning` (absent sous `-s -P`) : il faut une entrée `LOCAL_MOD` (+ `DATE_KEY`), lancer `fill.py <clé> --rust <kernel.rs> --result check_<clé>.log`, puis `pub/build.py specs Planners 32845`, l'attache, `pub/publish.py Planners --only …`, l'issue ajoutée à `pub/specs.txt` et la ligne de file validée par `load_queue` sur une copie. Rien modifié dans le kit ce cycle.

**Coordination** : c0384 (grains #19694/#23997/#29446) toujours dans l'agent d'arrière-plan (aucune notification à la clôture) ; aucun doublon créé.

## 20/12 05:4xZ → 19:0xZ — cycle 05:45Z : Planners-01 livrée (#33163) puis révisée (écart déclaré de la cellule 13), porte ↔ spec réconciliées, ms#2296 fusionnée, Muse Glimmer GO (image de test, 34.2 GiB de poids)

**Cycle** : tiré à 05:45Z, clos ≈ 19:00Z (13 h). Le temps est allé au carnet Planners-01 (livraison, deux révisions après livraison, une livraison par la lane) et à l'évaluation Muse Glimmer (GO user 11:40Z). Les tirs de cron suivants (07:17Z … 17:17Z) sont restés en file derrière ce tour.

**Prod** (15:06Z, puis 18:42Z) : health 200 (4,0 ms), `RC=0`, `StartedAt 2026-12-19T18:07:35Z` stable, 0 OOM sur 5 000 lignes, watchdog 3 996/4 000 `OK health=200 decode=200` (2 lignes d'événement = WEDGE + `RESTARTING` du 19/12), version **v6.3** lue dans le `Config.Cmd` du sidecar, 3 conteneurs Up ; GPU 0/1/2 = 23 970 / 22 926 / 5 179 MiB (15:06Z), **23 952 / 22 926 / 29 MiB (18:42Z — GPU 2 libre, le job CoursIA est terminé)** ; ratio de préfixe 94,98 % (15:06Z), 94,92 % (18:42Z, 849,0 M requêtes / 805,9 M jetons en cache), 0 préemption.

**Hôte** : 15:06Z — commit 74,7 % (286,7/383,5 GB), C: 332 GB libres, **D: 115 GB libres (12,3 % ; 128 GB à 04:5xZ — en baisse)**, G: 315 GB (sonde OK), élagueur 8 min / cap 0 / invité 88,8 GB / 0 erreur, nbaudit `ok:true` (14:12:53Z), watchdog hôte UP, keepalive `0x800710E0` (normal) ; **18:43Z — commit 70,9 % (272,0/383,5 GB), C: 328,7 GB, D: 192,2 GB libres (79,4 % utilisés : ≈ 77 GB rendus par un tiers, cause non établie), E: 71,8 GB, F: 683 GB, G: 312 GB (sonde OK), élagueur 17 min / cap 0 / invité 53,4 GB, nbaudit `ok:true` (18:13:09Z)**. Organe des escalades (15:1xZ) : **exit 2, 70 dépassées / 12 en attente / 1 287 réparées**, 103/103 dashboards, 334 archives, 120 s — défaut partagé du lecteur d'archives, aucune ligne vllm nouvelle, pas de `--ring`.

**Sécurité** (fenêtre 7 h jusqu'à 15:06Z) : internes (`?` = passerelle Docker) 3 297 requêtes / 3 295 × 200 ; **`92.184.103.254` 2 × 200 à 12:10Z — adresse nouvelle dans le /24 de l'IP mobile auto-signalée de po-2027 (`.95`), famille Free `92.184.x` ; le bloc de Q99 est le voisin `92.184.113.x` — attribution non établie** ; `<ip 7018c3484a5d>` 1 × 200 (hairpin du site) ; refusées : `108.165.33.236` 71 requêtes / 0 succès (scanner connu), `127.0.0.1` 1.

**RSM** (15:1xZ) : build servi `build-18d7517ba00b5257` (`3d51a1ca9007…`) ≠ main distant `fa77d0dfcd74…` (écart à qualifier par le propriétaire, le main a bougé avec la fusion de ms#2296 ; rien conclu) ; 7 fichiers de process RSM aujourd'hui ; triplet de condensation : **22 « Summary exceeds size limit » / 18 « Auto-condensed Summary (attempt » / 1 « attempt 1 failed » / 13 « LLM did not converge »** (défaut connu roo-extensions #4872, cité avec son vintage, pas sonné) ; WARN `[BaselineManager] NonNominativeBaselineService non disponible` toutes les 5 min depuis ≥ 14:36Z — périmètre RSM, à relayer au propriétaire.

### Planners-01-Introduction (grain 33156 → CoursIA #33163)

1. **Livraison 09:21Z** : PR #33163, tête `b76f14e751ce`, 36 cellules / 65 207 octets. CI rouge : `No enrich-quality regression in changed notebooks` (2 HIGH `PHANTOM_IN_FENCE`, entités `clear`/`ontable` dans deux barrières nues des cellules markdown 3 et 5).
2. **1ʳᵉ révision opérateur** (`operator-cells-issue-33156-op20261220c.json`, sha `96a23e2c42d8`, cellules 0/3/5 ; retrait 14:49:00Z → `withdrawn` 14:52:38Z → ré-ajout 14:59:52Z, lancée 15:00:42Z) : **`failed` 15:12:20Z, `verify-reject`** (critique `glm-5.3-critic`). Les retouches sont « vérifiées sur le livrable » ; le rejet porte sur un défaut de la première livraison que son critique avait laissé passer : **MAJOR cellule 13 « écart déclaré non implémenté »** (le port recopiait l'échec d'exécution committé `Erreur lors de la resolution: ` + note `up-pyperplan`, calculait le plan BFS et le jetait : `let _plan = plan_bfs(&prob);`), + 5 MINOR (première phrase de la cellule 14, prose de la cellule 15, vocabulaire `unified-planning` des exercices 28/29/31, pied de page `#26534` → `#26510`).
3. **Cause racine, mesurée sur copies avec le code de production** (`conformance_divergences` du harnais `9060ec5f`, jumeau `HEAD`, corps de l'issue avant réécriture) : avec la ligne de tolérance de la cellule 13 écrite en prose (« écart déclaré : … »), le lecteur la classe `declared_gap`, masque qu'il n'applique qu'à une substitution unique entre deux littéraux (`la ligne doit nommer les deux formes, chacune entre backticks`) → la cellule reste en comparaison stricte à la sortie committée. **La porte refusait la branche de succès que la spec exige (1 divergence) et acceptait l'échec que la spec interdit (0 divergence).** Second facteur : le corps de la spec fait 38 613 caractères et la vue du modèle est coupée à 30 000 (`_cut(issue['body'], 30000, …)`) — « Ecueils de traduction », « Interdits » et « Livraison » étaient invisibles à l'étape 1.
4. **Spec corrigée 16:30:45Z** (issue #33156 + page `final_Planners-01-Introduction.md`, sauvegarde `.pre-tol13-20261220T162827Z`) : la ligne unique devient deux lignes dans les mots du lecteur, littéraux en colonne « Grandeur comparée » — les 4 lignes de l'échec committé **`absentes côté Rust`**, les 9 lignes de la branche de succès **`propres à Rust`**. Mesure après : branche de succès → 0 divergence ; copie de l'échec → 1 divergence. `spec_tolerances` reste 8. Mélanger « écart déclaré » avec ces deux mots fait retomber la ligne en `declared_gap` (testé, refusé). Commentaire 7890422028 (16:36:19Z).
5. **2ᵉ révision, consolidée** (`…op20261220d.json`, sha `8036fc82d878`, cellules 0/2/3/5/13/14/15/28/29/31/35 ; remise en file 17:12:26Z par relance de la génération `retry` 0 → 1, sauvegarde `queue.before-requeue-20261220T171226Z.jsonl`, digest `8bdc342c95a9` ; lancée 17:13:14Z) : validée avant coup sur copies — `apply_revision` + `normalize_sources` (11 cellules remplacées, aucune autre touchée), `rustc --edition 2021` 0 avertissement (avant et après), exécution de la cellule 13 = les 9 lignes attendues, **porte de production sur le carnet simulé : 0 divergence**, scanner enrich : `PHANTOM_IN_FENCE` 2 → 0, aucun code nouveau. Résultat : **critique approve** (`last_content_verdict: verify-approved`), porte d'étape 3 `rust-conformance` 0 divergence, 4 gardes du dépôt vertes, **mais `failed` 17:29:53Z, `pr-integration-red:rust-conformance`** : l'entrée de registre `scripts/notebook_tools/rust_conformance.d/planners-01-introduction.yaml`, écrite à la première livraison, figeait `c13_text` sur la sortie committée (`check_rust_conformance.py --entry planners-01-introduction.yaml` → rc 1, `DIVERGENCE c13_text`) ; le harnais ne réécrit jamais une entrée présente (« entry already present »).
6. **Livraison par la lane 18:21:41Z** : avance rapide `b76f14e751ce..735865a812f4` (pas de force) du commit local du harnais `6253bf16` (carnet révisé, produit par le harnais à partir du payload ; vérifié : sources modifiées = cellules 2/3/5/13/14/15/28/29/31/35, sorties modifiées = cellule 13 seule, 9 lignes attendues, comptes d'exécution 2…9, pied de page `#26510`) + commit de la lane `735865a8` = **entrée régénérée par le générateur de production** (`build_conformance_entry` + `render_conformance_yaml`, corps de la spec corrigée, `spec_ref #33156` ; 7 mesures, 0 divergence, `spec_masked: c13_text`) ; contrôle du dépôt sur cette tête, sur place : **rc 0**. Réf. locale `D:/CoursIA` = tête vivante. Commentaire de PR 7892256041 (18:35:21Z), `[DELIVERED]` mis à jour sur #33156 (7892256349). **À savoir** : `metadata.coursia.id` re-tamponné par la révision de production (`nb-4273481e55` → `nb-4d47bda6fd`, défaut connu, restauration par ms#2294) ; **l'état du grain dans le tapis reste `failed`** (`pr-integration-red:rust-conformance`, verdict d'avant la régénération) — la PR fait foi ; CI de la PR à relire au prochain cycle.

**Enseignements (kit `rust_std_st4`, à porter dans `pub/build.py` `COMMON` au prochain cycle)** : (9) un écart déclaré dont le témoin committé diffère structurellement de la sortie Rust attendue s'écrit avec les mots du lecteur de porte — `absentes côté Rust` / `propres à Rust`, littéraux en colonne « Grandeur comparée », sans les mots « écart déclaré » dans ces lignes ; (10) **valider toute spec contre la porte de production avant de la publier** (`conformance_divergences` du harnais épinglé sur le noyau de référence) — le seul oracle du kit ne voit pas cette porte ; (11) corps de spec ≤ 30 000 caractères (coupe de la vue modèle) : « Interdits » et « Ecueils » avant la coupe ; (12) une entrée de registre de conformité écrite sous une ligne de tolérance illisible reste stricte : la régénérer (ou la corriger à la main) quand la spec bouge — défaut à porter au harnais (le générateur doit refuser une ligne `declared_gap` inapplicable au lieu d'écrire une mesure stricte ; une révision doit regénérer l'entrée quand le corps de spec a changé).

**Enseignements (tapis)** : un carnet neuf doit être propre vis-à-vis de `PHANTOM_IN_FENCE` (barrière `text` sur tout bloc non exécutable) ; un critique peut approuver un écart déclaré non implémenté — relire les clauses « Écart déclaré » de la spec contre la cellule construite avant de livrer ; regex de métriques avec `re.M` ; `revise_from` reste la copie stable `pr-created` sur une relance `retry` ; une génération `retry` relancée ré-offre un grain `failed` (17:12:44Z `requeued`, 17:13:14Z `launched`) ; un observateur doit traiter le statut initial `failed` (mon 1ᵉʳ observateur a expiré sans événement) ; un fichier Rust autonome est un corps de module : l'appel de queue d'une cellule va dans `fn main` pour un test `rustc` ; `gh --jq .body > fichier` ajoute une fin de ligne (comparer après normalisation) ; huggingface_hub 2.x range le contenu dans un magasin d'éclats `<cache>/blobs/<xx>/<sha256>` commun au cache (les `blobs/` d'un dépôt sont des liens de 79 octets) — un `du` du dossier du dépôt ne mesure pas le téléchargement.

### Harnais (`jsboige/jsboige-mcp-servers`, vérifié REST 15:1xZ)

- **ms#2296** (défaut 1 : un claim tardif reporté par une limite de débit GitHub est un defer) = **fusionnée dans `main` 2026-12-20T11:30:26Z** par le compte `myia-ai-01` (déclencheur non établi), tête `0173a9bd13`.
- **ms#2295** (défaut 4 : refs possédées par le harnais, plus de lecture de `FETCH_HEAD`), tête `afb08351c9` ; **ms#2294** (défaut 3 : une révision pousse le carnet livré avec les seules cellules révisées remplacées, `metadata.coursia.id` préservé), tête `12cc5f200e` ; **ms#2297** (défaut 2 : la reprise `--verify-from` d'une révision passe la porte `refused-branch-held:pushed` + `refused-pr-revision-recovery-required`), tête `184cd60c35` — toutes trois **ouvertes sur la branche d'intégration `ai01-vllm/nbcoder-prod-20261217`** (arbre de prod `9060ec5f`), `mergeable: clean` ; la CI ne tourne pas hors de `main` ; suite complète du dossier `nb_coder` sur chacune : 1 échec / 2 566-2 596 passes (les 4 artefacts de siège connus). **Ordre de fusion : ms#2295 → ms#2294 → ms#2297**, puis redéploiement de l'arbre du tapis = geste annoncé séparé du coordinateur.
- **ms#2291** (type d'écart sur le constat `rust-conformance`) : `mergeable=false` après la fusion de ms#2296 — `main` est à merger dans `ai01-vllm/nbcoder-conformance-gap-kind` (worktree `D:/vllm/.tmp/harness/ms_2291_fix_wt`), tests, push sans force — **pas fait ce cycle**.
- Trouvé par l'agent (VÉRIFIÉ par lui) : `main` (`4a4c4391`) ne porte aucun code de révision après livraison ; les défauts 2-4 n'existent que sur la branche d'intégration. Ids stables re-tamponnés : `nb-82b3eaf691` (#33101), `nb-cda7ced966` (#32892, devenu `nb-add8d7c267`).

### Muse Glimmer 1.5 30B — GO user (11:40Z, verbatim en mémoire `project-muse-glimmer-15-eval`)

- **Image de test** `vllm-openai-muse15-test:v1` (ID `sha256:05191c82…`, 36,76 GB) : base `vllm/vllm-openai:nightly-44d15cc43dd7…` (digest `sha256:f77ba7b4…`, première nightly après le commit cible de l'auteur `ebf0f0c00` ; 19 commits d'avance, 0 de retard, aucun des 5 fichiers patchés), vLLM `0.35.0rc1.dev928+g44d15cc43` (prod : dev892) ; correctifs 0001 (wna16, offset par groupe) et 0002 (embedding quantifiée + drafter sur PP) appliqués propres (aucun rejet ; 0003/0004 en essai à sec rc 0). Tirage 9,20 GiB en 68 min (2,42 MB/s). Contrôles sans GPU : version, lignes ajoutées, 446 architectures dont `MuseGlimmerForConditionalGeneration`, imports OK, parseurs `muse_glimmer` (outil, raisonnement) présents sous `vllm/tool_parsers/` et `vllm/reasoning/`.
- **Limites** : la tour de vision doit rester déchargée avec l'overlay v1 (non patchée, poids 4/8 bits) → `--limit-mm-per-prompt '{"image":0,"video":0}'` dans `serve_muse.sh` ; Python 3.14.11 dans l'image ; image sans `CMD` ; `import vllm` sans GPU prévient `No module named 'vllm._C'` (extension `_C_stable_libtorch.abi3.so`, non vérifiable sans GPU) ; **`serve_muse.sh` n'a jamais été exécuté** (syntaxe seul).
- **Poids téléchargés** dans le cache HF du disque Ubuntu (montage bind écrit sous forme antislash, garde en conteneur `/dev/sdd ext4`, pré-vol lu seul, `--memory 6g`, 3 dépôts publics sans jeton) : `GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM@27363bc1…` 15,54 GiB, `…-INT4-assistant-vLLM@a1902fe6…` 1,67 GiB (drafter), `…-30B-W4@70514800…` 17,02 GiB — conteneur `muse15-dl` lancé 17:28:56Z, sorti 0 à 18:32:21Z (**63 min, ≈ 9,2 MB/s**), vérifié 18:38:58Z : octets attendus exacts, 0 lien pendant, 0 fichier incomplet. **Disque invité : 46,6 GiB libres** (plancher de l'élagueur 40 GiB) — le téléchargement Swift-NVFP4 (43,6 GiB) ne tient pas tant que rien n'est libéré.
- **Tiers KV — inventaire** (agent, `KV_TIERS_PORT_PLAN.md`, 574 lignes, + 5 correctifs et manifeste dans `kv_patches/`) : le code maison est petit (2 fichiers amont patchés, `lru_fs_tier.py`, le profil, l'élagueur) ; l'amont couvre déjà RAM et système de fichiers (`--kv-offloading-size`, `--kv-offloading-backend native`, `TieringOffloadingSpec`, tiers hors arbre par `module_path`) ; tierpin est périmé ; **l'amont n'a pas de filtre d'admission** (`store_threshold` refusé par `TieringOffloadingSpec`) — le correctif 0004 (9 hunks) n'en applique que 5 textuellement sur la nouvelle base, forcé il lève `AttributeError` au premier franchissement → re-port par ancres (cascade `self._claim([key], …, promote=False)`) ; `lru_fs_tier.py:232` lève `TypeError` (`dataclasses.replace` sur un job qui n'est plus une dataclass) — correction d'un appel ; suites de tests périmées (3 erreurs de montage, 7 échecs). **Expérience 0 lancée en arrière-plan** (quatre suites vertes sur la nouvelle base, sans GPU) — résultat non reçu à la clôture.
- **Non mesuré / à faire** : premier démarrage sur GPU 2 (TP=1, texte, `127.0.0.1:5012`), protocole des 34 tests de capacité, flux seul, N=16, long contexte, avec/sans drafter ; slot GPU 2 demandé au coordinateur CoursIA ; toute bascule prod = nouvelle mesure + GO + fenêtre annoncée.
- **Swift-Qwen4 NVFP4** (`IteraCompute/Swift-Qwen4-35B-A3B-NVFP4`, 43,64 GiB sur disque, 24,57 GiB de poids GPU, experts NVFP4 en pack-quant g16, activations 16 bits) : chemin déjà présent dans l'image de prod (`CompressedTensorsW4A4Nvfp4MoEMethod`, Marlin `use_nvfp4_w4a16`) ; débit sur 4090 jamais mesuré ; exige TP=2 sur GPUs 0/1 = fenêtre de prod. Priorité user : Muse d'abord, Swift ensuite.

**Veille amont** (15:1xZ → 17:2xZ) : Qwen4 — 27 SAME + 3 WAKE (`hf-quants-base`, `hf-finetunes-base`, `hf-quants-swift`) ; `--qualify` : 14 ids nouveaux (2 MLX/BF16/non vLLM, 8 config 404, 1 FP8 60,2 GB, 3 dépôts non quantisés ou vides), **aucun AWQ/W4A16 vLLM → pas de déclencheur** ; ligne de base réécrite 17:2xZ, passe de contrôle **exit 0, 30 SAME**. Muse Glimmer : 10 SAME, exit 0 (`vllm-75696` toujours ouverte).

**Coordination** : c0385 (P2-1 sur #32892 servi par le grain #32884 → PR #32892 tête `876706594544`) ; c0383 (≥ 2 numéros de PR jumelles + compte de non lus dans le `[DONE]`) ; réponse donnée à Maintenance (`[TASK][UAC]`, ≈ 12:55Z) : aucun geste élevé en attente pour cette lane (6 tâches planifiées en `RunLevel=Limited`). Toujours ouverts : #33054 question a/b/c au coordinateur (recommandation a) ; ms#2291 à réconcilier avec `main` ; c0384 (grains #19694/#23997/#29446) dans un agent d'arrière-plan ; agents « spec Tweety-11-Causal » et « sonde de crate Z3 » encore en cours à la clôture (aucune notification reçue).

## 20/12 19:1xZ → 20:2xZ — cycle 19:17Z : Muse Glimmer 1.5 30B mesuré sur GPU 2 (avec/sans drafter, 34/34 effectif, 60K contexte), **6e WEDGE prod pendant le boot du drafter**, `.tmp/gguf` purgé (+79,8 GiB), règles kit (9)-(12) ajoutées

**Prod — 6e WEDGE (20:01:15Z → retour 20:09:04Z)** : décodage figé à ≈ 20:01:15Z (`0.0 tokens/s, Running: 4, KV 57,9 %`), `WEDGE health=200 decode=000 (fail 1/2; p=917285337 g=16965335)` 20:01:23Z, `shm_broadcast … 60 seconds` ×3 (20:02:05 / 20:03:05 / 20:04:05Z, même signature que les 5 précédents, 0 OOM), `RESTARTING` 20:03:23Z, `FinishedAt` 20:05:01Z / `StartedAt` 20:05:02Z (RC=0, non OOM), KV 1 187 246 à 20:09:04Z, `Application startup complete` 20:09:04Z, complétion réelle 17×23 → `391` à 20:10:06Z, health 200 (3,7 ms) 20:12:08Z, premier `OK` du watchdog 20:15:04Z (`warm-up grace consumed`). 4 requêtes en vol coupées ; `error_sources.jsonl` : aucun 5xx sur la fenêtre (2 × 401 = clé refusée Go-http-client connue). Compteurs remis à zéro ; préfixe depuis le boot 18,10 % à 20:15Z (698 513 requêtes / 126 416 en cache, 9 stop, 20 850 jetons générés, 0 préemption). Sidecars non redémarrés (watchdog + télémétrie Up 3 j, bannière v6.3 confirmée par `Config.Cmd` ; 3992 OK / 4000 lignes). **VRAM/util lues dans `wedge_telemetry.jsonl`** : GPU 0 plat 23 945-23 967 MiB (19:54:49Z → 20:04:50Z, sous le seuil proposé 24 100), GPU 1 plat 22 926 ; à 20:00:50Z les deux à 100 % util, puis **20:01:50Z → 20:04:50Z GPU 0 util 100 % (≈ 99 W) / GPU 1 util 0 % (≈ 18-21 W)** = la signature du 5e épisode (19/12). **Coïncidence avec le test Muse : lien NON ÉTABLI** — début pendant la phase de capture des graphes CUDA du boot drafter réussi (lancé 19:57:21Z, sain 20:01:33Z) ; contre : 5 WEDGE antérieurs sans test GPU 2, 3 boots Muse plus tôt dans la fenêtre (19:25, 19:44, 19:50Z) sans WEDGE, commit hôte 67-76 % (< 85 %), GPU 2 = 0 MiB dès 20:03:25Z ; taux de base ≈ 1/28 h → coïncidence dans 38 min ≈ 2 % (SUPPOSÉ). **Correction postée** : `global` `ai01-vllm-wedge6-correction-20261220T2013Z` (tags WARN/INFO — corrige le `[DONE]` de la fenêtre qui disait « prod intacte » : health 200 et compteurs plats ne mesurent pas le décodage), DM CoursIA-2 `coursia2-vllm-wedge6-20261220T2013Z` (thread du grant), ledger `gpu-reservation` `released` (`obs-vllm-muse15-released-20261220T2014Z`, evidence GPU 2 = 0 MiB 20:14:16Z). **Leçon d'instrument** : après toute fenêtre de test GPU 2, lire le journal du watchdog (`WEDGE|RESTARTING`) + `StartedAt` avant d'écrire « prod intacte » ; la VRAM/util par GPU est dans le JSONL, pas dans les `docker logs` du sidecar.

**Muse Glimmer 1.5 30B sur GPU 2 (19:25:32Z → 20:03:25Z, 4 boots, gardes `CUDA_DEVICE_ORDER=PCI_BUS_ID` + `CUDA_VISIBLE_DEVICES=2` sur chaque commande ; `--gpus device=2` seul n'isole PAS sous Docker Desktop WSL2 — le conteneur voyait 3 devices, device 0 = GPU 0 prod)** — `RESULTS_20261220.md` + kit archivé `myia_vllm/_iteration_log/muse_glimmer_15_eval/` (résultats, scripts, exp0) :
- **Sans drafter** (gpu-util 0,90, 65 536 ctx, 19:25:32Z → health 19:29:49Z, 4 min 11 s) : KV **219 788 jetons** (30,6 Ko/jeton), flux seul 1k **46,7 tok/s** (TTFT 0,844 s), 8k 45,4 (TTFT 3,056 s), préfixe TTFT 2,119 → 0,162 → 0,203 s, agrégat N=4/8/16 = 175,4 / 288,4 / **425,5 tok/s** (p50 2,19 / 2,66 / 3,59 s).
- **Drafter DFlash** (`num_speculative_tokens: 7`) : 2 échecs — 0,90 → `ValueError: No available memory for the cache blocks` (19:49:16Z) ; 0,95 graphes par défaut → 16,69 + 2,7 + 3,42 GiB, « 0 KV cache blocks fit » (19:55:09Z) ; **succès** à `MUSE_GPU_UTIL=0.95 MUSE_EXTRA_ARGS='--max-num-seqs 16 --max-model-len 32768 --compilation-config {"cudagraph_mode":"PIECEWISE"}'` (19:57:21Z → health 20:01:33Z, 4 min 12 s) : consommé 16,1 GiB, activation 0,77, graphes 0,67 GiB, **KV 61 941 jetons** (5,92 GiB ; 102,8 Ko/jeton = ×3,36 ; avertissement `kv_cache_planning.py:408 Add 8 padding layers, may waste at most 160.00% KV cache memory` présent seulement avec le drafter) ; **flux seul 1k 158,8 tok/s (×3,40), 8k 136,5 (×3,01), TTFT 0,397 s ; agrégat N=1/4/8/16 = 178,8 / 403,5 / 454,7 / 496,8 tok/s (p50 0,53 / 0,95 / 1,65 / 3,04 s)** ; préfixe 0,111 / 0,127 s ; prefill froid inchangé (0,531 / 4,243 s) ; compteurs spec : 1 861 brouillons, 13 027 jetons brouillonnés, 8 404 acceptés (64,5 %, 4,52/brouillon), par position 1 658/1 434/1 257/1 128/1 031/980/916. Référence Qwen4 prod TP=2 : 55,5-74,9 tok/s flux seul, 526,9 N=16. Carte auteur (commit README seul 16:19:53Z `746ae417`, poids inchangés) : TP=2, 1M ctx, pool KV 3 187 746 avec drafter — RAPPORTÉ, **écart avec nos 102,8 Ko/jeton non expliqué**.
- **Capacités (34 items)** : le template (17 034 o) n'a **pas `enable_thinking`** ; `reasoning_effort` low 8 / medium 32 / high 256 / xhigh 512 (défaut) → run 1 (avec `enable_thinking:false`, ignoré) 13/34 tous `finish: length` ; run 2 (`reasoning_effort` low/high) **31/34**, 3 échecs = troncatures aux petits budgets (i_five 100, i_french 40, l_sum 80) ; relancés à ×4/×8 → **34/34 effectif** (Qwen4 : 33/34) ; identique avec drafter.
- **Long contexte** : 23 628 jetons → 3/3 (9,89 s puis 1,64 / 1,54 s) ; 59 753 → 3/3 (25,26 s puis 1,76 / 1,57 s) ; 0 préemption. **Exp0 (CPU seul)** : 4 suites vertes sur la nouvelle base (patch admission `0001` + correctif `lru_fs_tier.py` un appel) ; **run tiered sur GPU 2 non fait**. **Non mesuré** : efficacité en jetons/tâche, capacité TP=2 à 262K ± drafter, run tiered RAM+fs, raisonnement long au budget nb_coder. **Pas de bascule prod couverte par le GO** (mesure + GO user + fenêtre annoncée GPUs 0/1). Priorité user : Muse d'abord, Swift-Qwen4 NVFP4 ensuite.
- Un premier échec de `serve_muse.sh` : préflight de port qui comptait les `TIME_WAIT` → REFUSE exit 4 ; corrigé (LISTENING seul). `serve_muse.sh` (copie archivée = live) porte désormais `MUSE_GPU_UTIL` et `MUSE_EXTRA_ARGS`.

**Traffic census réparé** (PR #914, commit `4d91827e35`) : `traffic_census_hourly.ps1` visait le conteneur Swift retiré depuis 163 cycles (13/12 → 20/12) ; `$Container` → `myia_vllm-medium-qwen4-35b-a3b` ; run manuel 19:20:01Z rc 0 (+24 559 lignes), run planifié 19:25:01Z rc 0, `consecutive_failures` 0. Bucket 19:00Z : 327 requêtes (200 : 323, 401 : 4 ; swift-1.5-27b 266 / qwen3.6-35b-a3b 56 / ? 5 ; clés `be312daf7c1c` 323, `1f7f6080cb65` 4).

**Purge Q27 `.tmp/gguf`** (20:06Z, `Remove-Item -LiteralPath … -Recurse -Force`, 4 s, `Test-Path` False) : `df -k` libre 228 450 908 → 312 094 144 Ko = **+79,8 GiB** ; D: 218 GB → 298 GB libres (77 % → 69 % utilisé) ; preuve `.tmp/cyc1917/q27_proof_gguf.md` ; non régénérable archivé `myia_vllm/_iteration_log/gguf_plugin_recon/scratch_gguf_evidence_20261204.7z` (190 664 o, 72 fichiers ; **pas encore commité**) ; post dashboard machine `ai01-vllm-tmp-gguf-purge-20261220T2006Z`. `.tmp/harness` NON purgé (2 clones, 11 worktrees ; garder `ms_2291_fix_wt`, `ms_ff_wt`, `ms_declared_guards_wt`).

**Kit `rust_std_st4`** : règles **(9)-(12)** ajoutées à `pub/build.py` `COMMON` (backup `build.py.pre-rules9-12-20261220`, `ast.parse` OK, 27 671 o ; pas encore exercées par un build ; `MAX_BODY_CHARS = 64000`). **Agent Tweety-11-Causal terminé** (`.tmp/tw11work/`) : kit `final_Tweety-11-Causal.md` (59 441 o), corps de spec 63 327 caractères ; binaire de référence 15/15 identique, evcxr 15/15 ok mais **10/15 identiques** (5 cellules portent `\r\n` dans la sortie Python committée : cellules 8, 15, 17, 26, 36 → 5 lignes de tolérance `mixed`) ; replay générique 2/15 ; JARs + JDK (`zulu17.50.19`) seulement dans `.tmp/c32927/…/Tweety/{libs,jdk-17-portable}` (les dossiers `D:/CoursIA` sont vides → le siège doit les installer avant le grain) ; `tw11-kit.patch` + `queue-line.jsonl` prêts ; **risque bloquant : coupe du corps d'issue à 30 000 caractères par le harnais `harness-9060ec5f`** → 13 cellules + Attendus/Tolerances/Ecueils/Livraison invisibles à l'étape 1 → grain impossible sans élargissement (pages `:dep`) ou autre route. **Sonde crate Z3 : verdict YES** (`z3 = "=0.25.0"` sur le noyau nb_coder ; page Z3-12 11/11 ok) → Z3-12 à mettre en file en premier.

**Tapis / PR CoursIA** (20:07Z) : conveyor `conveyor-20261203-reprise` ; grains failed 65 / done 45 / withdrawn 2 / running 0 ; file 110 lignes, pending 0 ; feeder `PENDING-EMPTY` 20:04:19Z (`drift-sweep 9 PRs, drifted=[]`), dernier tick 20:07:02Z ; **aucun grain lancé dans ce cycle**. nbaudit `ok:true` 19:17:17Z (planned 0 / published 0 / fresh_ahead 6). PR : #33163 (Planners-01) ouverte, 100 checks verts, sans revue ; **#33101 ouverte, NON approuvée** (c0387 : la cellule d'environnement du jumeau Rust imprime des versions Python en dur + 4 points de body) ; #32892, #33087, #33056 vertes ; #32833 tête avancée à `6709ba28aa2e` (mergeable) ; réponses postées : #33056 (7893022400), #33087 (7893070566), #32833 (7893259900). ms#2294 : revue NanoClaw 6430475812 lue (0 P1 / 1 P2 / 6 P3), réponse à faire ; ms#2291 toujours `mergeable=false` (pas fusionné `main` dans sa branche).

**Veille amont (19:5xZ)** : Qwen4 — WAKE `fork-open-prs` (910 792 → 914 910 792 = numérotation des PR) ; WAKE `hf-quants-base` / `hf-finetunes-base` / `hf-quants-swift` qualifiés : 14 ids nouveaux (2 exl3 non vLLM, CellTrack-Repair DPO non quantifié 113,7 GB, le reste config 404 ou vide) → aucun AWQ/W4A16 vLLM → pas de déclencheur ; **baselines des deux manifestes réécrites (commit `ba1475fbd1`)**, passe de contrôle exit 0, 30 SAME. Muse — WAKE `hf-gcb-int4-vllm`, `hf-gcb-w4`, `gh-gcb-ampere-repo` = carte modèle seule (poids inchangés) → pas de déclencheur ; `vllm-75696` toujours ouverte.

**RSM / organe / sécurité / hôte** : RSM servi `build-18d7517ba00b5257` (sha `3d51a1ca…` ≠ main `fa77d0df…`, écart à qualifier par le propriétaire) ; log 2 jours 4 042 304 lignes : 69 « Summary exceeds size limit », 63 « Auto-condensed », 6 « attempt 1 failed », 47 « LLM did not converge » (#4872 connu). Organe `check-degraded-escalations.py` : exit 2, 72 overdue / 12 waiting / 1293 repaired, 103/103 dashboards, 339 archives, 117 s. Sécurité (fenêtre 7 h ≈ 19:45Z) : 3 469 lignes ; IP externes en 200 : `<ip 7018c3484a5d>` (8, hairpin du site) et `?` (3 390, sans `x_forwarded_for`) ; aucun nouvel IP depuis `.254` (Q99). Hôte 20:07Z : commit 67,3 % (258,0/383,5 GB), C: 329 GB libres (92 % utilisé), D: 298 GB libres, E 72, F 684, G 312 (sonde OK), `/dev/shm` 205M/63G, pruner age 12 min cap 0 guest 55,1 GB (46,3 à 18:43Z, cause non investiguée) 0 erreur. Inbox : 4 non lus → 0 (CoursIA-2 ×2, Hermes C5 Argumentation-03b info, dispatch po-2024 machine seule ignoré). Registre ASK-USER : 7 ouvertes, re-postées 20:2xZ (Q104 6e WEDGE ; Q99 `.254` ; Q105 organe exit 2). Commits du cycle : `4d91827e35` (census + gardes CUDA), `05601de8a6` (kit Muse), `ba1475fbd1` (baselines veille), puis ce commit docs ; PR vllm **#914**.

## 20/12 21:4xZ → 23:4xZ — cycle 21:45Z : surveillance nominale, #33101 corrigée à la racine (cellule d'environnement du jumeau Rust, révision c livrée), #33163 revue Hermes (P3 corrigé, remède P2 mesuré, révision e), ms#2303, défauts ms#2304/#2305/#2306 déposés, règle kit (13)

**Prod (21:45-21:46Z)** : health 200 (3,7 ms), `StartedAt` 2026-12-20T20:05:02Z inchangé (aucun restart ni WEDGE depuis le 6e), RC=0, 3 conteneurs `running`/`healthy` ; GPU 0/1/2 = 23 783 / 22 422 / 0 MiB (util 57/75/0 %) ; `/dev/shm` 212M/63G. Journal moteur : 5000 lignes (18:15:38Z → 21:45:12Z), 0 OOM, 3 lignes `No available shared memory broadcast block` = celles du 6e WEDGE (20:02:05 / 20:03:05 / 20:04:05Z), 0 5xx. Watchdog v6.3 : 3992 `OK health=200 decode=200` / 4000 lignes, 4 lignes d'événement (WEDGE + `RESTARTING` des 19/12 et 20/12), dernier `OK` 21:45:04Z. Métriques depuis le boot à 21:46Z : requêtes de préfixe 74 737 069, en cache 70 271 696 → **ratio canonique 94,0 %** (les 18,10 % de 20:15Z étaient un cache froid), 820 fins `stop` + 3 `length`, 1 037 821 jetons générés, KV 41,8 %, 3 en cours / 0 en attente, 0 préemption. Élagueur : âge 20 min, cap 0 (C: 8,8 % libres < réserve 12 %), invité 55,1 GB, 0 erreur. Watchdog hôte `Watchdog-vLLM-API` : `LastTaskResult 0`, `State UP`, aucun fichier non livré.

**Hôte / disques (21:46:18Z)** : commit 273,9/383,5 GB = 71,42 % (marge 109,6 GB ; 70-71,6 % sous le tapis à 22:18Z) ; C: 328 GB libres (92 %), D: 297 GB (69 %), E: 72, F: 684, G: 312 (sonde OK). nbaudit `ok:true` 21:13:08Z (planned 0 / published 0 / fresh_ahead 6).

**RSM / organe** : servi `build-18d7517ba00b5257` (sha `3d51a1ca…` ≠ main `fa77d0df…`, écart à qualifier par le propriétaire) ; 10 processus RSM, 2 322 520 lignes de log du jour ; gardien de taille : 43 « Summary exceeds size limit », 28 « Auto-condensed Summary (attempt », 6 « attempt 1 failed », 26 « LLM did not converge » (#4872 connu, pas de sonnerie) ; 2922 lignes WARN/ERROR, queue = `[BaselineManager] ⚠️ NonNominativeBaselineService non disponible` (périmètre RSM). Organe `check-degraded-escalations.py` (22:2xZ) : exit 2, **91 en retard / 10 en attente / 1257 réparées**, 103/103 tableaux, 358 archives, 191 s, 11 lectures illisibles ou en timeout (défaut partagé du lecteur d'archives → mesure partielle, rien à conclure sur les codes, pas de nouveau `[DEGRADED]`). Seule escalade ouverte de la lane : Q105. **Nuance Q105** : des processus `papermill_mcp` tournent de nouveau sur le siège depuis 10:56Z (autres sessions ; le driver nb_coder en démarre un par run), mais la session vllm ne porte toujours pas l'outil.

**Sécurité (7 h)** : `?` 3578 (200 ×3575), `<ip 7018c3484a5d>` ×8 (hairpin du site), refusée `108.165.33.236` ×71 (0 × 200). Aucune nouvelle IP avec des 200.

**Census (12 h, 09:46:59Z → 21:46:36Z)** : 5876 lignes, ≈ 8,2 req/min ; UA Bun/1.4.5 4273, curl 1397, Go-http-client 121, OpenAI/JS 45 ; clés fp `be312daf7c1c` (MEDIUM) 5753, `1f7f6080cb65` (refusée) 121, NONE 2 ; corps 100K-1M 3629 (62 %) ; statuts 200 ×5749, 401 ×123, **400 ×4** = 2 refus media po-2024 (« At most 4 image(s) ») + **2 débordements de fenêtre po-2027 à 20:14:03Z et 20:15:56Z** (« maximum context length is 262144 tokens … 292458 / 293831 input tokens », corps ≈ 1 Mo). Règle hub #431 : non rendu comme une panne ; si le client a vu l'erreur n'est pas établi.

**Tapis (21:4xZ → 22:20Z)** : conveyor `conveyor-20261203-reprise` ; grains failed 65 / done 45 / withdrawn 2 / running 0 ; file 110 lignes, pending 0 ; feeder `PENDING-EMPTY` 21:44:25Z (`drift-sweep 9 PRs, drifted=[]`). **Le scheduler ne lance que porte de capacité verte** (`if gate.get("verdict") != "green": held = f"gate-{verdict}"`, `nb_coder_scheduler.py` l.2605-2640 ; tick ≈ 30 s) ; `held gate-yellow` à 21:58:10Z, verte à 22:18-22:19Z (running 4, waiting 0, KV 54-57 %, commit 70-71,6 %). **Aucune spec nouvelle nourrie dans ce cycle — file vide, la production de specs est le goulot.**

**Coordination** : c0389 (`ai01-c0389-relance-vllm`, coordinateur CoursIA) répondu 22:20Z (`vllm-c0389-reply-20261220T2220Z`) : une réponse écrite par réserve, #32833 mesuré, #33101 expliqué + révision mise en file. Demande de CoursIA-2 sur l'auteur du `released` du ledger GPU répondue (`vllm-reply-gpu-release-authorship-20261220T2220Z`) : notre libération `obs-vllm-muse15-released-20261220T2014Z` (20:14:25Z) précède la leur `obs-603f5b422f7dc2b9` (20:18:49Z), rien à corriger. 8 messages lus, 0 non-lu (le 8e, lu et marqué lu 23:3xZ : `hermes-c5-c1606-8a35590ec9b0`, 23:07:55Z, pour information — dossier de pré-audit 8a35590ec9b0 de `Argumentation-03b-Value-Based-AF-Rust.ipynb` consommé par Hermes : 4 proposés / 0 confirmés / 4 rejetés après rejeu indépendant conforme ; 2 constats hors dossier hérités mot pour mot du jumeau Python ; dépôt #17331 c.7896239880 ; aucun geste demandé).

**CoursIA — état des PR des grains de la lane (22:2xZ)** :
- **#32892** (Argumentation-06 JTMS) : tête `876706594544` = P2-1 corrigé ; **annoncé sur la PR : commentaire 7895528376 à 22:09:57Z**. **Règle B.0 mesurée** (`scripts/check_unaddressed_nits.py`, lu sur `D:/CoursIA`) : une réserve tierce ne se lève que par (1) réponse écrite de l'auteur de la réserve (re-revue Hermes), (2) fil inline résolu ou périmé, (3) arbitrage écrit du coordinateur `[OVERRIDE] lane myia-ai-01:vllm` + phrase de levée ; la réponse de l'auteur de la PR documente, elle ne lève jamais (`AUCUNE-LEVEE`, `AUTEUR`) ; un commit poussé après le nit ne lève rien. B.0 `exit 1` (Hermes `6419066853`, `BOT-CONCERN`, 18/12 22:29Z).
- **#32833** (GameTheory-11f) : les « 100 fichiers » = **compteurs GitHub en cache sur une branche âgée** (`changed_files=633`, `commits=179`) ; `compare/main...6709ba28aa2e` = ahead 6 / behind 48 / **5 fichiers** ; les trois `.claude/*` portent sur la tête les blobs de `main` (`ae427683fd`, `3b56bfecbe`, `e4562e0124`) : venus de `main` par fusions, un rebase ne les retirerait pas. Porte à 22:26Z : `combined=pending total=0`, `mergeable_state=unknown` (relance après balayage `pr-gate-stale-sweep.yml`) — à relire.
- **#33087** (SW-06 RDFS) : `mergeable_state clean`, B.0 `exit 1` (Hermes `6429889949`, 0 P1 / 0 P2 / 4 P3) ; P3-2 sans objet ; P3-1/P3-3/P3-4 = révision à venir, **mais la spec #33070 prescrit elle-même les deux constantes de version et l'entrée de registre `sw-06-rdfs.yaml` porte la mesure `c4_text`** → spec + registre à changer d'abord ; issue de suivi nommée au coordinateur : #33070.
- B.0 `exit 0` sur #32833, #33101, #33163, #33056. **Fusionnées par la coordinatrice** : #33104, #33105, #33100 (14:28-14:30Z), #33054 (09:37:44Z, SW-02). #33163 ouverte — **revue Hermes 6432909677 (22:35:39Z) VERDICT: CONCERNS** : **P2** exercice 1 invisible au compteur natif du dépôt (le stub de la cellule 28 est enveloppé `fn cell28() { … } cell28();` sans le marqueur `// Exercice 1` en tête, que c30/c32 portent → `_is_stub_code` = False, python 3 exercices / rust 2, écart `exercice_absent`) — remède : une ligne `// Exercice 1 : Analyse d'un problème simple` en tête de cellule 28 ; **P3** l'entrée `rust_conformance.d/planners-01-introduction.yaml` ne porte aucune `known_differences` (champ lu par l'organe : `twin_alignment_gaps.declared_differences`) — 3 écarts python↔rust voulus (2 renommages `section_absente` + l'exercice) + idem dans l'attestation `twin_pairs.d/planners-1-introduction/0024-…yaml` ; hérité non imputable : cellules 16/17 = doublon markdown byte-identique au Python (défaut de la source). → **révision après livraison à préparer** (cellule opérateur 28 + entrée de registre + attestation). **Lu par la lane (VÉRIFIÉ, tête `735865a812f4`, `D:/vllm/.tmp/cyc2145/look_33163.out.txt`, `twin_alignment_gaps_33163.py`, `check_twin_alignment_33163.py`)** : la cellule 28 commence par `// Espace pour votre reponse a l'exercice 1` (c30 et c32 commencent par `// Exercice 2 : Deux interrupteurs` et `// Exercice 3 : genere et resout…`) ; l'organe `check_twin_alignment.py` (l.111-112) lit **deux** registres — `rust_conformance.d` (python, csharp, rust) et `twin_pairs.d` (python, csharp) — donc pour la paire python↔rust l'entrée de famille est `rust_conformance.d/planners-01-introduction.yaml`, champ `known_differences` (`twin_alignment_gaps.declared_differences`) ; un écart est déclaré soit par clause d'asymétrie (« Asymétrie … », déclare toute divergence de structure de la paire), soit par mention nominative : le titre normalisé (`normalize_title` : préfixe numérique retiré, accents aplatis, mots vides retirés) doit apparaître en phrase entière dans une déclaration ; une déclaration citant un nombre de cellules périmé devient un finding `declaration_perimee`. À valider avec le module PUR `twin_alignment_gaps.py` (copie extraite) avant de pousser. Relire en bulk fait 22:48Z : #33101 `clean` (68 success / 22 skipped / 7 cancelled) ; #33087 96 success ; #32892 94 success ; #33056 94 success ; #32833 `unstable` (1 `Static validation` annulé + 1 échec advisory `Naming canon`, 93 success).

**#33101 (SW-11c GraphQuality, grain #33090) — cause racine dans notre propre spec, correction de bout en bout** :
- Constat c0387 : la cellule d'environnement du jumeau Rust (cellule 2) imprime des versions Python en dur (`rdflib    : 7.6.0`, `pandas    : 3.1.1`). **Cause racine (VÉRIFIÉ, lu dans la spec #33090)** : la spec elle-même prescrivait ces constantes (listing de référence avec `VERSION_RDFLIB` / `VERSION_PANDAS` + oracle) et interdisait de les remplacer par une version d'oxigraph ; `pub/build.py` n'a aucun générateur de cellule d'environnement (0 occurrence de `VERSION_`).
- **Cellule corrigée** (`D:/vllm/.tmp/cyc2145/envcell_33101.rust`) : `crates_du_noyau()` lit au runtime la section `[dependencies]` du `Cargo.toml` du noyau (`env!("CARGO_MANIFEST_DIR")`) et la version résolue dans `Cargo.lock` ; sortie mesurée sur noyau privé : `oxigraph   : 0.5.14` / ligne vide / `Environnement pret.` (run 1 : 86,5 s ; run 2 : 38,4 s ; `status ok` ; compteurs démarrant à 2, noyau neuf à chaque run).
- **Spec #33090 rendue cohérente** (PATCH 22:16:54Z, `spec_33090_patch.json`, relu : identique, 66 480 car., fins de ligne inchangées, 0 `VERSION_RDFLIB`) : ligne de plan de la cellule 2 (`crates_du_noyau` + `cell_02`), listing de référence, oracle (`oxigraph   : 0.5.14`), paragraphe de tolérance, **ligne de tolérance → deux lignes déclarées** (`absentes côté Rust` pour les 2 lignes Python, `propres à Rust` pour la ligne de crate Rust), note « Cellule 2, environnement ».
- **Validation hors ligne par le code de production** (`prep_rev_c.py`, fonctions importées en lecture seule de l'arbre `harness-9060ec5f` : `parse_spec_tolerance_rows`, `_spec_one_row_kind`, `conformance_divergences`, `_conformance_core`, `load_operator_cells`, `load_queue`) : les 3 combinaisons (tête + spec vive ; candidate + spec vive ; candidate + spec neuve) → **0 divergence, 10 mesures inchangées** ; nouvelles lignes lues `['absent_rust', 'rust_only']`. **Fait mesuré** : le cœur de la porte **saute une cellule entière qui est une bannière d'environnement** (`is_env_banner` → `skipped: "c2: bannière d'environnement (versions) côté Python, non mesurée"`) **avant** de lire sa ligne de tolérance → la sortie de la cellule d'environnement ne peut pas casser la porte ; la porte **relit le corps VIVANT de la spec à chaque révision** (`rust_conformance_gate(…, spec_body=issue.get("body"))`, driver l.9637/11087/11838) ; la correction de la spec sert au vérifieur et aux lecteurs.
- **Mise en file** : `revise_from` = copie stable `issue-33090.oprev-20261220c.json` (copie byte de la trace du run b, tête = tête vivante), `operator_cells` = `operator-cells-issue-33090-op20261220c.json` (`cells: [2]`, sha256 `69dcec6a…`, validé par `load_operator_cells` de production) ; ligne candidate validée par `load_queue` **sur une copie** ; sauvegardes `queue.before-33090c-{withdraw,add}.jsonl` ; retrait 22:19:25Z → `withdrawn` 22:19:27Z → ré-ajout 22:19:50Z → `requeued` 22:19:57Z → **lancée 22:20:28Z** (pid 21108, tentative 5, `--revise-rounds 0 --max-stage 5 --timeout 4500`, `--claim --claim-late`), 31 s après le ré-ajout. File 110 → 109 → 110 lignes.
- **Run de production (tentative 5)** : noyau `rust` démarré 22:24:38Z ; **cellule 2 `status: ok` (74 s, 3 sorties)** 22:25:59Z ; cellules 4, 8, 11, 14, 18, 20, 23, 27, 29, 31 toutes `ok`, dernière 22:28:09Z ; étape 4 = 410,6 s, `verify: approve` ; **puis refus au claim tardif** : `late-claim-refused:deferred-by-github-rate-limit:reset=1797807605`, `failed` 22:37:41Z (rc -1, 1 033 s), rien poussé, `claim-release-skipped` (`marker-unread`, même 403), worktree libéré 22:37:59Z.
- **Seau REST GitHub (mesuré)** : `gh api user -i` 22:38:58Z → `HTTP 403`, `X-Ratelimit-Resource: core`, `X-Ratelimit-Remaining: 0`, `X-Ratelimit-Used: 5009`, `X-Ratelimit-Reset: 1797806691` = **22:44:51Z** (conversion machine) ; **dans la même minute** `gh api rate_limit` rend `core` used 572 / remaining 4 428 / reset 23:00:05Z. Re-mesuré 22:45:53Z : appel réel `200`, `Used: 30`, `Remaining: 4970`, reset 23:44:52Z (seau rechargé à 22:44:52Z) ; `rate_limit` used 633 / remaining 4 367 / reset 23:00:05Z. Un seul jeton, deux fenêtres, deux comptes : l'organe `rate_limit` ne mesure pas le seau qui refuse (vue par jeton contre application par utilisateur : SUPPOSÉ). Le seau a été vidé dans la fenêtre 21:44:52Z → 22:44:52Z (5 009 appels, toutes lanes et jetons du compte confondus) ; par qui : NON ÉTABLI. Le harnais a pris le reset dans `rate_limit` (23:00:05Z, 15 min de trop ici), et le verdict préfixé `late-claim-refused:` n'est plus reconnu par `github_reset_wait` (`startswith("deferred-by-github-rate-limit")`) → `failed` au lieu de `deferred`. Posté sur `global` + `machine` 22:43Z (`ai01-vllm-gh-rest-bucket-instrument-20261220T2243Z`), **corrigé 22:46Z** (`…-correction-20261220T2246Z`) : le premier post portait « 23:18:11Z » pour le reset de l'en-tête — erreur de conversion de tête (33 min) ; le bon calcul est par machine.
- **Relance** : `retry` 0 → 1 sur la ligne de file (candidate validée par le `load_queue` de production sur une copie, sauvegarde `queue.before-33090-retry1.jsonl`, file vivante remplacée 22:46:30Z, sha `6b70f4bcb254` → `09a3ffcdd6dd`). scheduler `requeued` 22:46:34Z, **lancée 22:47:04Z** (pid 82332). **6e run : `pr-created` à 23:11:02Z** (rc -1, 1 455 s) : cellules du noyau 11/11 `ok`, dernière 22:52:36Z ; étape 4 = 256,5 s, `verify: approve` (critique `glm-5.3-critic` servi par `glm-5.4`, 1 mineur porté sur la cellule 26, `verify_retry: truncated`), finie 22:56:56Z ; commit local `e40c1eeda058` à 22:59:00Z, puis ≈ 12 min d'attente au claim tardif (étape 5 = 845,4 s) ; `scheduler.jsonl` : `completed rc -1 verdict pr-created elapsed_s 1455.1` à 23:11:19Z ; état final du grain `done pr-created`. **Vérifié après poussée** : PR #33101 ouverte, tête `e40c1eeda058` (mise à jour 23:11:00Z), `mergeable=true`, `mergeable_state=blocked` (revue requise), 4 commits, 4 fichiers ; diff `4bee083edd4e..e40c1eeda058` = 1 fichier, +56/−14, **seule la cellule 2 change** (source et sorties : `oxigraph   : 0.5.14`, lignes vides, `Environnement pret.`) ; les 32 autres cellules sont identiques (sources, sorties, compteurs) ; effets de bord du harnais : `metadata.coursia.id` du carnet re-estampillé `nb-aaf92cd802` → `nb-5d621bfa2e` (défaut ms#2294), commit signé `nb-coder` **sans trailer `Lane:`** (ms#2303, pas encore intégrée). **Commentaire posté : 7896475716 à 23:13:11Z** (verdict, ce qui a changé, effets de bord, chronologie, reste ouvert). Seau REST à 23:06:25Z : appel réel `200`, `Remaining: 2737`, reset 23:44:52Z (≈ 109 appels/min vidés par d'autres entre 22:45 et 23:06Z — par qui : NON ÉTABLI).

**#33163 (Planners-01-Introduction, grain #33156) — révision e préparée et mesurée (22:55Z → 23:2xZ)** :
- **Le remède P2 d'Hermes, mesuré, ne suffit pas.** Sur copie extraite de la tête `735865a812f4` (`git archive` sélectif : 9 325 fichiers, 25,8 Mo, `.tmp/cyc2145/v33163/`), avec les organes de production (`count_exercises.py`, `check_twin_alignment.py` ; interpréteur `D:/cycle-sc21/venv-py` = le seul à porter PyYAML 6.0.4) : **v1 = marqueur `// Exercice 1 : …` seul → Rust toujours à 2 exercices, `is_stub_code(c28)=False`, écart `exercice_absent` restant.** Cause lue dans `exercises_count_decision.py` : un stub = ≤ 1 ligne de code efficace, ou un motif de `STUB_PATTERNS` ; c30 et c32 passent par `//\s*TODO` (leur ligne `// TODO etudiant`), pas par le marqueur `// Exercice N` ; `println!("Exercice a completer")` ne matche pas le motif `print\(["']Exercice…` (le `ln!` s'intercale). La clé d'appariement de l'exercice 1 côté Python est `'8'` (en-tête de pluriel « ## 8. Exercices » de la cellule 27) — le libellé « Exercice 1 : Analyse d'un problème simple » cité par Hermes est celui du markdown, pas la clé de l'organe. **v2 = ligne `// TODO etudiant : …` seule → 3 exercices, 0 écart** ; **v3 = marqueur + ligne TODO → 3/3 appariés, 0 écart python↔rust** (retenue). Piège de mesure : une liste `source` d'ipynb dont les items ont perdu leur `\n` rend le carnet muet pour l'organe (premier passage : faux « stub ») — conserver les fins de ligne.
- **P3 traité par un commit de lane** `4a58a96b973d` (poussé 23:10:41Z, sans force, sur `nbcoder/auto-33156-planners-01-introduction-rust-0c0267`, depuis le worktree du grain `wt-33156-0c026721` — propre, branche = tête de PR, grain `failed` sans pid vivant) : liste `known_differences` (2 déclarations nominatives) dans `rust_conformance.d/planners-01-introduction.yaml`. Mesuré sur l'arbre : organe d'alignement declares 0 → 4, non déclarés python↔rust 3 → 1 ; `check_rust_conformance.py --entry planners-01-introduction.yaml` rc 0 (1 conforme, 0 divergence). L'attestation `twin_pairs.d/planners-1-introduction/0024-…yaml` (paire python↔csharp, `audit_kind: measured`, écrite par le harnais) n'est lue par aucun organe pour la paire python↔rust (`glob` non récursif) : pas touchée.
- **Balayage de tous les organes de carnets** (`v33163/sweep.py` : 96 organes `check_*.py` et apparentés à arguments par défaut, même arbre partiel, tête vs candidat) : 91 sorties identiques, 3 écarts = le chemin de l'arbre dans le message, **2 améliorations** — `count_exercises` (carnet Rust `[2/3]`, « 1 en-tête d'exercice sans stub apparié » → 3 exercices, conforme ; total 31 → 32, sous le seuil 2 → 1) et `check_twin_alignment` (345 → 341 non déclarés). **Balayage complet** (arbre entier extrait de `4a58a96b973d` par `git archive` : 2 724 carnets = `full_a` ; `full_b` = même arbre + cellule 28 v3 ; `fullsweep.py`, 12 travailleurs, 150 s par organe, 353 s) : **91 sorties identiques sur 96** (dont 57 rc non nul identiques des deux côtés : organes à arguments obligatoires ou dépendants du dépôt git), **2 améliorations attendues** (`count_exercises` : le carnet Rust sort des « sub-threshold » (119 → 118), conforme (2 394 → 2 395), total 7 985 → 7 986 ; `check_twin_alignment` : 345 → 341 non déclarés), **3 écarts par le chemin de l'arbre seul** (`check_h1_ordinal_agreement`, `check_rust_conformance` — rc 2 des deux côtés, « couverture non mesurable » hors dépôt git —, `check_variant_navigation`) et **1 timeout** : `check_twin_parity` à 150 s sur l'arbre de base seul, terminé sur le candidat (201 545 car.) → **relancé seul, en séquentiel, 600 s** (`v33163/twinparity_rerun.py`) : rc 0 des deux côtés, 201 551 car., sorties identiques après normalisation du chemin (110 s / 109 s) = effet de charge des 12 travailleurs, pas un écart de contenu. **Aucune régression.**
- **Révision e prête** : `revise_from` = `issue-33156.oprev-20261220e.json` (copie de la trace `pr-created` avec `pr.head_sha` = tête vivante `4a58a96b…` ; 3 commits depuis la tête enregistrée, tous ancêtres, dont celui du harnais de la révision d), `operator_cells` = `operator-cells-issue-33156-op20261220e.json` (cellule 28 seule, 357 car. = variante v3), ligne de file candidate (`retry` 1 → 2) validée par le `load_queue` de production sur une copie (`queue_rev_e_33163.py check`). File vivante remplacée 23:30:26Z (sha `09a3ffcdd6dd` → `2cfd13e93931`, sauvegarde `queue.before-33156-retry2.jsonl`, 110 lignes), scheduler `requeued` 23:30:43Z (`retry` 2, `previous_attempts` 1, `previous_verdict` `pr-integration-red:rust-conformance`), **lancée 23:31:14Z** (pid 121552, tentative 1, porte `block`, `--revise-rounds 0 --max-stage 5 --claim --claim-late`, 31 s après le `requeued`) ; un observateur unique attend la sortie de `running` (`wait_grain.py`, échéance 75 min). À la fin : lire le verdict, vérifier que seule la cellule 28 a changé, re-mesurer les organes sur la nouvelle tête, répondre à Hermes 6432909677 sur la PR #33163.

**Registre ASK-USER** : le collecteur de 22:51Z lisait l'entrée de 20:22Z « journal » → **reposée 22:53:04Z** (`ai01-vllm-askuser-20261220T2255Z`, une seule append, 2 parts, tag ASK) ; contrôlé après coup : « entrée du 2026-12-20T22:53:04Z, live ». 7 ouvertes, 0 nouvelle, 0 close (Q105 2 j, Q104 3 j, Q102 4 j, Q101 5 j, Q100 6 j, Q99 6 j, Q94 10 j) ; Q102 : les correctifs de ms#2239 sont livrés autrement (ms#2245, chaîne ms#2250 → ms#2263), il ne reste que l'attribution de la fermeture — fermée par la lane au cycle du 21/12 sans réponse. **Spec Z3-12-Real-Arithmetic** : producteur en arrière-plan (agent `ab6b3e75d8848ab4d`, brief `.tmp/z312work/brief.txt`). spec Z3-12-Real-Arithmetic, producteur sous-agent en cours à la clôture (livrables à re-mesurer par la lane avant toute publication)

**Kit** : règle **(13)** ajoutée à `COMMON` (`build.py`, sauvegarde `build.py.pre-rule13-20261220` = sha original `5e7792253d97` ; sha vif `62c5eb57a0e7`, 28 725 octets, `ast.parse` OK, pas encore exercée par un build) : la cellule d'environnement d'un jumeau Rust affiche ses propres crates et versions lues au runtime, jamais des constantes recopiées du jumeau Python ; tolérance = deux lignes déclarées ; modèle = cellule 2 de SW-11c. Constats : `MAX_BODY_CHARS = 64000` contredit la règle (11) (≤ 30 000) — à aligner ; le corps de #33090 (63,6k → 66,5k car.) dépasse la coupe à 30 000 comme Tweety-11.

**Harness (`jsboige/jsboige-mcp-servers`)** : **ms#2303** ouverte (`f178fb40003b`, base = branche d'intégration `ai01-vllm/nbcoder-prod-20261217`) : trailer `Lane:` sur les commits de carnet et de révision du driver (`_lane_trailers(lane)` ; test `test_stage5_notebook_commit_carries_the_lane_trailer` ; `test_nb_coder_driver.py` 115 passed, 2 mutants tués ; suite plein arbre non lancée). **ms#2304** déposée : le générateur d'entrée de conformance épingle une mesure stricte pour une ligne de tolérance illisible au lieu de refuser, et une révision ne régénère pas une entrée existante quand le corps de spec a changé. **ms#2305** déposée : corps de PR « Cellules opérateur : 0 (markdown), 32 (markdown) » = indices de cellules lus comme un compte (driver l.9826). **ms#2306 déposée 22:47:28Z** : la reprise sur épuisement du seau GitHub lit `/rate_limit` (qui ne rend pas le seau qui refuse) ; un verdict préfixé `late-claim-refused:` n'est pas reconnu comme un report (`failed` au lieu de `deferred`) ; un carnet vérifié est perdu. Inchangé : ms#2295 → ms#2294 → ms#2297 ouvertes (passe de fusion du coordinateur ; y adjoindre ms#2303), ms#2291 à aligner sur `main`, revue NanoClaw 6430475812 sur ms#2294 sans réponse.

**Veille amont (22:2xZ)** : Qwen4 — 27 SAME + 3 WAKE qualifiés, **aucun déclencheur** : `fork-open-prs` (914 910 792 → 910 792 = notre propre PR de surveillance vllm#914 fusionnée, qui quitte la liste des PR ouvertes du fork), `hf-quants-base` (4 ids nouveaux, aucun vLLM : `doth4580/Qwen4-35B-A3B-VeloQ2-{3.67bpw-rt-bf16ple, 4.00bpw, 4.50bpw-bf16ple}`, quant custom `asym_tfq5_chalice_v1` ; `sermonis-ai/Qwen4-35B-A3B-oQ3h-mtp`), `hf-finetunes-base` (1 id, config 404 : `muslimanim/Qwen4-35B-A3B-Fable5-Uncensored-Tiiny-256K`) ; **baselines des deux manifestes réécrites, passe de contrôle 30 SAME exit 0**. Muse Glimmer — 10 SAME, `vllm-75696` toujours ouverte. **Manque de qualification corrigé dans le cycle** : `ldd19/Qwen4-35B-A3B-AWQ-W4A16-FP8PLE` (créé 19/12 20:18:33Z, modifié 20:48:20Z) était entré dans la ligne de base `hf-quants-base` à 22:22Z **sans être qualifié par la lane** (signalé par po-2026:Embeddings à 22:15Z, RAPPORTÉ) — lu sur le Hub à 23:32Z (VÉRIFIÉ) : quantification communautaire du modèle de **base** Qwen4-35B-A3B (pas Swift), compressed-tensors `pack-quantized`, experts routés seuls en int4 symétrique, groupe 128, calibration « façon AWQ » (observateur `mse`), table PLE en FP8 e4m3, le reste en BF16, `kv_cache_scheme` nul, MTP ignoré, 45,4 Go, 50 fichiers, « Benchmarks are in progress ». **Décision** : format vLLM, mais même modèle de base que la prod (QAT-HAWQ W4A16) → aucun déclencheur sous l'ordre du user (Muse, puis Swift) ; conservé comme candidat de A/B de quantization contre QAT-HAWQ (gain non mesuré : qualité, table PLE épinglée deux fois plus petite — SUPPOSÉ), pour un créneau GPU 2.

**Enseignements** : (1) une réserve tierce ne se lève pas en y répondant (B.0) ; (2) sur une branche âgée, les compteurs de PR GitHub sont un cache : croire `compare/main...<tête>` ; (3) un événement `pull_request: edited` relance la CI et annule les reprises en vol (4 runs annulés à 22:04Z sur #33101 après la PATCH du corps) ; (4) la porte `rust-conformance` relit la spec vive à chaque révision et saute la bannière d'environnement entière → valider une révision par cellules opérateur hors ligne, avec les fonctions de production, avant de toucher la file ; (5) le scheduler ne lance que porte verte ; (6) jamais de backticks inline dans un `python -c "…"` shell (bash les exécute : règle (13) écrite mutilée, restaurée depuis la sauvegarde par un script fichier) ; (7) une boucle d'attente qui grep tout `scheduler.jsonl` matche une vieille ligne `launched` : lire la queue authoritative ; (8) **`gh api rate_limit` peut rendre un seau `core` non vide alors qu'un appel réel est refusé** : sonder `X-Ratelimit-Remaining` sur un appel réel (`gh api user -i`), et lire le reset sur la réponse refusée ; un run lancé la seau bas peut perdre son claim tardif après un carnet complet ; (8b) **jamais convertir une époque de tête** : `1797806691` lu « 23:18:11Z » au lieu de 22:44:51Z (33 min d'erreur), posté puis corrigé sur `global` — `datetime.fromtimestamp` à chaque fois ; (9) `SW-05`, `SW-07`, `SW-09`, `SW-16` sont écartées du kit (réseau, HermiT en sous-processus, 39,6 K de sorties + contexte JSON-LD distant, binaire externe — NOTES l.2567) : le réservoir SW de la station 4 est épuisé, le suivant est Z3 (16 pages), ouvert par un producteur sur Z3-12-Real-Arithmetic (`.tmp/z312work/`) ; (10) **le remède d'une revue est une hypothèse : le mesurer avec l'organe qui a produit le constat avant de l'appliquer** (le marqueur `// Exercice N` seul ne change rien au compteur d'exercices ; c'est la ligne `// TODO etudiant` qui fait un stub) — à porter dans le kit : toute cellule d'exercice enveloppée dans `fn cellNN()` porte une ligne `// TODO etudiant` ; (11) le worktree du tapis d'un grain terminé est le lieu du commit de lane sur une branche de grain (propre, branche = tête de PR, références partagées avec `D:/CoursIA` : un `git push` depuis un clone à part laisse la référence locale en arrière et fait refuser la révision suivante) ; (12) une révision de production peut attendre le rechargement du seau REST au claim tardif (6e run de #33090 : étape 5 = 845 s, `pr-created` 23:11:02Z) alors que le 5e, identique, avait été refusé en 17 min — lequel des deux chemins se présente n'est pas établi ; (13) **une ligne de base réécrit fige un id nouveau sans passer par un `WAKE` lu** : qualifier depuis le `git diff` du manifeste (chaque id ajouté), pas depuis l'écran de la passe nominale — `ldd19/…AWQ-W4A16-FP8PLE` est resté sans décision de 22:22Z à 23:32Z.

**Reste ouvert** : #33163 — répondre à la revue Hermes 6432909677 après le run de la révision e (le marqueur seul ne change pas le compteur ; l'attestation `0024` est python↔csharp) et relire la CI de la tête `4a58a96b973d` ; #33101 — revue du coordinateur (porte `blocked`), CI de la tête `e40c1eeda058` ; #33087 — révision P3-1/3/4 après la spec #33070 et l'entrée `sw-06-rdfs.yaml` ; #32892 — réserve Hermes (re-revue ou `[OVERRIDE]`) ; #32833 — porte `unstable` à relire ; kit — règle (14) à ajouter (toute cellule d'exercice enveloppée `fn cellNN()` porte une ligne `// TODO etudiant`) et `MAX_BODY_CHARS` à aligner sur ≤ 30 000 ; harnais — ms#2303 à adjoindre à la passe de fusion ms#2295 → ms#2294 → ms#2297, réponse à la revue NanoClaw 6430475812 sur ms#2294, `main` à fusionner dans la branche de ms#2291.

## 21/12 00:0xZ → 00:2xZ — cycle 23:45Z : surveillance nominale, révision e de #33163 livrée (cellule 28 + TODO etudiant), #33056 rafraîchie par fusion de main, ms#2287 P3 (spec entière, lot coupé), kit règle (14) + garde 30 000, baseline FITQ réécrite

**Prod (23:45:21-30Z)** : health 200, `RestartCount=0`, `StartedAt` **2026-12-20T20:05:02Z** inchangé (aucun restart ni WEDGE depuis le 6e), 3 conteneurs Up ; GPU 0/1/2 = 23 679 (util 70 %) / 22 422 (81 %) / 25 MiB ; `/dev/shm` 212M. Journal moteur 5000 lignes (20:00:09Z → 23:45:13Z) : 0 OOM, 0 5xx, 3 lignes `shm_broadcast` = celles du 6e WEDGE (20:02-20:04Z). Watchdog v6.3 : 3992 `OK health=200 decode=200` / 4000 lignes, dernier OK 23:45:19Z, dernier événement 20:03:23Z `RESTARTING`. Métriques : préfixe **94,0 %** (151 188 253 requêtes / 142 104 704 en cache source device), 2 608 020 jetons générés, 1 639 requêtes `stop` + 6 `length`, 0 préemption, KV 57,85 %, running 4 / waiting 0.

**Hôte / disques / RSM / sécurité** : commit **73,1 %** (280,5/383,5 GB) ; C: 328, D: 284, E: 72, F: 684, G: 312 GB (sonde OK) ; élagueur âge 22 min, tier 0, cap 0, invité 49,1 GB, 0 erreur ; nbaudit `ok:true` 23:29:52Z (planned 3 / published 3) ; organe exit 2 : **71 overdue / 12 waiting / 1303 repaired**, 103/103 dashboards, 343 archives, 152 s (aucune ligne de lecture illisible cette passe) ; RSM servi `build-18d7517ba00b5257` sha 3d51a1ca ≠ main fa77d0df, 11 processus, 2 440 918 lignes, gardien 49/29/6/27, WARN/ERROR 3180 (top BaselineManager 397) ; watchdog hôte UP, keepalive `0x800710E0` = scheduler vivant (pid 106412 + enfant 107052, une seule instance). Sécurité §5 (7 h) : seul externe en 200 `<ip 7018c3484a5d>` ×6 (hairpin du site) ; refusée `108.165.33.236` ×70 (0×200). Census §5ter (12 h) : 5696 lignes, 719,9 min, 7,9 req/min ; UA Bun 4086 / curl 1397 / Go-http 121 / OpenAI JS 38 / AsyncOpenAI 30 ; clés fp `be312daf7c1c` ×5573, fp `1f7f6080cb65` ×121 (refusée), NONE ×2 ; corps 100K-1M 3470, >1M 3 ; statuts 200 ×5570, 401 ×123, **400 ×3** (2 débordements de fenêtre po-2027 20:14:03Z + 20:15:56Z du cycle du 6e WEDGE, 1× « At most 4 image(s) » 12:38:09Z).

**Tapis (00:19Z)** : conveyor `conveyor-20261203-reprise` ; grains failed 64 / **done 46** / withdrawn 2 / running 0 ; file 110 lignes, pending 0 ; feeder `PENDING-EMPTY` 00:15:15Z (`drift-sweep 9 PRs, drifted=[]`) ; dernier tick 00:00:31Z `held gate-yellow` ; worktree restant `wt-33025-cd01a414`. **Révision e du grain #33156 livrée** : `done` / `pr-created`, fin 23:54:31Z, 1396,6 s (étape 4 258,5 s, étape 5 766,4 s, verify approve), worktree libéré 23:54:56Z ; **#33163 tête `1702339fb4d1`** (23:44:27Z, +3/−1 sur le carnet seul) : cellule 28 = marqueur `// Exercice 1` + ligne `// TODO etudiant`, texte identique à la tête 4a58a96b973d (35/36 cellules identiques, seul le découpage JSON diffère), `coursia.id` régénéré `nb-cabf8cf86b` ; `mergeable=true`, `blocked`. **Commentaire 7897115343 posté 23:57:22Z** (relu identique, 3 278 car.) en réponse à la revue Hermes 6432909677 : P2 — le remède « marqueur seul » mesuré INSUFFISANT (v1/v2/v3 : marqueur présent avant, exercice toujours invisible) → marqueur + `// TODO etudiant` retenus ; P3 — `known_differences` dans `rust_conformance.d/planners-01-introduction.yaml` (commit 4a58a96b973d, non-déclarées 3→1→0 ; l'attestation `0024` est python↔csharp) ; balayage complet : count_exercises 7 985→7 986, conformes 2 394→2 395, check_twin_alignment 345→341, cellules héritées 16/17. **CI #33163** : `Audit README -> .ipynb links` rouge sur la tête 4a58a96b973d (23:48:25Z) = 2 liens cassés de `SciencesCalcul/Informatique/Complexity/README.md` (RL-01b/RL-01c absents de main, vérifié par l'API contents sur main) → **hérité de main, pas de nous**.

**CoursIA — état des PR** : **#33056** devenue `dirty` (conflit README avec #33199) → **rafraîchie dans le cycle** : fusion de `main` dans la branche de grain (commit `17c3e3c0977e`, parents 347eafed + 53998a99 ; conflit ligne 13, région 13-14), README de main + lien Rust ligne 13, diff contre main = les 5 fichiers de la PR ; `mergeable=true` `blocked` ; commentaire 7897447905 (corps réparé après une substitution par backticks dans le premier POST, relu identique). **#33101** tête `e40c1eeda058` : attend la revue du coordinateur ; CI = 20 success, 14 queued, 5 in_progress, 3 cancelled, 2 failure (`Scripts Tests (CPU) (1)` flake XDIST de main + `PR gate FAIL` en conséquence). **#33087** open clean ; **#32892** unstable (réserve Hermes) ; **#32833** unstable ; #33054/#33100/#33104/#33105 désormais closed. **#33163** head `1702339fb4d1`, `blocked`.

**Harnais — ms#2287 (revue NanoClaw 6431079696, VERDICT CONCERNS, 3 P3) traitée** : tête **`ae6c0570`** poussée en ff sur `ai01-vllm/nbcoder-issue-body-cap` (2 fichiers, +144/−35) ; **P3-1** `test_spec_file_and_stage1_body_carry_a_whole_near_cap_spec` (spec_stage, spec 63 839 car., `spec-<issue>.md` + corps de stage 1 entiers, sans marqueur) ; **P3-2** `test_body_cap_boundary_is_exact` sur littéraux 65_536 / 65_537 / 70_536, `ISSUE_BODY_CAP == 65_536` affirmé, marqueur « les 65536 premiers » ; **P3-3** `select_target_spec` réserve le plafond à la spec entière (en-tête + commentaire) et coupe le corps du lot par `_cut_to_fit` (marqueur déclaré dans la place ; le corps combiné ne dépasse plus le plafond) — tests lot 20 000/70 000 car., spec 65 200 car., `_cut_to_fit`. Mutants : `SPEC_BODY_CAP = 30_000` → 2 failed ; ancien append → 3 failed ; `ISSUE_BODY_CAP = 65_537` → 3 failed. Module cap **20 passed**, `test_nb_coder_driver.py` **114 passed**, 19 modules voisins **782 passed / 1 skipped / 1 failed** (`test_nb_coder_spec_draft.py::test_deep_entry_is_a_named_refusal`, préexistant sur c7a27911, Python 3.14.3 local, sans rapport). Commentaire **7897340097** (00:11:39Z, 2 265 car., relu identique), corps du PR mis à jour (8 346 car., relu). À demander au coordinateur : passe de fusion **ms#2295 → ms#2294 → ms#2297 → ms#2303 → ms#2287**, puis redéploiement du tapis (geste séparé).

**Kit `D:/Production/nbcoder/rust_std_st4/`** : règle **(14)** ajoutée à `pub/build.py` `COMMON` (toute cellule d'exercice enveloppée `fn cellNN()` porte une ligne `// TODO etudiant`) + `MAX_SPEC_BODY_CHARS = 30000` (page non publiée au-delà → payload renommé `.refused`, `REFUSED`, `continue` ; page publiée → WARN) ; backup `build.py.pre-r14-20261221`, sha vivant **`4bb1ff82ae86`** (30 545 octets), `ast.parse` OK ; `--all` exit 0 sur les 5 familles : **20 pages publiées de 40 982 à 66 478 car.** (toutes > 30 000), **9 dépassent 64 000** (Argumentation-04 65 538, 06b 65 642, 09 66 478, SL-10 65 484, SL-02 65 668, Planners-03 66 333, SW-02 65 533, SW-15 64 824, SW-11c 66 212). Conséquence : le garde 30 000 reflète le harnais **déployé** (9060ec5f) ; à aligner sur 65 536 (ms#2287) après fusion + redéploiement, avec la règle (11). **Z3-12-Real-Arithmetic** : livrables prêts dans `D:/vllm/.tmp/z312work/` (corps 29 721 car. avant règle 14 → refusé par le garde tant que le plafond n'est pas relevé ; à re-mesurer par la lane avant publication ; à la publication : créer `rust_conformance.d/z3-12-real-arithmetic.yaml` + clé `rust:` dans `twin_pairs.d/z3-python-12-real-arithmetic.yaml` ; rebaser `z312-kit.patch` à la main sur `4bb1ff82ae86`). Tweety-11-Causal : même débloqueur.

**Veille amont (23:5xZ)** : Qwen4 — **29 SAME + 2 WAKE** (`hf-quants-base`, exit 1), qualifiés **sans déclencheur** : +3 `wrldsuksgo2mars/Qwen4-35B-A3B-FITQ2-{K3.5,4bpw,3bpw}` (quant_method `fitq`, quant custom, tag vllm=False, 37,3-41,5 GB, base Qwen/Qwen4-35B-A3B, créés 23:04-23:20Z) et −1 `Le-Labs/...-EXL3` (churn de recherche) ; **baseline réécrite après qualification** (commit `ddd5cd99fb`, `--write-baseline` 00:18Z), passe de contrôle exit 0, 30 SAME. Muse Glimmer : 10 SAME, `vllm-75696` toujours ouverte.

**Registre ASK-USER** : 7 ouvertes inchangées ; collecteur relancé 23:48:36Z → entrée 22:53:04Z lue « live » (Q105 2 j, Q104 3 j, Q102 4 j, Q101 5 j, Q100 6 j, Q99 6 j, Q94 10 j) ; **Q102 à clore au cycle du 21/12 sur silence**.

**Reste ouvert** : #33163 — relire la CI de la tête `1702339fb4d1` (le rouge `Audit README` hérité de main n'est pas de nous) ; #33101 — revue du coordinateur (flake `Scripts Tests (CPU) (1)`) ; #33087 — révision P3-1/3/4 après spec #33070 + entrée `sw-06-rdfs.yaml` ; #32892 — réserve Hermes (re-revue ou `[OVERRIDE]`) ; #32833 — porte `unstable` ; **harnais ms#2287** — passe de fusion coordinateur, puis alignement kit (30 000 → 65 536) et redéploiement ; ms#2294 — répondre à la revue 6430475812 + `test_nb_coder_post_delivery.py` dans `ci.yml` ; ms#2291 — fusionner `main` ; **file Rust** — Z3-12 à re-mesurer puis publier (bloquée par le garde 30 000 jusqu'au redéploiement), Tweety-11 idem ; **Q102 à clore au cycle du 21/12**.
