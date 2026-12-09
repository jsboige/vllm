# Tapis nb_coder ai-01 — cycle du 28/11 2026 (12:0x→13:0xZ)

Run vivant : `D:/vllm/.tmp/nbcoder/conveyor-20261128` (scheduler PID 9036, harnais épinglé
`D:/vllm/.tmp/mcps-sched` @ `e5b554e36ede`). Le harnais vit dans `jsboige-mcp-servers`
(`servers/sk-agent/harness/nb_coder`) ; ce journal ne porte que **les mesures du siège**.

## Ce que le cycle a mesuré

### 1. La file du tapis était VIDE — le feeder était mort depuis 5 jours

| Lecture | Valeur |
| --- | --- |
| `feeder/feeder.log` (lane-local) | dernière ligne **2026-11-23T19:35:03Z** ⇒ feeder arrêté |
| `conveyor-20261128/queue.jsonl` | **2 lignes** (#28880, MGS-24) |
| grains | #28880 `deferred` (quarantaine RELACHEE, `[CLAIMED]` DEEP de `myia-po-2028:CoursIA` depuis 06:12:53Z) · MGS-24 `deferred` · MGS-27 `withdrawn` |

Le « 0 grain produit » n'était donc pas un défaut du tapis : **personne ne le nourrissait**.
Le feeder mutualisé (`nb_coder_feeder.py`, dans l'arbre épinglé) n'était jamais lancé, et
`pending.jsonl` n'existait pas sur ce run.

### 2. MGS-24 : deux blocages distincts, dont un qui n'est pas de la lane

* **Occupation IMPLICIT** (`deferred-by-claim-implicit-occupation:#28852,#28861`, 9 `deferred`
  sur le run) : la jambe IMPLICIT du garde (`check_lane_claim.py:6127-6204`) **ne lit pas les
  chemins** — une PR ouverte d'une lane tierce qui référence l'issue occupe le grain
  **à toute date** (#26751), même si ses fichiers sont disjoints des `--paths`. Sur une issue
  de **lot**, une seule PR d'un autre grain gèle le lot entier. Rejeu de la commande du
  coordinateur : **`rc=3`** pour la lane, alors qu'il mesurait `rc=0` — même commande,
  écart signalé. Arbitrage du coordinateur (c0180, 28/11 12:33Z) : option (a) — croiser les
  fichiers de la PR occupante avec les `--paths`, **fail-closed** si la liste est illisible —
  **dispatché à `myia-ai-01:CoursIA-2`** ; **la lane vllm ne code rien de ce côté**.
  Le correctif côté harnais (park : occupation garée, lancement remboursé, drain borné) est
  `jsboige/jsboige-mcp-servers#1981` (tête `d3eae92`).
* **Plancher de capacité** (`held capacity-target`, 16 ticks) : `--ramp 4,6,8` ⇒
  `budget = max_active − max(len(active), gate.running)`. Porte **green**, `running = 5,0`
  (KV GPU 88,6 %, trafic de failover MiniMax) ⇒ `budget = 4 − 5 < 0` ⇒ **tous les grains
  retenus**, même si la file était pleine. C'est le comportement voulu : le ramp borne le
  **total** des requêtes moteur, le tapis ne consomme que le mou.

### 3. La réserve se reconstruit, elle ne se rejoue pas

`nb_coder_reserve.py --checkout D:/CoursIA --lane myia-ai-01:vllm --json reserve.json` →
`pool_a` (feuilles ouvertes, non livrées, non tenues) et `pool_b` (pli à déplier). Le
`pending.jsonl` se déduit du `pool_a` : `issue`, `notebook` (cible `-Rust.ipynb` du body),
`source_nb` (jumeau `-Python.ipynb`), `meta_from` (un `-Rust.ipynb` **déjà sur `origin/main`**
— exigé par le driver, `meta-from-not-found` sinon), `claim`, `max_stage` 5,
`repair_rounds` 3. **Schéma fermé** du loader (`ITEM_FIELDS`) : une clé inconnue est refusée
à la charge, pas au run. Le feeder revalide chaque ligne sur données vivantes avant de la
pousser (trap 5) : une ligne fausse est **supprimée**, jamais rejouée.

### 4. Mesures moteur du cycle (12:50→12:55Z)

`health 200` en 4,1 ms · `RC=0`, `StartedAt 2026-11-28T02:03:40Z` (aucun redémarrage) ·
3 conteneurs Up · VRAM 22 483 / 21 404 / 46 MiB (GPU 2 libre) · `/dev/shm` 33/63 Go (le tier
lui-même, pas d'orphelin) · 5 000 lignes de journal moteur, **OOM 0** · watchdog : 2 808 sondes
`OK`, derniers WEDGE en `fail 1/2` (attendu en prefill large) · préemptions **23,0, delta 0**
· **ratio de cache = 90,7 %** (`Σ cached_by_source{device,host,disk}` / `prefix_cache_queries`)
⇒ amortissement des préfixes intact · commit hôte **71,8 %** (275,3/383,5 Go, marge 108 Go) ·
élagueur du tier fs : âge **1 min**, tier 151,3 Go, cap 268,4 Go, 0 erreur, C: 15,3 % libre ·
G: sonde d'écriture **OK** · watchdog hôte : UP, `LastTaskResult 0`, 0 bloc non livré ·
nbaudit : `ok:true`, 0 échec consécutif (dernier passage 12:14:18Z).

### 5. Relance — le tapis est de nouveau nourri, et il attend la place (13:04→13:06Z)

Le harnais est épinglé sur `jsboige-mcp-servers` **`150c2e9`** (fusion de ms#1981, park de
l'occupation IMPLICITE). Épreuves rejouées **sur cet arbre** avant la relance : **1454 passés,
3 skips, 3 erreurs préexistantes** (`test_nb_coder_window_replay` — `semantic_kernel`
incompatible Python 3.14, sans rapport avec le park) et **12/12** sur les tests ciblés
(occupation / implicit / attempts / park).
Deux gestes appris ce cycle, tous deux rejoués tels quels :

* **Le noyau Rust doit être chauffé une fois avec un budget long avant d'appeler le lanceur.**
  Le premier lancement a été refusé par sa propre garde (`Kernel didn't respond in 30 seconds`,
  `exit 3`, rien n'a démarré) ; chauffé à 180 s il répond en **16,7 s**, puis 6,3 s à la
  deuxième tentative. La garde est correcte, elle est fail-closed par construction.
* **`TaskStop` sur le shell ne tue pas le python** : un `nb_coder_scheduler` orphelin a survécu
  au premier arrêt ; l'arrêt se fait sur la **ligne de commande** (`Get-CimInstance` filtré sur
  `nb_coder_scheduler`, `Stop-Process` sur le PID vérifié), puis un recomptage.

État après relance : scheduler **PID 73332** (13:04:04Z) sur l'arbre `150c2e9`, feeder mutualisé
**PID 10492** (13:05:36Z, `--cap 4 --poll-s 60 --bound-s 259200`), file à **5 grains**
(#28880, #27133 MGS-24 génération 3, #27722, #28875, #28944), 0 en vol.
Le feeder a été essayé en **`--once` d'abord** (il a poussé #27722, inflight 1) puis laissé en
daemon ; il a poussé #28875 et #28944 dans le même cycle de 60 s. `drift-sweep 0 PRs`.

**Le tapis tient sur `gate-red`, et c'est la bonne raison** : `waiting > 0` sur deux sondes
consécutives (5 requêtes en file depuis 13:00Z, `kv_gpu_perc` 65-99 %, préemptions **delta 0**),
soit du trafic de failover réel. Le ramp `4,6,8` borne le **total** des requêtes moteur : le
tapis ne consomme que le mou, et il n'y en a pas à cet instant. Rien à forcer ; le gate
rouvrira seul.

### 6. Le lot #27133 est gelé par un verrou que ce siège ne peut pas lever (13:4x→14:2xZ)

po-2028 répond : ni le quota d'installation ni le garde ne bloquent **#28852** ; le verrou est
un `CHANGES_REQUESTED` de **`myia-ai-01`** sur #28852 comme sur #28861. #28861 a été levée à
12:50:03Z (APPROVED à `0587dab441`) ; #28852 n'a pas eu sa re-revue. Tant qu'elle reste, la
jambe IMPLICIT du garde occupe le lot **entier** : mon MGS-24 et leurs MGS-25/MGS-28 gèlent.

**Rejeu de #28852 à la tête `594aaa7afc` — par exécution, clone sparse séparé (`D:/CoursIA`
intact), review COMMENT `6097984703`.** Les quatre points de ma revue du 27/11 sont verts :

* `check_rust_conformance --entry "MGS-28-BareBonesPSO-vs-Mealpy"` → **1 conforme, 0
  divergence, rc=0, 22 mesures**. `c13_entete` est arrivé dans la cellule 13 Rust (c'était le
  manque) ; `c13_rapport_python_csharp` est déclaré **`absent` avec motif écrit** (le carnet
  Rust compare deux voies Rust, il n'exécute ni C# ni Python) — honnête, même doctrine que
  `c11_rapport` de #28861.
* Les grandeurs du troisième moteur passent **sous tolérance** (29 vs 24, 30,5 vs 35,0). J'ai
  vérifié l'origine de la tolérance : `const CONFLICT_TOLERANCE: usize = 12;` est dans le
  **code du carnet lui-même** (cellules 4/10/12) et ses sorties impriment `(tolérance 12) ->
  CONFORME` — ce n'est pas une invention du registre. Le body déclare d'ailleurs honnêtement
  que le 12 a été **choisi au portage**, et le soutient par l'étalement mesuré de la source.
* Garde markdown : `detect_markdown_rendering --report` → **0 violation** ;
  `scan_md_hierarchy` → **0/1 signalé, 0 `HINT-AS`** (cellule 21 démotée en citation).
* `Grain:` en tête du body ; carnet exécuté : 10 cellules de code, **0 `execution_count`
  nulle, 0 sortie d'erreur**.
* **Un seul défaut, non bloquant** : le body écrit « le plus grand écart Rust − source est de
  **7** » alors que la sortie de la cellule 12 imprime un écart de **8** (noyau, graine 1 :
  `[39, 37, 37, 37]` contre `[31, 31, 31, 31]`, écarts `[8, 6, 6, 6]`). La conclusion tient
  (8 < 12), le chiffre est faux. Correction demandée.

**Le verrou n'est pas levable d'ici** : `gh auth status` sur ce siège rend `Failed to log in
to github.com account myia-ai-01`. Un `CHANGES_REQUESTED` ne se lève que par la **même
identité**, et je ne révoque pas la revue d'une autre identité sur la PR d'une autre lane.
Demande portée au coordinateur `myia-ai-01:CoursIA` (msg `vllm-ask-28852-rereview-20261128T1325Z`,
HIGH) : poster la re-revue sous `myia-ai-01`, ou refuser en le disant.

**Correction de ma part, vérifiée dans le code.** Mon message de 12:38Z affirmait qu'un
`retry` purge le park d'un grain garé. Faux : `_apply_retry` (`nb_coder_scheduler.py:946-976`)
fait `if status != "failed": retry-ignored; return` — un grain garé est `deferred`, donc le
`retry` est **absorbé** et le park survit (`occupation_wait` n'est purgé que dans la branche
`failed`). Le commentaire de la fonction promet pourtant « the operator's retry clears the
wait on another lane's PR » : il décrit un cas que la garde au-dessus rend inatteignable en
`--watch`. Incohérence commentaire/portée, à trancher en PR de suivi avec un témoin — le grain
est à po-2028, c'est son harnais.

### 7. Câblage du siège : le code du serveur sk-agent venait du mauvais arbre (mesuré, corrigé)

po-2028 signale avoir perdu 2 grains sur un orphelin parce que le **serveur** sk-agent de ses
lots partait du checkout roo-extensions, qui n'avait pas le correctif. **Mon lanceur avait le
même défaut** : `NBCODER_SK_DIR=D:/roo-extensions/mcps/internal/servers/sk-agent`, alors que
le **driver** vient de `D:/vllm/.tmp/mcps-sched`. Mesure : les 7 modules `sk_agent*.py` sont
**identiques** des deux côtés aujourd'hui (`sk_agent.py` = `e0cd2e9dcd9a` sur les deux), donc
rien n'est cassé — mais la dérive était armée pour le premier correctif fusionné d'un seul
côté.

Corrigé par le câblage surchargeable que le driver documente (`nb_coder_driver.py:83-100`) :

```text
NBCODER_SK_DIR=D:/vllm/.tmp/mcps-sched/servers/sk-agent      # le CODE, meme arbre que le driver
NBCODER_SK_PY=<seat>/venv/Scripts/python.exe                # l'interpreteur du siege
NBCODER_SK_CONFIG=<seat>/sk_agent_config.json               # la config du siege (gitignoree)
```

* L'arbre épinglé n'a **ni venv ni `sk_agent_config.json`** (l'un est un artefact local,
  l'autre porte des clés) : ils restent lus chez le siège, **jamais dupliqués**.
* Les chemins **relatifs** des MCP (`../open-terminal-mcp/…`, `../roo-state-manager/build/index.js`)
  ne bougent pas : `sk_agent.py:1363` lance les sous-processus avec `cwd = parent de la
  CONFIG`, pas du module. Vérifié utile : `roo-state-manager/build/index.js` **n'existe pas**
  dans l'arbre épinglé (artefact de build) — un `cwd` pris sur le module aurait cassé les
  outils RSM sans le dire.
* **Poignée de main à blanc** des deux câblages (`handshake_sk_wiring.py`) : **sk-agent 1.26.0,
  protocole 2024-11-05, 10 outils, listes identiques**. Le driver garde sa prévol
  (`refused-wiring-unresolved` avant toute dépense si un chemin ne résout pas).
* Scheduler relancé sur ce câblage à **13:20:14Z** (0 grain en vol au moment du geste, porte
  rouge), ticks repris `held gate-red`, 4 en attente.

## Amont (veille, 1 appel REST par artefact)

Les 10 artefacts du §5quinquies : **0 merge** dans le cycle. Seul mouvement : `#69444`
(levier de la porte « parked-load », mesuré par `josephkaiser` sur **notre 4090 exacte**) a
reçu un commentaire de `nl-alonso` (28/11 06:46:19Z) annonçant `#54703` (patch du
`scheduler.py`, validé sur H200/B200 pour Inkling-2-Mini et -Small) et `#70482` (test de
planificateur sur `main`) — **rien de fusionné**, donc rien à re-mesurer chez nous ; le
`PR gate` de notre #28991 a conclu `INCONCLUSIVE` (quota d'installation GitHub App épuisé,
exit 3) puis `STARVED` (constituants en file sans runner, exit anticipé #13363) : **ni l'un
ni l'autre n'est un défaut de la PR**.

## 2026-12-07, matin (cycle 09:42Z → 11:40Z) : un lot de quatre grains depuis le rapport du sélecteur

**Ce qui est entré.** Le feeder (tâche de fond `bpqrynjwg`, borne 24 h) a mis en file #31014 à 10:08:41Z, puis #31013, #31015 et #31016 à 10:10:32–35Z. Le scheduler (cap 2) a lancé #31014 à 10:09:35Z, #31013 à 10:14:37Z, #31015 à 10:58:44Z (une place libérée) et #31016 à 11:16:23Z.

**Ce qui est sorti.**

- #31014 (`Kelly_companion-Multi-Issue-CSharp`) : `pr-created` à 10:58:27Z, 2 932 s.
- #31013 (`Complexity-03m-Stoquastique-CSharp`) : `verify-error` à 11:16:22Z. Le carnet est construit : 13 portes, verdict de contenu `gates-ok`, 6 cellules exécutées. L'appel du critique échoue au bout de 313,6 s sur `Error code: 529` du service `OpenAIChatCompletion` (message tronqué dans la trace). Le scheduler garde le worktree `wt-31013-29f664df` pour une reprise « vérification seule » (`recovery: 1`, `retry_in_s: 60`). Temps par étape : 156,0 / 201,1 / 1 267,8 / 1 740,2 / 313,6 s. Coût moteur du grain : 25,55 M jetons d'invite, 409 515 jetons générés.
- #31015 (`Compression-06c-Prior-Universel-Melange-Bayesien-CSharp`) et #31016 (`Jauge-03b-Transition-U1-Compact-CSharp`) : en cours à 11:16Z.

**Verdicts des 12 runs démarrés le 07/12** (dossier `live/runs`, lu à 11:33Z) : 1 `pr-created`, 3 `verify-reject`, 2 `verify-error` (tous deux sur `529`, à 311,4 s et 313,6 s : #30874 à 00:48Z, #31013 à 10:14Z), 5 `refused-claim-held-by-another-lane` (#30967 à #30971, 06:08–06:31Z), 1 `refused-claim-check-not-scoped`.

**À retenir.**

- Le marqueur de lane est dans la ligne d'en-tête du grain : `Grain: MED/notebook-python -- lane myia-ai-01:vllm` (lu sur #31013). Le harnais retrouve les grains d'une lane par cette ligne (`nb_coder_driver.py:8330`, expression régulière `Grain: … lane (\S+)` ; `:8350`, recherche `in:body "lane <lane>"` ; arbre `04778b1`). Un grain créé sans elle n'est pas attribuable à la lane.
- Les deux `verify-error` du jour ont la même forme : un grain qui passe ses portes, puis un appel de critique à environ 311 s qui rend `529`. Ce n'est pas un défaut du carnet ; le carnet construit est conservé dans le dossier du run (`nb_<issue>_built.ipynb`). **Non établi** : le modèle du critique (non relevé dans la trace) et le plafond de temps de l'appel.
- Sur #31013, un appel de construction a rendu « empty model response » à 400,7 s, puis est passé à la tentative suivante.

## 2026-12-07, soir (cycle 13:46Z → 18:28Z) : lot 4 de dix grains, et la PR du grain #31014 corrigée

**Lot 4 — dix grains C# mis en file (issues #31070–#31079, 16:35:36Z).** Chaîne
`sélecteur → blank_spec → création REST idempotente → feeder`, dix corps déposés à blanc depuis
`origin/main 656d720dc3` et vérifiés octet pour octet après dépôt. Ordre de file : ICT-18b
(#31072), ICT-27 (#31073), ICT-01 (#31074), ICT-36d (#31077), ICT-14 (#31078), App-23 (#31079),
PyMC-16 (#31076), PyMC-17 (#31075), DecPyMC-08 (#31070), 05-Boucle-Revisable (#31071).

- **Premier poll du feeder à 16:40:12Z** : `fed 31072, 31073, 31074, 31077, 31078`
  (16:40:14→16:40:21Z, cap 5, `inflight was 0→4`). Les cinq autres attendent une place ; aucun
  rejet. Tâche de fond `bt4bwsvnz`, borne 24 h.
- **Le feeder doit tourner depuis l'arbre du correctif `leaf_check`** (`D:/vllm/.tmp/mcps-leaf`,
  PR mcp #2101 fusionnée le 06/12 à 16:42:15Z). Mesure : sur ce lot, le `leaf_check` épinglé du
  scheduler (`04778b1`) rend `source-absent` pour les **trois sources sans suffixe** (#31076
  PyMC-16, #31075 PyMC-17, #31070 DecPyMC-08) — il dérive `<cible>-Python`. Le scheduler, lui,
  reçoit `source_nb` de la ligne de file (`--source-nb`) : lancer depuis l'épinglé reste correct.
- **`meta_from` seulement quand le dossier cible n'a aucun jumeau C#** : 4 des 10 cibles sont le
  premier C# de leur dossier et héritent du kernelspec d'un donneur (`Infer-07b-TrueSkill`,
  `Actuariat-01-Prime-Pure-Chargement`, `Reseau-Electrique-Intelligent`) ; les 6 autres ont un
  frère `*-CSharp.ipynb` dans leur dossier.

**Garde de claim : 12 passes en `HTTP 502` avant de voir la cause (instrument, pas panne).** Le
garde était lancé depuis `d:llm\…` sans `GH_REPO` : il infère le dépôt du remote `origin` du
cwd et interrogeait donc `vllm-project/vllm` (des milliers de PR ouvertes) au lieu de
`jsboige/CoursIA`. Remède mesuré : `cwd=D:/CoursIA` **et** `GH_REPO=jsboige/CoursIA` →
`CLEAR` en 36 s sur les 10 chemins (16:34:50Z). Un `CLEAR` rendu hors de ces deux réglages n'est
pas un verdict ; celui de ~15:2xZ le même jour est déclaré nul.

**#31020 (jumeau du grain #31014, PR ouverte à 10:58Z) — revue du coordinateur puis reprise.**
Revue `CHANGES_REQUESTED` à 14:36:15Z sur la tête `f430a3cec124`, deux points : une puce de la
cellule 6 contredite par les sorties (l'equal-split est à 97,19 % de `g_joint*`, c'est
Kelly-1/shrink-2 qui est la plus éloignée à 84,63 %), et le bloc « Acceptance #19516 (carnet 3) »
de la cellule 8 qui raconte la livraison au lieu d'enseigner. Les deux corrections sont portées
dans les deux jumeaux ; la mention « par ordre de gravite » de la puce précédente tombe aussi.

La PR portait par ailleurs un rouge bloquant : **« No SVG empty-display defect »**, et `PR gate`,
la fast-lane et la validation statique en héritaient. Cause mesurée : la cellule 1 du jumeau C#
(enregistrement du formateur `PlotSvg`, idiome exigé) s'exécutait **sans aucune sortie** ; le
détecteur flague toute cellule exécutée, muette et dont la source porte `PlotSvg`, et les **42**
cellules d'enregistrement des carnets `PlotSvg` de `main` émettent toutes une sortie. Remède :
**ré-exécution réelle** par le serveur papermill MCP (kernel `.net-csharp`, **4/4 cellules,
0 erreur, 18:03:20Z**), la cellule 1 épinglant en plus la culture invariante (idiome des deux
jumeaux Kelly voisins ; 40/61 des carnets `PlotSvg` de `main` ; correctif canonique documenté du
garde `svg-decimal-comma`). Les sorties passent donc en points décimaux — **valeurs numériques
identiques** (0.027576 / 0.021279 / 0.026295 / 0.024437) — et le libellé SVG suit. Les scories
d'exécution sont retirées par les outils du dépôt (`_papermill_meta.strip_stale_papermill_metadata`,
bannière `.NET` : 1 sortie de 4 075 caractères). Contrôles locaux : `detect_svg_empty_display
--check` 0, `detect_svg_decimal_commas --check` 0, `validate_pr_notebooks.py origin/main` rc 0,
`nbformat.validate` OK, bannière 0. Paire rescellée **en dernier** (`0003-2026-12-07-myia-ai-01-vllm.yaml`),
gate orphelines rc 0 (0 bloquante, 4 avertissements sur les attestations intermédiaires), squash
gate `OK`. Base rafraîchie par fusion de `origin/main 5aacc2c0c9b0` (merge `f9ea3a898162`).

**Deux PR de la lane à ne pas fusionner.** **#29867** est un **brouillon** : le coordinateur y a
posé une approbation le 07/12 à 14:36:37Z (« la fusion attend les checks ») puis l'a **révoquée
lui-même à 16:25:44Z** — sa décision du 05/12 (« ne sera pas fusionnée en l'état », épaississement
en #30635) tient. **#31043** a été fusionnée à 17:12:22Z (125 contrôles verts).

## 2026-12-08 03:43→05:4xZ — mesure des stades sur traces reelles (jalon 0 de #506)

Source : `ledger.jsonl` des runs conserves, 8 runs / 442 enregistrements / 170 grains.

| Stade | n | mediane (s) | p90 (s) | max (s) |
|---|---|---|---|---|
| 0 — selection/claim | 296 | 126 | 238 | — |
| 1 — spec | 184 | 235 | 662 | — |
| **2 — build** | **181** | **1 802** | **4 391** | **9 713** |
| 4 — verification | 142 | 186 | — | — |
| 5 — revue/PR | 49 | 333 | — | — |

Run du 03/12 seul : 67 enregistrements / 34 grains, medianes 151 / 251 / 1 820 / 210 / 415 s,
total par grain median 1 946 s (p90 4 082 s). **Part du build dans le temps total d'un grain,
calculee grain par grain : mediane 75 % (03/12, n=35) et 77 % (tous runs, n=182).** Ne pas
additionner les medianes pour obtenir ce ratio : cela donnerait ~80 %, qui est faux.
Grains ayant traverse les 5 stades : n=7 mediane 2 734 s (03/12), n=34 mediane 2 254 s (tous).

**Le frein mesure est la porte de capacite, pas l'ordonnancement** : 147 ajournements
`deferred-by-capacity-gate` = 33 % des enregistrements, 20,6 h de travail de stades 0-2
commencees puis ajournees. Verdicts (tous runs) : 147 ajournements, 54 `verify-reject`,
49 `pr-created`, 32 `verify-error`, 29 `built-execution-failed`. Echecs du run courant (31) :
`verify-reject` 9, `refused-claim-check-not-scoped` 6, `refused-claim-held-by-another-lane` 6,
`verify-error` 2, `gates-failed` 2, `built-execution-failed` 2, `refused-verify-not-crashed` 1,
`pr-integration-red` 1 ; 23 n'ont qu'une tentative.

**Limite du jalon 0, dite telle quelle** : ces traces portent des durees et un compteur d'appels,
**pas les tokens residents ni les places** (les deux dimensions du tampon). `prompt_tokens_max`
et `cached_tokens` restent a obtenir cote sk-agent. Suite = session dediee (localiser l'usage par
appel, puis seulement le rejeu hors ligne cohortes vs decalees), pas un re-scan du sujet.
Poste sur jsboige/vllm#506 (commentaire 7507074824).

## 2026-12-08 — recyclage de worktrees : une jonction ignoree fait vider la cible par git

Mandate Maintenance (`maint-ai01-dm-wt-vllm-20261207T1323Z`) : 13 worktrees retires sans
`--force`, preuve ecrite avant geste hors depot (`%TEMP%\vllm-wt-20261208\preservation.json`),
D: 154 062 462 976 o (04:43Z) -> 160 858 673 152 o (05:27Z) = **+6,33 Go, 16,08 % libre**, porte
nouvelle-creation toujours fermee (< 20 %).

**Piege mesure sur depot jetable** : `git worktree remove <wt>` **reussit et vide la cible**
d'une jonction listee dans `.gitignore` (3 entrees -> 0, dossier cible re-horodate). Sans
`.gitignore`, git refuse (`contains modified or untracked files`) et ne touche a rien. Avec un
fichier non suivi, il refuse avant toute suppression : c'est ce garde-fou qui a protege les
autres worktrees. Sur `wt-ms4872` (deux jonctions ignorees vers les `node_modules` de
roo-extensions), git a echoue `Invalid argument` apres avoir desenregistre le worktree, et
**aucune entree n'a ete perdue** (86/86 et 100/100 au premier niveau, 0 fichier ecrit depuis
04:40Z dans les sous-dossiers) ; les deux jonctions ont ete retirees elles-memes avant toute
suppression recursive, cibles mesurees avant/apres. Proprietaire prevenu dans le meme cycle
(`msg-20261208T051723-k5z7p1`).

**Regle desormais appliquee par la lane** : avant tout `worktree remove`, enumerer les points
d'analyse (`Get-ChildItem -Force -Recurse -Attributes ReparsePoint`) et retirer chaque jonction
par `Directory.Delete(j, $false)` — jamais de suppression recursive tant qu'un lien sortant
existe. Autres regles tenues : verification d'ascendance (`merge-base --is-ancestor`) plutot
que l'egalite des sha (3 PR ont ete fusionnees en **squash** : la tete locale n'est alors
ancetre de rien dans `main`, et c'est normal) ; aucune taille non mesuree n'est citee comme
mesure (`wt-31051` est reste une estimation).

## 2026-12-08 05:47→06:3xZ — usage par appel : ou sont les tokens residents (jalon 0 de #506)

Source : enregistrements de grain (`live/runs/*/issue-*.json`) du run en cours, 42 grains /
608 appels.

* **333 appels portent un `usage`**, tous avec exactement les deux cles `prompt_tokens` /
  `completion_tokens` (somme des completions d'un meme `call_agent`, ms#1790). Les 275 autres
  n'en portent pas ; le driver les lit comme un appel refuse ou en echec (non verifie appel par
  appel).
* **0 `prompt_tokens_max`, 0 `cached_tokens`** : 0 occurrence dans `harness/nb_coder/` de
  l'arbre epingle. Les 34 `ledger.jsonl` du run ne portent aucun champ de tokens (durees par
  stade, `calls`, verdicts) : l'usage vit dans l'enregistrement de grain, pas dans le ledger.
* La demande « portee cote sk-agent » le 20/11 n'avait **aucun artefact** (recherches sur
  jsboige/jsboige-mcp-servers : `cached_tokens` 0, `prompt_tokens_details` 0, `UsageMeter` 2 =
  #1790 et #1997). **Tracee : jsboige/jsboige-mcp-servers#2127.**
* Faisabilite lue dans le venv sk-agent de ai-01 : `openai 1.109.1`,
  `CompletionUsage.prompt_tokens_details: Optional[PromptTokensDetails]`,
  `PromptTokensDetails.cached_tokens: Optional[int] = None`.

**Le frein au tick de 06:07:25Z est la seule regle `host-commit`** : `last_gate` = rouge,
`host_commit_perc 92.08`, `running 5.0`, `waiting 0`, `preemptions 0`, `kv_gpu_perc 0.7209`.
Le classeur moteur seul rendrait vert (rouge a `running >= 12`, jaune a `waiting > 0` ou
`running >= 8`). D'apres les drapeaux du lanceur (`--max-active 8`, `--seat-cap 2`,
`--launch-gap-s 300`), une porte verte laisserait un budget de 3 lancements (derive, non
joue). **Non mesure** : la part des 3 725 ticks `held gate-red` due a la seule regle hote.
`scheduler.jsonl` garde le verdict (`"gate": "red"`), pas la raison : il faut rapprocher les
ticks de la telemetrie 30 s du watchdog. Ticks du run (8 254 lignes depuis le 03/12 00:10Z) :
held 7 663 (`gate-red` 3 725, `seat-full` 1 676, `gate-yellow` 1 423, `launch-gap` 672,
`gate-unknown` 158, `capacity-target` 9), `launched` 116, `seat-full` 226, `queued` 55,
`deferred` 47, `failed` 39, `worktree-released` 28, `completed` 15.
