---
description: Cycle surveillance vllm (5 h à :17) — la spec versionnée du cron, prod ai-01 UNIQUEMENT (tout autre siège → wrapper du siège)
---

# Cycle surveillance vLLM (5 h à :17)

Le cron ne porte qu'une ligne : `/vllm-surveillance`. Si le skill ne charge pas, lire ce fichier (`d:/vllm/.claude/commands/vllm-surveillance.md`) et l'exécuter. Cadence `17 */5 * * *`, heure locale (mandat user 06/12 ; **passée de 2 h à 5 h le 24/12** — décision user : la production de carnets se cale sur le surplus d'utilisation de Muse, la place restant à des sous-agents plus massifs). Tout changement passe par une PR sur ce fichier.

**Ce fichier est une liste de contrôle : gestes, seuils, règles courtes.** Le détail daté est dans deux archives, à ouvrir **seulement quand le signal se présente** (`Read` + `offset`) :

- **A23** = `myia_vllm/docs/history/vllm-surveillance-spec-20261223.md` (la spec d'avant l'allègement du 23/12). `A23 l.N` donne la ligne.
- **A15** = `myia_vllm/docs/history/vllm-surveillance-spec-20261215.md` (tout l'historique mesuré ; A23 y renvoie par « règles l.N »).

Un enseignement daté et long s'écrit dans A15, section *Ajouts* ; ici, seulement la règle. Ce fichier reste sous 30 000 caractères (contrôlé en CI).

## Portée : ai-01 seulement

`127.0.0.1:5002`, les conteneurs `myia_vllm-*`, le watchdog hôte et l'élagueur n'existent que sur ai-01. Ailleurs, leur absence est normale : ni escalade, ni demande de GO. Exécuter le wrapper du siège : po-2028 → `vigie-vllm-po2028`, po-2025 → `vigie`, embeddings → `myia_vllm:surveillance-embeddings`. (A23 l.18-26)

## Prod

Muse Glimmer 1.5 30B sur `:5002`, GPUs 0/1, PP=2 avec plafond de pré-remplissage, profil `medium-muse-glimmer-15.yml`. Chiffres, image, rollback Qwen4 et réglages : `d:/vllm/CLAUDE.md`, jamais recopiés ici. GPU 2 = CoursIA. Une image dans une requête = 400 attendu (texte seul). Rollback : `bash myia_vllm/scripts/medium_model_switch.sh qwen4 --apply` (≈ 5 min).

## Le cycle, dans l'ordre

1. **Reprendre l'inachevé** : fiche `project-resume-state-latest.md` (mémoire), ses `WAIT_FOR` / `RESUME_WHEN`.
2. **Mesurer** (≈ 30 s, lecture seule) :

   ```bash
   python -I myia_vllm/scripts/monitoring/cycle_check.py
   ```

   Sections au choix : `engine belt host producers access condense`. `LOOK` = un seuil est franchi, lire la règle ci-dessous. `FAIL` = l'instrument est muet : **jamais** « rien de neuf ». Les fichiers bruts (journal moteur, `/metrics`) sont dans le dossier annoncé en première ligne.
3. **Canaux** : boîte (`myia-ai-01:vllm` seulement), dashboards `vllm`, `global`, `machine`, `CoursIA`. Un tableau entier se lit par un sous-agent `model: "haiku"` qui rend des citations verbatim ; le jugement reste ici. **Sous-agents de lecture/tri sur le modèle local** : agent `muse` (`~/.claude/agents/muse.md`, `model: vllm-myia@swift-1.5-27b`, gratuit, texte seul, appelé **sans** `model`), **au plus 2 simultanés** chez ai-01:vllm (4 chez ai-01:CoursIA) — le reste de la place Muse va aux sous-agents des autres rôles. Repli `general-purpose` + `model: "haiku"` après deux échecs.
4. **Tapis nb_coder** : le garder au maximum de ce que la machine permet (section « Tapis »). C'est le cœur du cycle.
5. **PR de la lane** : contrôles, revues, fusions possibles.
6. **Veille amont** (une passe).
7. **Une action de promotion ou d'optimisation**, puis clôture.

## Lire les mesures

| Signal | Ce que c'est | Geste |
|---|---|---|
| `health` ≠ 200 | sonder toujours `127.0.0.1`, jamais `localhost` (sa branche IPv6 échoue par épisodes) | contre-mesure : `docker exec … curl 127.0.0.1:5002/health` ; A23 l.84 |
| `StartedAt` a bougé, `RestartCount` stable, ligne `RESTARTING` | relance par le watchdog (blocage) | lire son journal, puis les 9 portes ; A23 l.47 |
| `StartedAt` a bougé sur les trois conteneurs ensemble | Docker a redémarré, pas le moteur | consigner ; compteurs remis à zéro ; A23 l.91 |
| `RestartCount` +1 sans `RESTARTING` | le moteur est mort seul | chercher la cause, profil du watchdog compris ; A23 l.45 |
| `Exited (137)` après `RESTARTING` | la relance a échoué, moteur à terre | **réparer sans GO** : garder le journal, `docker start myia_vllm-medium-muse-glimmer-15` (jamais `compose up`), prévenir `global`, 9 portes ; A23 l.49 |
| `WEDGE … fail 1/2` pendant un gros prompt | attendu | attendre ; agir à `2/2` ; A23 l.92 |
| conteneur annexe `Created` / arrêté | plus de sonde de décodage | `docker start` des deux annexes ; A23 l.89 |
| GPU 0 > 24 100 MiB | marge presque nulle (seuil proposé, non calibré) | signaler ; ne jamais remonter `gpu-util` |
| `/dev/shm` > 38 Gio | peu de place pour les blocs transitoires | lire A23 l.95-119 ; les recettes de purge sont pour les rollbacks `ipc:host` seulement |
| KV ≥ 95 % **et** ≥ 5 en attente | saturation, pas panne | déplacer la charge mécanique, ne pas redémarrer ; A23 l.93 |
| préemptions qui montent | KV saturé | hit rate + tailles de corps, puis décision user ; A23 l.350-362 |
| part < 2 tok/s par requête > 28 %, ou premier jeton p95 > 56 s **sur la dernière fenêtre** (ligne `last … min`, pas « since boot ») | seuils d'arrêt de l'essai Hermes | prévenir claudish (po-2025) sur `global` |
| journal moteur : 0 ligne | `--tail` plus grand que le segment vivant rend 0 | `--tail 5000` ; **jamais** `docker logs --since` ; A23 l.61-65 |
| élagueur > 35 min, disque invité < 40 Gio, `cap` ≤ 0 | organe mort | réparer dans le cycle : `wsl.exe -d Ubuntu -u root --exec journalctl -u fstier-prune.service -n 20` ; A23 l.86 |
| `DOWN` / `RESTAURE` du watchdog **hôte** | presque toujours un échec de session `wsl.exe` | vérifier `StartedAt` avant de relayer ; A23 l.41-43 |
| alerte hôte non livrée | la CLI a refusé | la poster à la main (messageId de la ligne) ; A23 l.156-177 |
| nbaudit `ok:false` ou échecs > 0 | le producteur de dossiers est mort | réparer ; A23 l.210-223 |
| condensation : `truncated` | défaut connu #4872, propriétaire roo-extensions | citer les comptes et le build servi, ne pas sonner ; A23 l.121-154 |
| tout `--gpus` échoue au `create` | pilote NVIDIA réinstallé sous la VM | ne pas toucher au profil, escalader ; A23 l.53 |

**Recette d'un boot** (après toute bascule ou tout `StartedAt` qui bouge) : `python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py --out .tmp/gates.json` (9 portes, exit 0/1/2). Une image se juge sur une réponse au contenu vérifié, jamais sur `health=200` (A23 l.107-109).

**Clés et adresses** (section `access`) :

- **Adresse `UNKNOWN` avec des 200 = alerte user dans le cycle**, entrée au registre. Jamais d'attribution par géolocalisation seule.
- Les adresses connues vivent **hors de ce dépôt public** : `known-external-ips.json` dans la mémoire de la lane (ou `VLLM_KNOWN_IPS_FILE`). N'écrire ni adresse d'un tiers ni nom de personne dans un fichier versionné.
- Clé absente de `.env` avec des 200 = anomalie, alerte. Clé refusée (0 réponse 200) = la porte tient, une ligne au rapport. `fp=1f7f6080cb65` est une clé morte connue.
- Qui charge le moteur : en-têtes `x_claudish_client` / `x_claudish_machine`, déjà comptés par le script. Une clé commune ne dit rien du client.
- Consommateurs externes (clé `external-vllm`) : A23 l.282-295. La clé se révoque seule.

## Hôte

**La mémoire de la machine est la limite, pas le modèle.** Verdict de Maintenance (`C:\ProgramData\maint-scripts\state\memory-headroom-gate.json`), trois lectures de suite : ORANGE dès 25 Go disponibles, VERT dès 34,5 Go, ROUGE sous 15,3 Go.

- VERT = 8 grains au plus ; ROUGE = aucun départ. ORANGE = 4 grains si 25 Go sont encore disponibles au départ (un départ par 300 s), 2 sinon ; après un départ, aucun nouveau grain tant que moins de 22 Go restent ; une ligne `heavy_build` (crates externes) tient le siège à 2. Réponse de Maintenance, 23/12 22:25Z ; le pas à 4 grains n'est pas encore exercé (hôte VERT).
- ORANGE ou ROUGE qui dure : demander à Maintenance une purge (dashboard `machine`), avec la mesure. Un boot relit les fichiers du modèle et remplit le cache de la VM : la demander après chaque redémarrage. Garde répétée de `drop_caches` : seulement dans les quatre bornes convenues (A23 l.253).
- Engagement mémoire > 85 % : aucun travail lourd. Citer Go engagés **et** plafond, jamais un pourcentage seul. `wsl --shutdown` et `.wslconfig` ne sont pas à nous.
- **C:** porte la prod (disques virtuels d'Ubuntu et de Docker) ; **D:** porte le tapis. Ne rien écrire sur H:. Jamais de `du` sur une racine de disque.
- **Porte jaune `reason=disk`** (D: sous 15 % de libre, rouge sous 10 %) : retirer les worktrees périmés — `myia_vllm/scripts/testing/worktrees_retire.py` (audit, preuve écrite avant, jamais `--force` ; `--allow-kept` pour un worktree du harnais dont aucun grain n'est vivant, `--bundle-dir` pour une tête absente d'`origin`) — puis relire la porte. Mesuré 02/01 : 22 worktrees, 37 Go rendus, porte verte ; un grain en vol occupe ≈ 1,9 Go.
- G: refuse l'écriture : les posts échoueront, le noter, prévenir roo-extensions.

**Coupures** : une coupure courte de fiabilisation s'annonce sur `global` avant (heure, durée, repli prêt), sans GO. Un changement de modèle, un arrêt définitif ou une suppression demande le GO du user. Maintenance prévient le user après 20 min de silence de `:5002` ; pour une coupure plus longue : `powershell -NoProfile -ExecutionPolicy Bypass -File C:\ProgramData\maint-scripts\watch_hub_services.ps1 -Announce vllm -Minutes 60 -By 'lane vllm' -Why '<raison>'`.

**Après un redémarrage de la machine** : (1) `wsl -l -v`, démarrer Ubuntu ; (2) `docker ps` ; `bind source path does not exist` signale le montage, pas le moteur ; (3) `docker compose -f myia_vllm/configs/docker/profiles/medium-muse-glimmer-15.yml --env-file myia_vllm/.env up -d`, puis les 9 portes ; (4) vérifier le gardien du tapis. Un redémarrage de Docker Desktop répare les montages quand Ubuntu tourne. Un montage écrit `//wsl.localhost/…` (barres obliques) écrit en **mémoire vive** : toujours la forme à antislashs. (A23 l.427-466)

## Tapis nb_coder

Rust d'abord ; le gel des carnets C# neufs est levé depuis le 25/12 (≈ 09:57Z, décision du mainteneur relayée par le coordinateur) : les grains « parité C# » redeviennent admissibles sans passer devant les lots Rust déjà lancés, puis la lane alterne un pour un sans basculer d'elle-même (l'équilibre est tracé par le coordinateur). Objectif user : une dizaine de PR par jour, au plus vite.

1. **La porte Muse d'abord (décision user 24/12, assouplie le 28/12) : les carnets passent après les sous-agents — mais le seuil n'est plus un nombre arbitraire.** Avant chaque nouvelle génération, lire le **verdict** de `myia_vllm/scripts/adoption/swift_capacity_gate.py` (`--probe`) : c'est lui qui décide, et lui qui lit `vllm:num_requests_running`, `vllm:num_requests_waiting`, les préemptions et le verdict mémoire de l'hôte. Lancer si le verdict est **green** ; `yellow`/`red` → attendre au grain suivant. Le nombre de requêtes en cours n'est plus un seuil en soi (28/12 : 12 requêtes en cours, 0 en attente, KV 29 %, 0 préemption — le moteur n'était pas saturé, et la file était vide : le frein réel était l'approvisionnement, pas la porte). Le siège règle ses seuils par `SWIFT_GATE_YELLOW_RUNNING` / `SWIFT_GATE_RED_RUNNING` (16 / 22 le 28/12) ; les generations parties se terminent. Si l'attente monte ou que les réponses ralentissent pour la flotte, le dire à claudish (po-2025) avec le chiffre. Un tapis tenu par cette porte n'est pas un tapis en panne.
2. **`pending` ensuite.** Un tapis arrêté l'est presque toujours par une file vide, pas par le moteur. Sous 5 grains en attente, ouvrir un lot de cinq carnets (mécanique : fiche `project-nbcoder-self-supply-lot1`, modèle `lot9`).
3. **Raison du dernier `held`** : `host-memory-*` → section Hôte ; `launch-gap` et `capacity-target` → normal ; `gate-unknown` → le moteur n'a pas répondu à la porte (normal pendant une coupure) ; `gate-red` / `gate-yellow` → charge de la flotte ou KV qui monte : on peut relever les seuils du siège, mais **avec une mesure** (verdict, nombre en cours, attente, KV, préemptions), pas à l'aveugle (A23 l.196-204).
4. **Grains `failed`** : lire le verdict dans `live/runs/issue-<n>-*/verify-<n>.json`. Corriger la **cause** (spec, cellule, harnais) puis remettre en file ; jamais de renvoi à l'aveugle. Une cause qui domine se corrige dans le cycle qui la mesure.
5. **Grains approuvés** : une PR par série de 3 à 5 carnets. **Quand une relecture a déjà corrigé un portage, repartir de la branche corrigée, jamais de la branche `nbcoder/auto-…`** (24/12 : #34423 avait perdu les corrections de #34216). Marqueurs et contrôles CoursIA : fiche `gotchas-coursia-ci-markers`.
6. **Vie du scheduler** : le gardien `vllm-nbcoder-keepalive` relance en 10 min. `LastTaskResult 2147946720` sur une tâche `Running` = instance tenue, pas un échec. Avant tout lancement à la main, compter les processus ; **jamais** `TaskStop` du scheduler. Harnais épinglé : ne jamais l'éditer, corriger dans `jsboige-mcp-servers` par une PR. (A23 l.199-205)
7. Ne jamais re-nourrir #28017 ni #28018.

## Organes et veille

- **Escalades** : `python D:/roo-extensions/scripts/diagnostic/check-degraded-escalations.py` (60 à 120 s). Rapporter le compte ; ne solder que les nôtres. `exit 1` = lecteur incomplet, défaut connu de roo-extensions (A23 l.225-231).
- **Veille amont**, une passe par cycle, REST seulement :

  ```bash
  W=myia_vllm/scripts/testing/qwen4_upstream_watch.py
  GITHUB_TOKEN="$(gh auth token)" python $W
  GITHUB_TOKEN="$(gh auth token)" python $W --manifest myia_vllm/configs/muse_glimmer_upstream_watch.json
  ```

  `SAME` = une ligne. `WAKE` = qualifier (`--qualify`), écrire la décision, puis `--write-baseline` dans la même PR ; relire chaque ligne `FROZEN`. Un `WAKE` vu deux cycles de suite sans décision est du travail en souffrance. `SLID` = un dépôt a quitté une fenêtre de liste pleine, sans nouvel arrivant : rien à faire. `ERR` = instrument en panne. Détail et pièges du Hub (`filter=`, jamais `other=`) : A23 l.364-417.
- **GitHub** : REST, en bulk ; seaux partagés entre toutes les lanes. Une lecture vide pendant un quota épuisé est une panne d'instrument. Contrôles d'une PR : `--paginate`. `PR gate` : `INCONCLUSIVE`, `STARVED` et `DWELL` se rejouent, `FAILURE` se lit. `gh auth switch -u jsboige` avant chaque écrit ; fusion en `PUT` avec le sha de tête ; pas d'`APPROVE` sur sa propre PR (A23 l.444, l.407, l.470).
- **Une seule fusion CoursIA à la fois, jamais deux dans la même minute** (24/12) : chaque fusion lance 5 à 20 workflows `push`, et une partie de la CI de CoursIA tourne sur le runner auto-hébergé de la VM de la prod. Une vague de fusions (≥ 24 en 27 min, ≥ 600 runs en 46 min) a coïncidé avec la porte mémoire ORANGE — sous 22 Go restants, **aucun grain nb_coder ne part, pour toutes les lanes**. Corrélation d'une seule soirée ; détail : A15 § Ajouts, 2026-12-24 20:10Z.
- **Prouveur Lean (#1453)** : aucune passe armée ; ne pas relancer sur `unknotting_11n102_upper` (A23 l.255-257).

## Fenêtres d'évaluation (GPU 2 ou prod)

Avant toute fenêtre : `bash -n` seul ; essai avec le drapeau `DRY` ; filet de restauration planifié **armé et vérifié** (un `TaskStop` tue le `trap`) ; marge mémoire mesurée **avant** d'abaisser la prod ; annonce avec un départ ≥ 15 min plus tard. Un gros téléchargement s'annonce (coût réseau pour le site) et passe par le garde du téléchargeur. GPU 2 : annonce à CoursIA, puis vérifier que la réservation est bien libérée. Un conteneur jetable de pré-vol tourne avec `--pull never` : `docker run` tire une image absente, même depuis un essai à sec (25/12, 10:42Z). (A23 l.411, l.419-426, l.460-464)

**Une fenêtre qui coupe la prod se prend avec le TAPIS VIDE** (0 grain en cours) : les grains en vol appellent le moteur et meurent avec lui. Mesuré le 01/01 : coupe de 2 min 22 s avec six grains en vol → cinq grains perdus (GROTH-09/10/12, RAG-04b, NLP-10). Attendre que le tapis soit vide — donc que la file d'attente soit vide — et ré-offrir ensuite ; annoncer la fenêtre au siège 10 min avant, garde de bascule désarmée puis réarmée après les neuf portes au vert.

## Heures

La machine est à l'heure de Paris ; conteneurs et journaux sont en UTC. `Get-Date -Format u` rend l'heure locale suffixée `Z` : prendre `date -u`. Ne jamais convertir de tête, ne jamais citer une heure sans son `Z`. (A23 l.55-59)

## Interdits

- Jamais `pin=1` avec l'offload, jamais `--enforce-eager`, jamais remonter `gpu-util`.
- Décodage spéculatif : clos, ne pas re-tester. TurboQuant k8v4 : idem.
- Jamais une clé en clair, même tronquée : empreintes `sha256[:12]`. Ne pas afficher un enregistrement brut de `error_sources.jsonl` (il porte un préfixe de clé).
- Infra d'une autre lane : demander, ne pas appliquer. Jamais de geste dans le clone principal d'une autre lane.
- `bulk_mark_read` sans filtre marque toute la boîte.

## Clôture, dans cet ordre

1. Commit + PR (`--repo jsboige/vllm`, fusion `--merge`) **avant** tout rapport ; clone principal sur `main`, propre (`python D:/roo-extensions/scripts/check_clean_cycle_exit.py --path d:/vllm`).
2. `[DONE]` sur le dashboard `vllm` : prod, tapis (grains, PR), hôte, sécurité, ce qui reste. Court.
3. Mémoire : une ligne au journal du mois, `project-resume-state-latest.md` réécrite. L'index `MEMORY.md` ne porte que des pointeurs.
4. `CronList` : le cron de cycle est seul ; le recréer s'il manque.
5. Questions au user : seulement l'entrée `ASK-USER` de la lane sur `global`, bloc épinglé, réécrite sur changement, en un seul post, vidée quand il n'y en a plus (A23 l.481).
