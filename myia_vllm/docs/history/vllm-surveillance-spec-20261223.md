<!-- Spec du cycle de surveillance vllm telle qu'elle était le 23/12/2026 (482 lignes), avant son allègement. Texte intégral, lignes inchangées : la ligne N de ce fichier = ligne N−1 d'origine. Seules différences : cette ligne, et les adresses IP et noms de tiers masqués (dépôt public). -->
---
description: Cycle surveillance vllm (2 h à :17) — la spec versionnée du cron, prod ai-01 UNIQUEMENT (tout autre siège → wrapper du siège)
---

# Cycle surveillance vLLM (2 h à :17) — spec versionnée

**Le cron ne porte qu'une ligne : `/vllm-surveillance`** (+ fallback chemin ci-dessous). Tout changement de spec passe par un commit/PR sur ce fichier — plus de spec volumineuse inline dans le prompt cron. Convention flotte 07-08/10/2026 (« la spec vit dans le dépôt »), fermée à 3/3 sièges.

Fallback si le skill ne charge pas : lire ce fichier (`d:/vllm/.claude/commands/vllm-surveillance.md`) et l'exécuter tel quel. **Fin de cycle : re-armer le cron** (`CronCreate`, **cadence 2 h à :17**, session-only) et vérifier par `CronList`.

**⏱ CADENCE 2 h à :17** (mandat user 06/12 14:53Z, « raccourci ton cron et relance tout le travail en souffrance » ; était 6 h depuis le 24/11). Expression `17 */2 * * *`, heure **locale** de l'hôte ; l'heure affichée du prochain tir comprend le décalage propre au job. À chaque cycle : watch §5quater (prefix-hit, preemptions, re-prefill) + **marge commit hôte (§3, seuil 85 %)**.

**Comment lire ce fichier** (amincissement du 15/12, demande user 09:25Z) : c'est la **liste de contrôle** du cycle — commandes, seuils, règles courtes. La spec complète d'avant allègement (tout le détail daté : « mesuré le … ») est conservée à l'identique dans **`myia_vllm/docs/history/vllm-surveillance-spec-20261215.md`** (ci-dessous « règles ») ; chaque renvoi `règles l.N-M` en donne les lignes. **Un renvoi s'ouvre quand son signal se présente** (`Read` + `offset`), jamais d'office. Un nouvel enseignement daté et long s'écrit dans « règles » (section *Ajouts*, en fin de fichier) ; la spec ne garde que la règle courte.

**Lectures lourdes → sous-agent `model: "haiku"`** : les tableaux entiers (`roosync_dashboard` `section:"all"`), les fichiers de plus de 500 lignes et les archives de condensation se lisent par un sous-agent `general-purpose` avec `model: "haiku"`, qui rend une liste **verbatim** (id, auteur, horodatage, ligne citée) de ce qui vise `myia-ai-01:vllm` ou demande un geste de la lane. La lane principale n'ouvre elle-même que des extraits bornés (`intercomLimit`, `Grep`, `offset`/`limit`) ; le jugement, la décision et la vérification restent chez elle.

## ⚠️ Portée : à n'exécuter que sur le siège qui porte cette prod (ai-01)

Cette spec décrit la prod **ai-01** : `127.0.0.1:5002`, les conteneurs `myia_vllm-*`, le watchdog hôte, `/dev/shm`, `fstier-prune`. **Sur un autre siège, ces objets sont absents par conception** — `:5002` muet, `docker ps --filter name=myia_vllm` vide ou conteneur `myia_vllm-medium-muse-glimmer-15` introuvable y sont **l'état nominal, pas une panne** :

- ne pas en poster d'escalade ;
- ne pas demander de GO pour « recréer » un service que ce siège ne porte pas ;
- exécuter le wrapper du siège au lieu de cette spec : po-2028 → `vigie-vllm-po2028` (moteur `voltron-harness` sur `127.0.0.1:5028` derrière le service `:5029`, loopback, sans clé) ; po-2025 → `vigie` (FrogNano sur `:5003`) ; service d'embeddings → `myia_vllm:surveillance-embeddings` (12 h, écrit pour le siège po-2026 ; le service tourne sur po-2023 depuis le 20/10). La liste n'est pas exhaustive : `vigie` est versionné dans ce dépôt (`.claude/commands/`), `vigie-vllm-po2028` vit hors dépôt, dans le `~/.claude/commands/` du siège po-2028.

Avant tout signalement : **ce siège est-il censé porter cet objet ?** Deux fausses escalades « `:5002` attendu, indisponible » ont été postées depuis po-2028 (25 et 26/11 ; déclencheur probable, non établi) — règles l.54-60.

## Prod concernée (état 2026-12-21 02:30Z : Muse Glimmer 1.5 30B ; Qwen4 = rollback)

**Muse Glimmer 1.5 30B en prod depuis le 21/12 02:30:00Z** (bascule sur GO user du 21/12 00:41Z, fenêtre annoncée sur `global` à 02:18Z, coupure 5 min 50 s) — `GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM` (révision `27363bc1`, dense 30B, 52 couches dont 13 d'attention pleine et 39 à fenêtre glissante, KV fp8) sur `127.0.0.1:5002`, GPUs 0/1 en **PP=2 avec plafond de pré-remplissage 512 adaptatif depuis le 23/12 09:30:11Z** (TP=2 avant), profil **`medium-muse-glimmer-15.yml`**, gpu-util **0,90** (`GPU_UTIL_MUSE15`), `max-num-seqs 32`, 262 144 servi, **noms servis `qwen4-35b-a3b` + alias `qwen3.6-35b-a3b` et `swift-1.5-27b`** (les appelants ne changent rien) + `muse-glimmer-15-30b`. **Raisonnement `medium` par défaut** (`--default-chat-template-kwargs` ; un appel le remplace par `chat_template_kwargs: {"reasoning_effort": "low|medium|high|xhigh"}`). **Texte seul : une requête portant une image est refusée en 400** (« At most 0 image(s) may be provided ») = comportement attendu, pas une panne. **Image maison `vllm-openai-muse15-test:tiers-v1`** (vLLM 0.35.0rc1.dev928 + correctifs de la lane pour les tiers KV ; recette `myia_vllm/_iteration_log/muse_glimmer_15_eval/tiers_image/` ; le support amont a été fusionné le 21/12 00:31:57Z (vllm#75696, `db427dc2d09f`) mais aucune image amont ne le contient à 04:00Z ; le snapshot servi porte la tour vision : « texte seul » vient de l'image maison). **Tiers KV ACTIFS** : RAM 16 GiB depuis le 23/12 (`--kv-offloading-size 16`, total des 2 rangs ; 32 avant) + disque (`/kv-tier-fs`, filtre d'admission `MYIA_FS_ADMIT_MIN_HITS=2`) — attendu : `/dev/shm` du moteur ≈ **17G/40G**, **KV 2 492 280 jetons au boot** en PP=2 (9,51 requêtes de 262 144 jetons ; 3 114 999 en TP=2). Conteneurs : `myia_vllm-medium-muse-glimmer-15` · `myia_vllm-watchdog-muse-glimmer-15` · `myia_vllm-wedge-telemetry-muse15`. **GPU 2 = CoursIA** (training quand occupé, 78-300 MiB quand libre — un GPU 2 chargé n'est PAS une anomalie vllm). **Rollback armé = Qwen4** (prod du 13/12 23:05:36Z au 21/12 02:30Z) : `bash myia_vllm/scripts/medium_model_switch.sh qwen4 --apply` (≈ 5 min de coupure : boot Qwen4 mesuré à 4 min 02 s le 20/12 ; sur GO user + fenêtre annoncée) — profil `medium-qwen4-35b-a3b.yml`, image amont `vllm/vllm-openai:nightly-5a571ad7`, gpu-util 0,86, **KV 1 187 246 jetons au boot**, sans tiers KV (conteneurs `myia_vllm-medium-qwen4-35b-a3b` · `myia_vllm-watchdog-qwen4-35b-a3b` · `myia_vllm-wedge-telemetry-qwen4`) ; 2ᵉ ligne de repli : `medium-swift15-27b-fstier.yml` + image `vllm-openai-v0340-fsadmit:v1`. Mesures et recettes : `myia_vllm/_iteration_log/muse_glimmer_15_eval/ROUND2_20261221.md` ; texte intégral de l'ère Qwen4 : règles l.64.

**Limites du conteneur Swift** (= l'ancienne prod `medium-swift15-27b-fstier.yml`, 2ᵉ ligne de repli après Qwen4 ; mesurées 24/11, `Maintenance#303`) : `mem_limit 48g`, `memswap_limit 48g`, `pids_limit 512` ; à l'intérieur 32,8 GiB de shmem = le tier KV RAM de 32 GiB, `memory.events.max = 65 912` refus d'allocation à la limite, `oom 0`. **Toute baisse de plafond sans baisse du tier aggrave ces refus.** Règles l.66.

**Limites du conteneur Muse** (profil `medium-muse-glimmer-15.yml`, 21/12) : `mem_limit 64g`, `memswap_limit 64g`, `pids_limit 512`, `/dev/shm` **privé** de 40G (`shm_size`, pas d'`ipc:host`) où vit le tier KV RAM de 16 GiB. **Toute baisse de plafond sans baisse du tier aggrave les refus d'allocation.**

**NE JAMAIS modifier/redémarrer sans GO user.** Jamais `pin=1` avec l'offload (`cudaHostRegister` WSL2 falsifié ×2). Si un boot-OOM récidive malgré 0.70 : fait nouveau majeur — diagnostiquer GPU 0 au moment du boot, ne pas rebaisser mécaniquement.

**★ Bande VRAM Muse** (boot du 21/12 02:30Z, gpu-util 0,90) : sous charge à 02:48-04:05Z, 21 925-21 952 / 20 768-20 774 MiB (5 relevés en 77 min, cycle 03:45Z compris) ⇒ **marge GPU 0 ≈ 2,6 GiB** (24 564 MiB au total) — bande confirmée sur un premier cycle, sous charge de flotte seulement : la consolider encore (charge nb_coder, longue durée). Seuil d'alerte **proposé, non calibré sur une panne Muse** : GPU 0 > 24 100 MiB (celui de l'ère Qwen4). **Ne pas remonter gpu-util** ; toute nouvelle valeur = fenêtre annoncée sur GO user.
**★ Bande VRAM du ROLLBACK Qwen4** (boot du 14/12 11:37Z, gpu-util 0,86) : à froid 22 483 / 21 694 MiB, en régime 23 207-23 223 / 22 406-22 418 MiB ⇒ **marge GPU 0 ≈ 1,3 GiB** (24 564 MiB au total). Sous charge réelle le 14/12 en 0,88, GPU 0 est monté à 24 024-24 041 MiB (marge 523-540 MiB) avant les deux WEDGE — lien VRAM ↔ blocage **supposé, non établi**. Seuil d'alerte **proposé, non calibré sur une panne** : GPU 0 > 24 100 MiB. **Ne pas remonter gpu-util** ; toute nouvelle valeur = fenêtre annoncée sur GO user. Règles l.70.

**★ Un « DOWN » du watchdog HÔTE (`Watchdog-vLLM-API`) n'est PAS une panne moteur** : mesuré 23-24/11, 92 % des sondes DOWN à ±2 min d'un échec de session `wsl.exe` de la série Maintenance, pendant que le moteur servait. **Avant tout geste** : sonde indépendante `curl`, `RestartCount`/`StartedAt`, sondes de décodage in-stack. Règles l.72.

**★ Un `[DONE] [WATCHDOG] vLLM :5002 RESTAURE` n'est PAS un redémarrage moteur** : le watchdog hôte constate `DOWN` puis `RESTAURE`, il n'exécute rien (26/11 : 9 paires DOWN/RESTAURE sur un moteur qui n'a jamais redémarré). ⇒ **Avant de relayer un `RESTAURE` : `docker inspect … StartedAt`/`RestartCount`** ; ne pas écrire « restauré » pour ce que le moteur n'a pas cessé de faire. Règles l.74.

**★ Un `RestartCount` qui passe de 0 à 1 SANS ligne `RESTARTING` = le moteur est mort seul et Docker l'a relancé (`restart: unless-stopped`) — le watchdog n'a pas agi** (17/12 04:43:15Z, 3e WEDGE) : chercher pourquoi **dans le profil du watchdog** avant de conclure à une cause moteur. **Lire sa bannière à chaque cycle** (`docker logs --tail 4000 myia_vllm-watchdog-muse-glimmer-15 2>&1 | head -2`) : elle doit dire `Watchdog v6.3 for Muse Glimmer 1.5 30B` (`v6.4` une fois le correctif du 22/12 déployé). La v6.2 imprimait les compteurs en 32 bits (awk `%d`) et devenait aveugle au-delà de 2³¹ jetons d'invite cumulés (≈ 65 h après un boot) : `WEDGE-UNKNOWN`, relance au 3ᵉ cycle (≈ 6 min) au lieu du 1ᵉʳ (≈ 2), garde « compteurs qui avancent » hors service. Règles § Ajouts (17/12 05:34Z).

**★ Un `StartedAt` qui bouge AVEC une ligne `RESTARTING` au journal du watchdog, et un `RestartCount` revenu à 0 = relance du watchdog** (17/12 08:18:54Z, 4e WEDGE, première relance effective de la v6.3) : lire la chronologie dans son journal (`WEDGE … fail 1/2` → `RESTARTING` → premier `OK`) et dans celui du moteur (`Application startup complete` = retour réel ; le premier `OK` du watchdog vient ≈ 7 min plus tard, pendant la grâce de chauffe). Ses deux lignes portent le même horodatage : c'est celui du début d'itération. Tous les compteurs sont remis à zéro ; relire `last-result.json` de nbaudit quand le blocage tombe sur son passage horaire (`:12Z`). Règles § Ajouts (17/12 08:16Z).

**★ Une ligne `RESTARTING` suivie d'un conteneur `Exited (137)` et d'un `health=000` = la relance a échoué et le moteur est resté à terre** (22/12 10:07Z, premier WEDGE de Muse : « PID … is zombie and can not be killed », puis le watchdog v6.3 a dormi 600 s ; `unless-stopped` ne relance pas un conteneur arrêté par l'API). C'est une panne, donc une réparation sans GO : garder le journal (`docker logs --tail 4000 … > .tmp/…`), puis **`docker start myia_vllm-medium-muse-glimmer-15`** (jamais un `compose up`), prévenir `global` avec l'heure du début, et les 9 portes au retour. La v6.4 fait ce `docker start` elle-même. Chronologie : `myia_vllm/_iteration_log/muse_glimmer_15_eval/PANNE_20261222.md`.

**★ ANNONCER LA FENÊTRE SUR `global` AVANT TOUT RESTART MOTEUR (leçon 01/11, 21:11Z).** Même un restart court ou de validation : deux sous-agents `swift-reader` de CoursIA (954 s et 958 s, ~95k tokens) ont été coupés sans fichier écrit par deux redémarrages non annoncés. Le GO user autorise le geste, il ne dispense pas d'annoncer : message `global` avec **heure de début + durée attendue**, avant le geste. Non annoncé = vécu comme une panne chez le voisin, et une perte de travail réelle.

**★ Un pilote NVIDIA (ré)installé PENDANT que la VM Docker tourne tue le moteur et casse le hook GPU** (26/11) : les deux workers TP sortent sur `torch.AcceleratorError: CUDA error: unknown error`, puis **tout conteneur `--gpus` échoue au create** (`prestart hook #0`). ⇒ ce n'est ni le profil, ni l'image, ni un drapeau : **ne pas toucher au profil**. **Tant que la sonde de hook échoue, ne pas relancer le moteur**, et ne pas lire le `health=000` qui en résulte comme un wedge ; `RestartCount=0` ne dit pas que rien n'a été tenté. Remède : **reboot d'hôte** = seul chemin mesuré sur ce poste (il tue le scheduler du tapis) ; `wsl --shutdown` = précédent po-2023 (≈ 23 s), transposition SUPPOSÉE, **premier geste à essayer**, reboot en repli. Le geste coupe les conteneurs partagés et, pour `wsl --shutdown`, Ubuntu (runners CI, `fstier-prune.timer`) ⇒ **il s'escalade (`global` + `machine`), il ne se fait pas d'office**, même prod arrêté. Sonde de hook et diagnostics en trois lectures : règles l.78. 27/11 : l'installateur était `NVIDIA App.exe` (parent de `setup.exe`) ; panne fermée par le reboot d'hôte de 17:54:17Z. **Pour affirmer « le processus X est vivant », filtrer par nom, jamais par PID seul.** Règles l.80-82.

## ⚠️ Discipline fuseaux (piège vérifié)

Hôte = Europe/Paris (UTC+2 en heure d'été, **UTC+1 depuis le passage à l'heure d'hiver le 2026-10-25**) ; conteneurs, `StartedAt`, logs RSM = UTC ; `docker logs --since/--until` prend l'heure LOCALE. Ancrer sur l'epoch, suffixer les heures citées (`12:32Z`).

**`Get-Date -Format u` rend l'heure LOCALE avec un suffixe `Z`** : un horodatage qui ressemble à de l'UTC et ne l'est pas (faux signalement du 08/10 ; récidives 24/11 et 11/12 avec `ls --time-style=…Z`). Ne jamais convertir de tête : `date -u`, l'epoch, le timestamp du magasin, `[DateTimeOffset]::UtcNow`, `datetime.now(timezone.utc)`, `TZ=UTC ls --time-style=…`. **Vérifier la conversion avant de poster une heure** — un signalement horodaté faux est un signalement faux. Règles l.88.

## ⚠️ `docker logs --since` INFIBLE depuis le 30/08 → `--tail` uniquement

Le chemin lecture-complète (`--since`, `--tail` géant) voit le segment MORT du journal ; le petit `--tail N` (≈2 500-4 000 lignes watchdog, ≤ 5 000 moteur) atteint le segment vivant. Symptôme : `--since 12h | grep -c` = 0 alors que `--tail 2` est frais → c'est CE bug, pas un service arrêté. Borner chaque segment lu et raisonner en comptes absolus.

**Un `--tail N` plus grand que le segment vivant rend 0 ligne, pas le segment entier (mesuré 30/10 18:1xZ).** Le moteur avait 8 918 lignes vivantes : `--tail 9000` en rendait 8 918, `--tail 10000` et `--tail 20000` en rendaient **0**. Le `grep -c 'out of memory'` de la spec affichait donc « 0 » sur un flux vide, depuis un nombre inconnu de cycles : **un zéro qui ne mesurait rien**. D'où le `wc -l` à côté de chaque comptage ci-dessous, et le `--tail 5000` côté moteur (environ 2 h de journal sous charge, ce qui couvre un cycle).

## (1) Check prod read-only

```bash
curl -s -o /dev/null -w "%{http_code} %{time_total}s\n" --max-time 8 http://127.0.0.1:5002/health
docker inspect myia_vllm-medium-muse-glimmer-15 --format 'RC={{.RestartCount}} status={{.State.Status}} health={{.State.Health.Status}} StartedAt={{.State.StartedAt}}'
docker logs --tail 5000 myia_vllm-medium-muse-glimmer-15 > .tmp/eng.log 2>&1; echo "lignes=$(wc -l < .tmp/eng.log) oom=$(grep -ac 'out of memory' .tmp/eng.log)"   # lignes=0 => instrument aveugle, pas « 0 OOM »
nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader
docker ps --filter name=myia_vllm --format '{{.Names}}\t{{.Status}}'
# /dev/shm du MOTEUR : PRIVÉ sur Muse (attendu ≈ 17G/40G) ; sur les rollbacks ipc:host = fuite à chaque boot, cf. encadré ci-dessous
MSYS_NO_PATHCONV=1 docker exec myia_vllm-medium-muse-glimmer-15 df -h /dev/shm | tail -1   # sans MSYS_NO_PATHCONV : df: 'C:/Program Files/Git/dev/shm': No such file (mesuré 09/12, cycle O)
# wedge : le signal faisant autorité = la sonde décodage du watchdog (pas la télémétrie seule)
docker logs --tail 4000 myia_vllm-watchdog-muse-glimmer-15 2>&1 | grep -E "WEDGE health|CRASH-LOOP|RESTARTING|BOOT-STALL" | grep -vE '^\s'
docker logs --tail 4000 myia_vllm-watchdog-muse-glimmer-15 2>&1 | grep -c 'OK health=200 decode=200'
# élagueur du tier fs (minuterie systemd DANS WSL depuis le 20/11) : état frais + disque invité au-dessus du plancher 40 GiB + cap (0 = pression disque C:, voir ci-dessous)
python -c "import json,datetime as d;s=json.load(open('d:/vllm/myia_vllm/logs/fstier_state.json'));a=(d.datetime.now(d.UTC)-d.datetime.fromisoformat(s['ts_utc'].replace('Z','+00:00'))).total_seconds()/60;c=s['space_checks']['/mnt/c'];print('pruner age=%.0f min tier=%.1f GB cap=%.1f GB guest_free=%.1f GB c_free=%.1f%% errors=%s'%(a,s['bytes_total']/1e9,s.get('cap_bytes',-1)/1e9,s['space_checks']['guest_root']['free_bytes']/1e9,100*c['free_bytes']/c['total_bytes'],s.get('errors_count')))"
```

**⚠️ Sonder le port publié par `127.0.0.1`, JAMAIS par `localhost`** (mesuré 25/11) : la branche IPv6 (`::1`) échoue par épisodes de 5 à 15 min alors qu'IPv4 sert — `200` en 3,3 ms sur `127.0.0.1:5002/health` la même seconde où `localhost` time-oute à 12 s ; la porte de capacité du tapis rend alors `gate-unknown` (exit 3). **Un `000` sur `localhost` n'est pas un moteur mort** : contre-mesure in-stack (`docker exec … curl 127.0.0.1:5002/health`). La **copie déployée** du watchdog hôte sonde toujours `localhost` (demande à Maintenance le 25/11, sans échéance) : son `LastTaskResult` `1`/`2` ne dit rien du moteur. Règles l.113-121.

- **Élagueur du tier fs — âge > 35 min ou disque invité < 40 GiB libres = organe mort, réparer dans le cycle.** Il tourne par `fstier-prune.timer` dans Ubuntu (la tâche Windows du même nom reste **désactivée**, pour n'avoir qu'un seul planificateur) ; sans lui, le disque invité de 1,08 To partagé avec le cache HF et les runners CI se remplit (20/11 : `Errno 28` côté moteur, ENOSPC sur les runners). Plafond depuis le 23/12 : `min(100 Gio, tier + invité libre − 40 Gio, tier + place déjà prise et vide dans ext4.vhdx + marge de C:)` ; attendu **`cap` = 107,4 GB** même quand C: est sous sa réserve. **`cap=0 GB`** = l'image disque n'est plus lue (`errors` de `fstier_state.json` ; chemin dans `fstier-prune.service`) ou n'a plus de place libre. Diagnostic : `wsl.exe -d Ubuntu -u root --exec journalctl -u fstier-prune.service -n 20`. Règles l.123-125.
- **Attendu** : health 200 (<10 ms), RC stable, OOM 0, 3 conteneurs Up, sondes `OK health=200 decode=200`, bannière du watchdog `Watchdog v6.4 for Muse Glimmer 1.5 30B`, **KV 2 492 280 jetons au boot** (PP=2, gpu-util 0,90 ; 3 114 999 = moteur revenu en TP=2), `/dev/shm` du moteur ≈ 17G/40G. Les références Qwen4 (KV 1 187 246, marge GPU 0 ≈ 1,3 GiB, gpu-util 0,86) et Swift (VRAM à froid et en charge, seuil GPU 0 > 23 000 MiB, gpu-util 0,71, KV 793 516, porte 0,70) décrivent **les rollbacks**. Règles l.127.
- **Muet plus de 20 min = message au user.** Maintenance le prévient par Telegram si `:5002` se tait plus de 20 min (depuis le 23/12 09:55Z). Avant une coupure qui peut durer plus : `powershell -NoProfile -ExecutionPolicy Bypass -File C:\ProgramData\maint-scripts\watch_hub_services.ps1 -Announce vllm -Minutes 60 -By 'lane vllm' -Why '<raison>'` ; au retour, prévenir Maintenance.
- **★ Sidecars en `Created`** après une fenêtre d'image (04/12) : plus aucune sonde de décodage in-stack (le `grep -c` rend 0, ce qui ressemble à un wedge) ni purge shm-orpheline avant restart. ⇒ **lire `docker ps --format '{{.Names}}\t{{.State}}'` avant de conclure.** Remède : **`docker start myia_vllm-watchdog-muse-glimmer-15 myia_vllm-wedge-telemetry-muse15`** (jamais un `compose up` nu : le hash de config recréerait le moteur). À vérifier **à chaque cycle qui suit une fenêtre d'image**. Règles l.129.
- `StartedAt` stable vs cycle précédent ; un déplacement avec RC=0 = restart externe → identifier la cause (penser à `autoheal` : `docker ps | grep -i heal`, redémarreur concurrent INVISIBLE, RestartCount flat). **Dérive VRAM** : un high-water d'allocateur n'est pas une fuite — **deux points ne font pas une pente** (09/10). Règles l.131.
- **★ `StartedAt` qui bouge sur les TROIS conteneurs ensemble, `Created` inchangé, `RC=0`, aucune ligne `RESTARTING` = le démon Docker a redémarré, pas le moteur** (11/12) : aucun 5xx côté moteur, **compteurs remis à zéro**, et le `RESTAURE` du watchdog hôte qui suit clôt ici une **vraie** coupure — **seul `StartedAt` les distingue**. Aucune action : consigner l'heure et la cause, ne pas ouvrir d'incident. Règles l.133.
- Toute requête ≥ ~100K tokens **affame les nouvelles arrivées** ; un WEDGE `fail 1/2` (jamais 2/2) pendant une sonde prefill ou un gros prompt est le comportement attendu, **y compris déclenché par nos propres sondes de banc** ⇒ un WEDGE pendant un gros prefill = attendre le post-mortem avant d'agir ; le moteur est sain. Règles l.135.
- **★ La latence `kv_offload_tiering_lookup_async_delay_seconds` n'est PAS une latence disque** (03/12) : c'est l'attente d'un step ; en régime sain elle reste à 15-18 s. **Ne PAS alerter sur ce compteur.** Le vrai discriminant est la **saturation KV**. Un cycle alerte sur : (i) une **sonde cliente de 8 tokens > 30 s** ; (ii) `kv_cache_usage_perc` **≥ 95 %** *avec* `num_requests_waiting` **≥ 5** — saturation de capacité, pas panne, le levier est de déplacer la charge mécanique (rôle haiku) vers les tiers plus petits, pas de redémarrer ; (iii) une sonde watchdog `decode=000` **répétée sur ≥ 30 min** avec des compteurs qui avancent de quelques jetons par minute (`WEDGE-BUSY` en série). **Protocole de contre-épreuve** : deux prompts jamais vus + un prompt au préfixe chaud, `max_tokens: 8`, budget 90 s chacun — si les trois attendent pareil, c'est la file ; si seul le prompt chaud attend, c'est le chemin de chargement du tier. Règles l.137-141.

### ⚠ `/dev/shm` hôte — fuite à chaque boot (mesurée 20/10)

**Depuis le 21/12 (Muse) le `/dev/shm` du moteur est PRIVÉ** (`shm_size 40g` dans le profil) : attendu ≈ 17G/40G (région `vllm_offload_*.mmap` de 16 GiB + blocs `psm_*` transitoires), alerte **proposée** si > 38G (il reste < 2G aux blocs transitoires) ; une génération morte n'y laisse **rien** (le montage disparaît avec le conteneur) : ni purge ni recette d'orphelins sur cette prod. **Tout ce qui suit (fuite à chaque boot, purge à deux étages, recette manuelle, seuil > 45G) décrit les profils `ipc:host` = les rollbacks Qwen4 et Swift.**

Le moteur est le **seul conteneur `ipc=host`** de la machine : **tout ce qui vit dans ce shm est à nous**. Plancher légitime = le tier lui-même + les blocs `psm_*` transitoires de la génération courante ; **tout le reste est orphelin** (chaque génération morte laisse ses `psm_*` et `sem.mp-*`). Règles l.145.

Un `/dev/shm` plein = ENOSPC pour les blocs suivants → **crash moteur** ; sous charge (fenêtre Minimax) la marge est le facteur limitant. **Seuil d'alerte : > 45G utilisés (≈ 72 %).**

**★ `/dev/shm` est un tmpfs PAR distribution WSL (mesuré 11/12).** La prod vit dans celui de Docker Desktop (`docker exec … df -h /dev/shm` : 32/63 Go) ; celui d'Ubuntu est un autre montage, vide (0/63 Go). Une purge lancée par `wsl -d Ubuntu … rm -f /dev/shm/vllm_offload_*` ne voit donc **jamais** le tier, et ses comptes vides ne mesurent rien : passer par `docker exec` (recette ci-dessous) ou `docker run --rm --ipc=host`. Coût mesuré : l'évaluation Qwen4 de 13:16Z a été refusée 33 fois par son garde, 25 min d'arrêt inutiles.

**★ Une région `vllm_offload_*.mmap` orpheline bloque TOUT redémarrage** (01/11 : `Insufficient space in /dev/shm` → boucle de crash, 91 min d'indispo). Correctif déployé le 01/11 (PR #318) : purge automatique à deux étages (entrypoint du moteur ; watchdog par `docker exec` avant son `docker restart`). **Diagnostic** : `docker logs --tail 50 <c> | grep 'shm-orphan purge'` — présent = le correctif a tourné (chercher ailleurs) ; absent = entrypoint ancien ou purge en échec → **recette manuelle ci-dessous, immédiatement**. Au boot d'un tier 32 GiB, une ligne `rm …` doit figurer parmi les premières : son absence est le **diagnostic**, pas une hypothèse. ⚠️ Le nom de la région N'EST PAS FIXE : un nightly écrit le tier en ~29 tranches `…mmap.1 … .N` (04/12, 1 crash de rollback) — le glob des purges est `/dev/shm/vllm_offload_*`, insensible au suffixe ; un shm **plein de petits fichiers** au même total n'est pas une fuite. Règles l.151-154.

**★ Une complétion réelle, jamais `health=200`, comme porte d'image (mesuré 04/12).** Le nightly ci-dessus a répondu `/health` 200 en 4,7 ms, servi un appel d'outil correct, et pourtant ne produisait qu'un jeton répété sur **six** chemins (`/v1/completions` brut inclus, temp 0,7 identique à 0). `health` et même un outil réussi ne mesurent pas les logits : toute bascule d'image se juge sur une **réponse de texte vérifiée pour son contenu** (« combien font 17×23 » → `391`), plus la vérification du ratio de cache et d'un replay.

**★ Sur Muse, l'organe de recette d'un boot est `prod_gates_muse.py`** (21/12) : `python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py --out .tmp/<nom>.json` — 9 portes (santé, 4 noms servis, contenu `391`, effort par défaut vérifié sur le **prompt rendu** par `/tokenize`, refus des images en 400, compteurs des tiers, journal, 2 sidecars, `/dev/shm`), exit 0 / 1 / 2 ; à lancer après tout boot, toute bascule, tout `StartedAt` qui bouge. Quatre lectures pièges, mesurées aux deux premiers cycles : (a) le réglage par défaut ne se prouve PAS sur du texte généré à température 0 (593 vs 704 jetons pour le même réglage sous 4 requêtes étrangères : le moteur n'est pas invariant au batchement) ; (b) la sonde de décodage du watchdog Muse ne contrôle que le code HTTP — `enable_thinking:false` est sans effet sur ce gabarit et `max_tokens 8` est consommé par le raisonnement (réponse vide en 200 = normal) ; (c) **pré-remplissage lent (modèle dense)** : 47 595 jetons en 21,06 s sur une carte (≈ 2,3K jetons/s, mesuré le 21/12 en TP=1) — pendant qu'un gros prompt se remplit, chaque requête en décodage n'avance que d'un jeton par pas, donc un `WEDGE … fail 1/2` pendant un gros prompt est attendu (règle déjà vraie sur Qwen4, voir ci-dessus) : ne pas agir avant le post-mortem ; (d) **la porte `log` lit le DÉBUT du segment vivant** : `engine_log` balaie `--tail` en descendant depuis 20 000 (mesuré le 21/12 05:50Z : `--tail 2000` ne joignait plus les lignes de boot sur 5 823 lignes vivantes → 8/9 sur un moteur sain ; 9/9 après correction).

**Recette manuelle (repli, si le correctif est absent ou en échec) — PROFILS `ipc:host` SEULEMENT (rollbacks Qwen4 et Swift), jamais sur le conteneur Muse (shm privé : aucune orpheline n'y survit)** — ne supprime que les fichiers **antérieurs au démarrage du conteneur** (exemple : le rollback Qwen4) :

```bash
docker inspect myia_vllm-medium-qwen4-35b-a3b --format '{{.State.StartedAt}}'   # borne (UTC)
MSYS_NO_PATHCONV=1 docker exec myia_vllm-medium-qwen4-35b-a3b sh -c \
  'find /dev/shm -maxdepth 1 -type f ! -newermt "2026-10-20 10:25:05" -print -delete'
```

**Nettoyer après toute fenêtre d'éval et après tout `down/up`** — les pages tmpfs comptent dans le commit hôte ; c'est là que la fuite se matérialise. Règles l.166.

## (2) Condensation (logs roosync)

**★ Précondition — le build servi contient-il le correctif ?** (ajouté 30/11) : une mesure de condensation ne dit **rien** du code si le vintage servi précède le correctif. Commandes ci-dessous, avant tout comptage ; le sha de `build-info.json` **est** la réponse. S'il est en retard : ne pas conclure sur le code, et citer le triplet avec son vintage ; déployer (`npm --prefix $D run build` publie un vintage immuable, bascule `build-current` atomiquement et hot-swappe les hôtes vivants) puis bumper le pointeur parent (`chore(submodule)` sur roo-extensions) **appartient à la lane propriétaire** — demander sur son dashboard, ne pas faire. **Lecture seule dans son checkout** : jamais de `fetch` ni de `checkout` dans `/d/roo-extensions/mcps/internal` (règles, Ajouts 16/12 21:35Z).

```bash
D=/d/roo-extensions/mcps/internal/servers/roo-state-manager
cat $D/build-current; cat "$D/$(cat $D/build-current)/build-info.json" | cut -c1-200
# Le main distant se lit par ls-remote (n'écrit nulle part) ; deux sha égaux = servi à jour.
SERVI=$(python -I -c "import json,sys;d=sys.argv[1];print(json.load(open(d+'/'+open(d+'/build-current').read().strip()+'/build-info.json',encoding='utf-8'))['sha'])" $D)
MAIN=$(git ls-remote https://github.com/jsboige/jsboige-mcp-servers.git refs/heads/main | cut -c1-40)
[ "$SERVI" = "$MAIN" ] && echo "servi = main ($SERVI)" || echo "servi $SERVI != main distant $MAIN : écart à qualifier par le propriétaire"
```

**Emplacement** : `%TEMP%\roo-state-manager-logs\`, **un fichier PAR PROCESS RSM** (`roosync-<YYYYMMDD>.log`, puis `-1.log`, …) — un grep sur le seul fichier du jour rend un zéro qui ne mesure rien : concaténer tous les fichiers du jour et ceux de la veille.

```bash
L="$LOCALAPPDATA/Temp/roo-state-manager-logs"; D=$(date -u +%Y%m%d)
cat "$L"/roosync-$D*.log > .tmp/rsm_today.log; ls "$L" | grep -c "roosync-$D"   # nombre de process
grep -aiE 'condensat' .tmp/rsm_today.log | grep -avE 'LLM config:|cloud fallback condensation succeeded'
grep -aE '\[(ERROR|WARN)\]' .tmp/rsm_today.log | grep -avE 'LLM config' | tail -20
# gardien de taille du résumé : Swift d'abord (voir ci-dessous)
for p in 'Summary exceeds size limit, auto-condensing' 'Auto-condensed Summary (attempt' \
         'Auto-condense Summary attempt 1 failed' 'Auto-condense Summary: LLM did not converge'; do
  printf '%5d  %s\n' "$(grep -ac "$p" .tmp/rsm_today.log)" "$p"; done
```

Burst ≥ 12 évts/min = jest (paths `dashboard-test-*`/`__test-data__`) ; vrai échec prod = minute isolée à 1-2 évts.

- **Deux chemins, deux ordres** (code RSM lu le 22/11, `tools/roosync/dashboard.ts`). **Génération du statut et du résumé : le cloud d'abord**, depuis #4434 (17/11) — `#2719 cloud fallback condensation succeeded` est **le chemin nominal**, pas un signe de panne de Swift ; levier `CONDENSE_SUMMARY_CLOUD_FIRST=0`.
- **Gardien de taille du résumé** (« Summary exceeds size limit, auto-condensing », résumé > 5 Ko) : **Swift d'abord**, puis le cloud, puis une troncature déterministe. Défaut connu **#4872** (roo-extensions), mesuré comme survivant au rebuild de RSM (28/11) ⇒ **citer le triplet (déclencheurs / troncatures / succès) + le vintage, et ne pas sonner** ; à relayer au propriétaire s'il persiste, sans rien redémarrer ici. **Piège de lecture** : « `pass deadline reached the cloud reserve` » dit que le **primaire** est refusé, pas que le cloud a manqué — lire la séquence **complète** du `pid`. Une troncature est une **perte d'information** : ne jamais la relayer comme un état acceptable. Règles l.198-205.
- Le banner « Condensation LLM config » **EST dans le log**, à `[INFO]` toutes les 5 min — c'est le battement qui prouve que la condensation est configurée sur notre moteur ; on le filtre (`grep -v 'LLM config:'`) pour ne garder que les événements. Règles l.207.
- **⚠️ Tout WARN `DashboardTool` se lit AVEC ±3 lignes de contexte avant d'être relayé** (21/10 : un WARN entouré de fixtures jest relayé comme un fait prod). Un WARN isolé sans son voisinage n'est pas un événement. Règles l.209.
- `[MessageManager] … G:\…`, `Inbox cache rebuild hit its budget`, `Explicit-id population approaching starvation` : **périmètre RSM, pas vllm** — à relayer au propriétaire, pas à traiter ici. Règles l.211.
- **⚠️ Débordement de fenêtre (400 « maximum context length »)** : c'est l'**auto-compact de Claude Code** qui est en cause, PAS un paramètre RSM (borné en octets, 51 200 max) ; la parade est côté hub (règle claudish #431 : router **cette requête** vers le cloud dans le même tour, **jamais de retry local**) — **mesuré par le hub le 29/11 : #431 couvre le cas texte pur**, donc un 400 de fenêtre côté moteur **n'est plus à rendre comme une panne**. **Discriminant exact : le champ `error_body`** de `error_sources.jsonl` (le middleware stocke la réponse du moteur) — « at most 4 image(s) » = refus **media**, à sauter ; « maximum context length is 262144 tokens » = débordement. Ne plus heuristiquer sur `body_bytes` (invalide sur un corps multimodal). Première occurrence texte pur où **le client voit l'erreur** = à rendre au user ET à claudish. Règles l.213-223.

## (2bis-a) Watchdog HÔTE `Watchdog-vLLM-API` — livraison des alertes (depuis #595/#598, 24/11)

```bash
L=/c/ProgramData/maint-scripts/logs
tail -4 "$L/vllm-watchdog.log" | cut -c1-170
for f in vllm-watchdog-undelivered.jsonl vllm-watchdog-undelivered.corrupt.jsonl; do
  [ -s "$L/$f" ] && echo "PENDING $f : $(wc -l < "$L/$f") ligne(s)" || true; done
pwsh -NoProfile -Command "(Get-ScheduledTaskInfo -TaskName 'Watchdog-vLLM-API').LastTaskResult"
```

**Non vide, ou `LastTaskResult=5` = alerte NON livrée** → poster son contenu à la main via `roosync_dashboard(action:"append")` (messageId de la ligne) et escalader ; la ligne n'est retirée du journal qu'après acceptation par la CLI. **Le code de sortie de la tâche ne mesure pas la santé moteur** : `0` moteur UP · `1` DOWN stack présent · `2` DOWN stack absent / docker injoignable · `5` alerte non livrée · `124` self-timeout. Critère de clôture de #595 : 24 h sans bloc **sans identifiant** dans les fichiers Drive `workspace-vllm.md`/`global.md` :

```powershell
$root='G:\Mon Drive\Synchronisation\RooSync\.shared-state\dashboards'
foreach($f in 'workspace-vllm.md','global.md'){
  try { $t=[IO.File]::ReadAllText((Join-Path $root $f)) }
  catch { "{0}: ILLISIBLE ({1})" -f $f,$_.Exception.Message; continue }
  $blocks=[regex]::Matches($t,'(?m)^### .*myia-ai-01\|vllm-watchdog\r?\n(?!\[msg: )')
  "{0}: blocs watchdog SANS identifiant = {1}" -f $f,$blocks.Count }
```

**Une lecture en échec n'est PAS un zéro** : le `try/catch` rend l'échec visible (`ILLISIBLE`) — un `0` non accompagné d'erreur seulement est une mesure ; une lecture G: lente (73 s mesurés) n'est pas une preuve de panne, relire avant de rapporter. Pour travailler sans G: : copier les deux fichiers en local (`.tmp/`) et pointer `$root` vers la copie. **Un append MCP ne réécrit pas nécessairement le fichier Drive**, et `global.md` peut rester orphelin jusqu'au prochain export horodaté : ne pas conclure « la CLI ne marche pas » sur le seul fichier. Règles l.235-248.

## (2ter) Tapis nb_coder — cœur du producteur

```bash
CONV=$(ls -d /d/vllm/.tmp/nbcoder/conveyor-* 2>/dev/null | sort | tail -1)   # run VIVANT = le plus récent (un chemin figé pointe sur un run mort : mesuré 25/11, `20261120` figé dans la spec alors que `20261124` tournait)
echo "conveyor vivant: $CONV"
tail -3 /d/vllm/.tmp/nbcoder/feeder/feeder.log | cut -c1-180          # dernière ligne > 1 h = feeder mort
tail -2 "$CONV/live/scheduler.jsonl" | cut -c1-220   # "held … pending=0 active=0" répété = plus rien à lancer maintenant
python -I -c "import json,sys,collections;L=[json.loads(l) for l in open(sys.argv[1],encoding='utf-8') if l.strip()];print(dict(collections.Counter((e.get('kind'),e.get('reason')) for e in L)));print('dernier tick',L[-1]['ts'])" "$CONV/live/scheduler.jsonl"   # kinds/réasons du run entier
python -I -c "import json,sys,datetime as d,collections;s=json.load(open(sys.argv[1]));g=s.get('grains',{});nb=sorted(v['not_before'] for v in g.values() if v.get('not_before'));print('grains',dict(collections.Counter(v.get('status') for v in g.values())),'prochain not_before',d.datetime.fromtimestamp(nb[0],d.UTC).isoformat() if nb else '-','state_age_min',round((d.datetime.now(d.UTC)-d.datetime.fromisoformat(s['updated'])).total_seconds()/60))" "$CONV/live/state.json"
wc -l "$CONV/queue.jsonl" /d/vllm/.tmp/nbcoder/feeder/pending.jsonl   # file du scheduler · restant à nourrir
```

**Deux files, deux rôles** (chemins mesurés 24/11) : `<conveyor-*>/queue.jsonl` = ce que le scheduler peut lancer, 1 ligne par grain — le répertoire change à chaque relance (`20261120`, `20261124`, …), d'où la ligne `CONV=` ci-dessus ; `feeder/pending.jsonl` = ce que le feeder n'a pas encore poussé, avec son `not_before`.

- **Pas d'état figé dans cette spec** : il se lit par les commandes ci-dessus (`state.json`, `scheduler.jsonl`). **`held gate-unknown`** (`last_gate.error: timed out`, exit 3) = la porte de capacité, processus hôte, n'a pas atteint le moteur : un échec du chemin hôte (§1), pas un verdict — le scheduler retient le grain, à bon escient. Règles l.264.
- **Le journal se lit par `kind`/`reason`**, pas seulement par la dernière ligne (schéma `{"ts","kind","reason","pending","active","gate"}` ; les `relache-probe-error` portent `key` et `detail`). **`relache-probe-error` est un moniteur gratuit de l'épuisement du seau REST** (« API rate limit exceeded ») : la citer au rapport avec ses heures. Règles l.266.

**★ `gate-unknown` est la signature d'une INDISPONIBILITÉ MOTEUR, pas d'un défaut de route (mesuré 27/11).** Sur le run `20261127` (démarré 05:55:44Z, moteur arrêté de la veille 15:58:57Z jusqu'à 17:59:46Z) : **1 261 `gate-unknown`, tous entre 05:55:49Z et 17:54:10Z** — donc *exactement* la fenêtre sans moteur — puis, dès que le moteur répond, **346 `gate-red` + 51 `gate-yellow` + 0 `gate-unknown`** (premier `gate-red` à 18:21:52Z, la porte laisse ~22 min de chauffe). Deux conséquences : (a) un `gate-unknown` postérieur à un boot **est** un signal, alors qu'en fenêtre d'indispo c'est le comportement attendu et il ne faut pas l'attribuer au correctif #610 ; (b) comparer deux runs exige de **séparer les ticks d'avant et d'après le boot**, sinon un run qui a traversé une panne paraît atteint d'un défaut de route qu'il n'a pas.

- **★ Sur Muse, un jaune de la porte n'est pas une saturation (mesuré 21/12, cycle 03:45Z).** Depuis le boot de 02:35:50Z : 34 ticks journalisés = 20 jaunes + 14 rouges, 0 vert ; les 14 rouges tiennent dans les 17 min qui suivent le boot (02:38:35Z → 02:52:16Z : file soutenue pendant que le retard de la flotte se pré-remplit), jaunes seuls ensuite. À 04:00-04:05Z le jaune vient de la règle de file (`waiting` = 1 avec `running` ≤ 3) alors que KV ≤ 24,6 % et 0 préemption : les seuils (`swift_capacity_gate.py` : rouge = `running` ≥ 12, préemption ou file soutenue ; jaune = `waiting` > 0 ou `running` ≥ 8) ont été calibrés sur Swift/Qwen4. **Avant d'écrire « porte bloquante » : lire `pending`** — avec `pending=0` et `PENDING-EMPTY`, l'arrêt vient de l'offre, pas de la porte. Un recalibrage adossé à l'usage KV = changement de harnais à proposer, pas un réglage d'urgence. Les 11 `gate-unknown` de l'heure 02 = exactement la coupure de la bascule (02:30:26Z → 02:35:31Z).
- **★ Un scheduler mort sur `subprocess.TimeoutExpired` de la sonde de capacité** (`nb_coder_scheduler.py:1405`, `timeout=30`, mesuré 09/12) : **un défaut du harnais sk-agent, jamais du moteur — relancer, ne pas bricoler** (à porter au harnais, jamais corrigé dans un arbre épinglé). **Relance** : le lanceur lit `rev-parse HEAD` de l'arbre ; ne pas contourner la garde `unexpected harness HEAD` (exit 2). Recréer l'arbre en **clone indépendant, jamais en worktree** (`git clone --quiet --no-checkout D:/roo-extensions/mcps/internal <T>` puis `checkout --detach <sha>` ; `.git` doit être un dossier) — la garde #2123 du `Claude-Worker` retire, à chacun de ses départs (6 h à :44:08 locales), toute worktree de sous-module créée hors de `D:/roo-extensions`, même avec un processus vivant dedans. **`ls` de l'arbre en tête de §2ter** : un scheduler qui tique n'est pas la preuve que son arbre existe. Chauffer le noyau Rust avant d'appeler le lanceur (sa garde fail-closed de 30 s rend `exit 3` sur un noyau à froid). Recette complète : règles l.270.
- **★ Le scheduler a un gardien indépendant de la session — ne jamais le lancer à la main sans compter d'abord.** La tâche planifiée `vllm-nbcoder-keepalive` (toutes les 10 min, `D:\Production\nbcoder\keepalive_nbcoder.sh` + `.vbs`) compte les interpréteurs `nb_coder_scheduler.py` et ne lance le lanceur de production que s'il n'en reste aucun, puis **devient** lui (`exec`, politique `IgnoreNew`) ; `KEEPALIVE_DRY=1` n'imprime que la décision. (a) avant tout lancement à la main, compter ; (b) un scheduler disparu revient dans les 10 min : lire `D:\Production\nbcoder\keepalive.log` **avant** de relancer ; (c) `Get-ScheduledTaskInfo -TaskName vllm-nbcoder-keepalive` fait partie de §2ter. Limites : exige une session Windows ouverte (`Interactive`) ; ne fournit pas de grains et ne relève pas la porte de capacité. **Une instance lancée à la main reste l'enfant de la session qui l'a lancée et meurt avec elle** (mesuré 15/12 : scheduler disparu à la fermeture de la session rendue, gardien parti à +10 min). Règles l.272.

**★ `LastTaskResult=2147946720` (`0x800710E0`) sur `vllm-nbcoder-keepalive`, tâche `Running` = le scheduler tient l'instance — pas un échec (mesuré 13/12, cycle AK).** Le gardien fait `exec` vers le lanceur de production : depuis le tir du 12/12 07:59:12Z la tâche **est** le scheduler vivant, et la politique `IgnoreNew` refuse chaque tir de plus — code `0x800710E0`, « requête refusée ». Le résultat de la tâche ne dit donc rien de la santé du tapis : le verdict reste le **compte d'interpréteurs** `nb_coder_scheduler.py` et le **dernier tick** de `scheduler.jsonl`.

- **★ Un `held capacity-target` avec la porte VERTE n'est pas un défaut** (28/11) : le ramp (`--ramp 4,6,8`) borne le **TOTAL** des requêtes moteur — `floor = max(len(active), gate.running)`, `budget = max_active - floor` ; la charge de la flotte compte autant que celle du tapis. C'est le mandat « ne consommer que le mou » : **ne pas relever le ramp pour « débloquer »** sans mesure du mou réel ; il ne monte que par `_maybe_promote`. Règles l.276.
- **★ La file du tapis peut être VIDE parce que le FEEDER est mort — le lire, pas le supposer plein** (28/11). Feeder mutualisé `nb_coder_feeder.py` (dans `servers/sk-agent/harness/nb_coder/` de l'arbre épinglé) : `--pending <pending.jsonl> --queue <conveyor>/queue.jsonl --state-dir <conveyor>/live --checkout D:/CoursIA --lane myia-ai-01:vllm` (`--once` = une passe d'observation). `pending.jsonl` se reconstruit par **`nb_coder_reserve.py --checkout … --lane … --json reserve.json`** (`pool_a` = feuilles ouvertes, non livrées, non tenues), une ligne par feuille — schéma **fermé** (`ITEM_FIELDS`) : `issue`, `notebook`, `source_nb`, `meta_from`, `claim`, `max_stage` 5, `repair_rounds` 3. Le feeder revalide chaque ligne sur données vivantes avant de la pousser : une ligne fausse est **supprimée**, jamais rejouée. Règles l.278.
- **Jambe IMPLICIT du garde de claim** (28/11) : une PR ouverte d'une lane tierce qui référence l'issue occupe le grain **à toute date**, que ses fichiers soient ou non disjoints des `--paths` ; sur une issue de **lot**, une seule PR d'un autre grain gèle le lot. Arbitrage du coordinateur (28/11, option a : croiser les fichiers de la PR occupante, fail-closed si illisible) dispatché à `myia-ai-01:CoursIA-2` — la lane vllm ne code rien de ce côté. Règles l.280.

**Ne JAMAIS re-nourrir #28017/#28018** (faux-positifs de l'extracteur, déjà réglés hors tapis). Quarantaine `not_before` = retry une fois la date passée ; un scheduler qui n'a plus de grain n'est pas une panne. **Périmètre Rust std (11/12, c0300 du coordinateur CoursIA)** : 9 lots (#27745, #27777, #27884, #27790, #27933, #27982, #27948, #27842, #27967) plus les specs #29181 et #30357 ; exclus #27937 (pause ICT), #27844 (jusqu'à #31289) et les jumeaux C#. Hors de ce périmètre, toute alimentation se fait d'abord en accord avec le coordinateur (§6). **Mesuré 11/12 12:07Z** (`nb_coder_reserve.py`, données vivantes) : `pool_a=0` — dans les 9 lots, ni feuille libre ni pli encore plié ; les 32 plis de `pool_b` appartiennent à l'Epic Origami (#26510, #26512, #26513), hors périmètre nommé ⇒ question a/b/c posée à CoursIA sur `global` (`ai01-vllm-gisement-rust-lots-vides-20261211t1252z`). **Un `pool_b` non vide ne dit pas que le travail est autorisé** : lire le `lot` de chaque pli avant de nourrir. Vérifier avant de relancer : pid du scheduler, drivers détachés (un `TaskStop` tue l'arbre), révision du harnais dans `jsboige-mcp-servers` (la copie `myia_vllm/scripts/adoption/nb_coder` est gelée — user 22/11).

## (2bis) Producteur de pré-audit (nbaudit) — une ligne, à lire chaque cycle

```bash
cat "$LOCALAPPDATA/nbaudit/last-result.json"
```

`{"ts":…,"runner_rc":…,"deliver_rc":…,"ok":…,"consecutive_failures":…}` — état du **dernier** passage horaire. `ok:false` ou `consecutive_failures > 0` = **le producteur de dossiers preaudit est mort** (les consommateurs Hermes/NanoClaw retombent alors en audit *full-read*, plus coûteux pour eux). Un `consecutive_failures` qui monte = panne installée, pas un incident d'une heure.

**Couverture** : le runner ne sert que les séries configurées (`17107`, `17239`, `17357`, `17692`, `19451` ; scoping par série dans `nb_audit_hourly.ps1`, le `--subpath` de la série large suit la vague en cours) — un carnet **hors périmètre** n'aura jamais de dossier preaudit, panne ou pas : vérifier le périmètre (`gh api repos/jsboige/CoursIA/issues/<n>`, REST) avant d'expliquer une absence par la panne. Le runner saute de lui-même tout carnet `.ipynb` touché par l'une des 50 PRs ouvertes les plus récentes (échec du scan = fail-open). Vagues 2-4 autorisées (feu vert user 08/10 soir), une vague à la fois ; ne pas basculer tant qu'un carnet de la vague en cours peut encore recevoir un dossier. Règles l.292.

**⚠️ Lectures GitHub en REST, jamais en GraphQL.** Le budget **GraphQL** est compté **par UTILISATEUR** : toutes les lanes de toutes les machines partagent **un seul seau de 5 000/h**. ⚠️ **`gh api rate_limit` ne voit pas cette panne** — il peut annoncer `graphql` à 4 967/5 000 pendant que tout appel GraphQL est refusé. **REST est par UTILISATEUR aussi** (corrigé le 25/11) : seau `core` de 5 000/h partagé par toutes les lanes et tous les jetons utilisateur, épuisé ≥ 5 fois le 25/11 ; **un jeton d'installation d'App GitHub a son PROPRE seau**. **Une lecture qui rend vide pendant une de ces fenêtres est une panne d'instrument, jamais « rien de neuf »** — attendre le reset et relire ; sonder `gh api rate_limit` (seau REST) avant une campagne. Appels en **bulk** (`--paginate --jq`, `--json`, un `search` unique), jamais item par item. Règles l.294.

- **`ok:true` ne dit pas « tout publié »** (mesuré 11/12 : 0/1 dossier publié, carnet refusé en 400 « maximum context length » que le producteur compte comme réussi) : chercher `not published` dans `%LOCALAPPDATA%\nbaudit\logs\hourly-<AAAAMMJJ>.log` (encodage mixte : `grep -a` n'en voit que les rares lignes en UTF-8 — à lire en binaire). Un carnet refusé ainsi n'aura pas de dossier tant que la fenêtre du modèle ne grandit pas : à signaler, pas une panne du producteur. Règles l.296.
- **Pourquoi lire ce fichier** : le passage a été mort **37 h** (07/10 → 08/10, 32 échecs) sans que rien ne le dise — la tâche se lisait `Ready` / `LastTaskResult 0` (le lanceur `.vbs` ne rend rien). **Un livrable qui sort 0 après l'échec de son producteur cache la panne** : vérifier la santé du producteur, jamais le statut du livrable. Règles l.298.

## (2bis-c) Organe des escalades — `exit 1` est un défaut CONNU, partagé (mesuré 27/11)

**Ne pas le re-diagnostiquer à chaque cycle, et ne pas dupliquer l'escalade : elle existe.** Mesuré sur ce siège le 27/11 06:10Z : `exit 1`, `ERROR: 1 dashboard(s) illisible(s) sur 95 — mesure partielle, codes 0/2/3 non fiables` ; 908 lectures du store, 903 ok, **5 muettes** (`tools-call`, `TimeoutError after 10 s`) ; compteur **71 échéances dépassées / 12 en attente / 76 réparées**.

- Ce n'est **PAS le bearer** (`ORGAN_ENV_FILE` déjà posé sur ce siège) ; le défaut est le **lecteur d'ARCHIVES** (tableau déclaré par le listing, absent du miroir local) — propriétaire = dépôt **`roo-extensions`**, organe partagé, pas ce workspace.
- Ce qu'un cycle fait : exécuter l'organe, rapporter le triplet `overdue/waiting/repaired` **comme donnée**, **ne rien conclure** sur les codes 0/2/3 tant qu'un tableau manque, **ne pas poster de `[DEGRADED]` de plus** ; un `[REPAIRED]` ne viendra que d'un run complet. Budget de temps : 60 à 120 s — jamais au milieu d'un enchaînement chronométré.
- **`exit 0` ne veut pas dire « flotte saine »** : le compteur porte **les autres sièges**, pas le nôtre. Ne jamais s'approprier les échéances des voisins : les signaler, ne pas les solder. Règles l.304-308.

## (3) Santé G:/ DriveFS (fail-closed RSM si pathologique)

```bash
df -h /g | tail -1
timeout 30 sh -c "echo probe > '/g/Mon Drive/Synchronisation/RooSync/.vllm-probe.tmp'" && rm -f '/g/Mon Drive/Synchronisation/RooSync/.vllm-probe.tmp' && echo OK || echo KO
```

Écriture KO/timeout > 30 s = DriveFS hang → le noter au rapport, ne pas boucler sur les posts dashboard (ils échoueront), et le signaler à roo-extensions (le dossier #4131 suit la bascule PG).

**Où vit le stockage du moteur** (mesuré 25/11) : les deux disques qui portent la prod sont sur **C:** — `Ubuntu\…\ext4.vhdx` (1 002 Go : tier KV disque, cache HF, runners CI) et `Docker\wsl\disk\docker_data.vhdx` (697 Go, journaux de conteneurs inclus). ⇒ **un D: saturé ne menace pas le moteur** ; c'est **C:** qui compte. Un `[STOP][DISK]` se traite en **trois lignes** : ce que la lane a écrit dans la fenêtre (volume + preuve), ce qu'elle peut retirer (lot **nommé**, preuve « 0 conteneur ne le monte »), l'état **mesuré** de D:/C: — **jamais un `du -sh /d/*`** (scan lourd, écarté par Maintenance). `docker system df` rend un inventaire à transmettre, pas un lot à retirer. Règles l.319.

**Marge commit hôte — seuil 85 %** pour tout travail lourd (prouveur, `lake build`) :

```bash
powershell -NoProfile -Command "\$m=Get-CimInstance Win32_PerfRawData_PerfOS_Memory; \$c=\$m.CommittedBytes/1GB; \$l=\$m.CommitLimit/1GB; 'Committed {0:N1}/{1:N1} GB = {2:N1}% (marge libre {3:N1} GB)' -f \$c,\$l,(100*\$c/\$l),(\$l-\$c)"
```

- **Seuil 85 % franchi** (09/10 : 90,1 % ; 26/11 : 99,7 %) : **premier consommateur `vmmemWSL`**, pas `Code.exe`. À ce niveau **on ne lance AUCUN travail lourd et on signale**, on ne bricole pas (`.wslconfig`/`wsl --shutdown` = hors périmètre vllm, et `wsl --shutdown` tuerait moteur **et** hub) ; la VM WSL2 étrangle alors ses propres sessions `wsl.exe` pendant que **le moteur, lui, sert**. Règles l.327-329.
- **★ Levier mesuré le 11/12 — le cache de fichiers de la VM se rend** : `wsl -d Ubuntu -u root -- sh -c 'sync; echo 1 > /proc/sys/vm/drop_caches'` (fichiers seuls : ni shmem ni pages anonymes) a fait passer le commit de 401,3 à 379,2 Gio en 5 min ; `autoMemoryReclaim=gradual` ne suffit pas quand la VM n'est jamais inactive. **Il n'ouvre pas à lui seul la porte du tapis (90 %)** (≈ 22 Gio rendus) ; l'écart hors processus reste à attribuer (piste `LightingService`, demandée à Maintenance le 11/12). Règles l.331.
- **Toujours citer Go engagés + Go de plafond, jamais un pourcentage seul** : le plafond de commit varie avec le fichier d'échange en gestion automatique (11/12 : 427,1 → 403,3 Go en 6 h sans qu'un octet de plus soit engagé) — ne pas lire une hausse de % comme une consommation nouvelle. Règles l.333.
- **★ Garde mémoire bornée — régime convenu par écrit avec Maintenance (11/12)** : le geste `drop_caches` fait effet **~3 min après** son lancement, et la marge rendue est reprise en **7 à 16 min** la nuit (35-40 min le jour). **Quatre bornes, toutes obligatoires** : une fin datée ; `echo 1` seul, jamais le cache shared ; au plus un geste toutes les 10 min ; journal daté et compteur publié (gestes, Gio rendus). Une garde **permanente** n'a **pas d'accord** en l'état — si le besoin dure, le poser au registre, ne pas l'installer. Ne jamais lancer une seconde garde tant que la précédente vit. **Un creux n'est pas la fin de l'épisode** ; ce qui revient n'est **pas** établi comme étant le cache de fichiers de la VM. Règles l.335.

## (4) Prouveur Lean (#1453) — état : AUCUNE passe armée

Passe 23 close le 08/10 : **le blocage est un trou de bibliothèque, pas de harnais** — `oneStepWitnesses` retourne `[]` (`ReidemeisterCombinatorial.lean:166-172`). **Ne pas relancer de passe sur `unknotting_11n102_upper`** tant que l'énumération n'est pas implémentée (verrou = réponse coordinateur / tâche bibliothèque). Si une NOUVELLE passe est armée (lanceur `myia_vllm/scripts/adoption/prover_1453/`, pattern `run_passNN_*.sh`) : lancement **seulement** si marge < 85 % **ET** à la fenêtre **:30Z** (jamais à cheval sur le runner nbaudit **:12Z**) ; `cp` backup `.pre-passNN` avant ; **écrire la marge lue dans le post de lancement** ; compter TRUE_PLACEHOLDER avant/après ; verdict honnête sur #1453 + DM coordinateur. Règles l.337-341.

## (5) SÉCURITÉ standing — delta IP externes avec 200

Source : `/logs/error_sources.jsonl` DANS le conteneur (toutes requêtes). **Aggréger sur `x_forwarded_for`, JAMAIS sur `client`** (le champ client ne montre que la passerelle Docker 172.19.0.1).

```bash
MSYS_NO_PATHCONV=1 docker exec myia_vllm-medium-muse-glimmer-15 python3 -c "
import json,time,collections
now=time.time(); W=7*3600; tot=collections.Counter(); ok=collections.Counter()
for line in open('/logs/error_sources.jsonl',errors='ignore'):
    try: r=json.loads(line)
    except: continue
    if now-(r.get('ts') or 0)>W: continue
    ip=(r.get('x_forwarded_for') or '?').split(',')[0].strip()
    tot[ip]+=1
    if (r.get('status') or 0)==200: ok[ip]+=1
[print('%16s tot=%-5d 200=%d'%(i,t,ok[i])) for i,t in tot.most_common(25) if ok[i]>0 and not i.startswith('172.')]
"
```

**Clés refusées connues** (relevés 11/12) : `108.165.33.236` (`Go-http-client/1.1`, `/v1/models`, empreinte `fp=1f7f6080cb65`, 0 succès sur 772) ; `193.233.92.231` (≥ 6 empreintes en rotation, tout en 401 : un scanner) ; `«adresse masquée»` = Q94. **La porte tient, ce n'est pas une utilisation : une ligne au rapport, pas une enquête.** Règles l.362.

**Carte connue (mise à jour 08/10)** : **J.** = `«adresse masquée»` + `«adresse masquée»` (RGAA, confirmé user 08/10 — PAS C.) + IPv6 déclarée `«adresse masquée»` (jamais observée au 08/10 ; toute apparition = J., ne pas alerter) · **C. : PAS encore observée** (annoncée plus mesurée ; attribution future par clé scopée, plus par IP) · site (hairpin) `«adresse masquée»` · poste user Paris `«adresse masquée»` (Q13 répondue 08/10 : « sans doute mon IP parisienne », SUPPOSÉ, Free, trafic arrêté depuis le 01/10) · po-2027 `«adresse masquée»` + **`«adresse masquée»` (IP sortante mobile, auto-signalée par po-2027 le 10/10 — 2ᵉ IP connue de la machine, ne pas alerter)** · web1/web2 `«adresse masquée»`/`«adresse masquée»` · familles mobiles Free `92.184.x`/`88.183.x`. **Nouvelle IP non réclamée avec des 200 = alerte user immédiate dans le cycle + entrée registre.** Jamais d'attribution par géoloc registre seule (leçon : l'IP « allemande » était le site lui-même). Le census complet vit en mémoire : `project_vllm_external_ip_census_20261007.md`.

### (5bis) Consommateurs externes — clé scopée `external-vllm` (J. / C.)

**Empreinte `45BDC569E1E3`.** Noms autorisés : `frognano-4b`, `mini`, `swift-1.5-27b`, `qwen3.6-35b-a3b` — les deux derniers sont **le même moteur** (vérifié 08/10 : les deux rendent `200` en OpenAI **et** en Anthropic, `served_by=qwen3.6-35b-a3b`). Tout cloud (`glm-5.3`…) = **403**, sans clé = **401**. Cap **2 requêtes concurrentes** par clé.

**ACTIVE et EFFECTIVE — preuve produite le 08/10** : matrice vérifiée avec la clé résolue par po-2025:claudish sur `/v1/messages/count_tokens` (route **sans inférence**) ; seul le **refus distinct et nommé** (`[InboundKey] … is not permitted`) prouve que l'allowlist est chargée et mord — pas un 401 générique. **La remise aux externes est débloquée** (geste user). Piège : `config.json` porte `${EXTERNAL_VLLM_KEY}`, une *référence* — tester le littéral rend un 401 qui imite une clé morte. Règles l.370.

À relever chaque cycle (mandat user 08/10 : « tu relèveras régulièrement les traces ») :

- **Delta d'IP avec 200** (script §5) — J. a ≥ 2 IPv4 mesurées + 1 IPv6 déclarée ; **C. n'a jamais été observée**, sa première attribution se fera **par clé**, pas par IP. Toute IP hors carte avec des 200 reste une **alerte user immédiate**.
- **Volumétrie** : le census **par clé** (`inbound_key`) vit côté hub → à demander à po-2025:claudish (non bloquant). Côté moteur, on ne voit que l'IP.
- **Piège de lecture** : `max_tokens < 256` ⇒ **réponse vide** (budget consommé par le thinking) alors que le moteur est sain ; sur `/v1/messages`, le premier bloc est `type=thinking`.
- **Levier si dérapage** : la clé se **révoque seule**, sans toucher `VLLM_API_KEY_MEDIUM` — c'est le contrôle prévu.

Règles l.372-377.

### (5ter) Census de trafic moteur — qui charge `:5002` (ajouté 09/10)

**Pourquoi ce census** : le 09/10 il a révélé **~60 req/min soutenues (≈ 3 600/h)** sur la prod, composition documentée nulle part ; il explique aussi le high-water VRAM du §1. Le middleware `error_source_capture` journalise `user_agent`, `auth_prefix`, `body_bytes`, `model`, `path`, `status` — tout est déjà là. Règles l.381.

**⚠️ Le log TOURNE vite** (4 395 lignes ≈ **1,2 h** au débit mesuré) : une fenêtre demandée il y a 6 h **n'existe plus**. Toute question sur une fenêtre passée doit être posée **avant** rotation, ou couverte par une agrégation persistante. **La rotation suit la charge (mesuré 11/12 16:35Z)** : 22 746 lignes couvraient 3 j 5 h (08/12 11:35Z → 11/12 16:35Z) à ~4 req/min — lire les bornes du fichier (`min`/`max` de `ts`) avant de dater un comptage, et écrire la date, pas l'heure seule.

```bash
MSYS_NO_PATHCONV=1 docker exec myia_vllm-medium-muse-glimmer-15 python3 -c "
import json,time,collections,hashlib
now=time.time()
rows=[json.loads(l) for l in open('/logs/error_sources.jsonl',errors='ignore') if l.strip()]
rec=[r for r in rows if now-(r.get('ts') or 0)<=12*3600]
span=max(1,(rec[-1]['ts']-rec[0]['ts'])/60) if rec else 1
print('lignes %d  fenetre %.1f min  ~%.1f req/min'%(len(rec),span,len(rec)/span))
print('--- UA ---')
for u,c in collections.Counter((r.get('user_agent') or '?')[:34] for r in rec).most_common(8): print('%6d %5.1f/min %s'%(c,c/span,u))
print('--- cle (empreinte SEULE, jamais de prefixe publie) ---')
for a,c in collections.Counter(r.get('auth_prefix') or 'NONE' for r in rec).most_common(4):
    print('%6d %s'%(c,'NONE' if a=='NONE' else 'fp='+hashlib.sha256(a.encode()).hexdigest()[:12]))
print('--- taille de corps ---')
b=collections.Counter()
for r in rec:
    n=r.get('body_bytes') or 0
    b['<1K' if n<1000 else '1-10K' if n<10000 else '10-100K' if n<100000 else '100K-1M' if n<1000000 else '>1M']+=1
for k in ['<1K','1-10K','10-100K','100K-1M','>1M']: print('%6d %s'%(b[k],k))
print('--- statut ---'); print(collections.Counter(r.get('status') for r in rec).most_common(4))
"
```

**Attendu / à interpréter** :

- Sondes watchdog `ua=curl` ~2/min, `"Reply with the single word: ok"` : normal. Condensation `ua=Python-*` « expert en synthèse … 15 Ko » : normal, horaire.
- **Clé unique `fp=<MEDIUM>` en tête** : la clé partagée des consommateurs internes (hub claudish, sk-agent, Roo, sondes) — **vérifier l'identité de la clé AVANT toute conclusion de sécurité**, côté hôte (`.env`), en n'imprimant que des `sha256[:12]`. L'empreinte du census est celle de l'`auth_prefix` (`"Bearer " + clé[:17] + "..."`), jamais de la clé : la forme ci-dessous recalcule l'empreinte du census pour chaque clé du `.env` — **sans rien recopier de la clé dans la commande** :

  ```bash
  python -I -c "
  import hashlib
  vals={}
  for l in open('d:/vllm/myia_vllm/.env',encoding='utf-8',errors='replace'):
      if '=' in l and not l.strip().startswith('#'):
          k,v=l.strip().split('=',1); vals[k.strip()]=v.strip().strip(chr(34)).strip(chr(39))
  for k,v in vals.items():
      if 'KEY' in k.upper() and v: print('%-28s fp=%s'%(k,hashlib.sha256(('Bearer '+v[:17]+'...').encode()).hexdigest()[:12]))
  "
  ```

- **Clé hors des connues** (`MEDIUM`, `MEDIUM_VL`, `MINI`, `MICRO`, `external-vllm`) = anomalie → §5 (alerte) + registre. **Nuance** (25/11) : une empreinte absente du `.env` et vue **uniquement en `status 401`** est une clé **refusée** — la porte tient ; la signaler avec son IP et son agent, sans l'annoncer comme une utilisation non autorisée.
- **⚠️ Une clé connue ne dit RIEN sur le client** (arbitrage po-2025, 09/10) : le hub claudish appelle `:5002` sous MEDIUM pour *tous* ses clients — la clé est un **seuil de sécurité**, pas un **discriminateur d'identité**. Pour attribuer une charge, le discriminant est la **TAILLE DES CORPS** (`body_bytes > 100 Ko`) ; un client interne qui boucle pèse autant qu'un externe.
- **`body_bytes` > 100 Ko = requêtes long-contexte** : ce sont elles qui pilotent le high-water VRAM ; un client qui boucle là-dessus se voit ici **avant** de se voir en VRAM.
- **★ L'attribution par consommateur EXISTE côté moteur** (mesuré 04/12) : le middleware journalise **`x_claudish_machine`** (le **siège**), **`x_claudish_client`** (le **client** dans le siège), `x_forwarded_for`, `x_real_ip`, `user_agent` — une question de charge (« qui charge `:5002` ? ») se répond **en mesurant le log du moteur**, sans campagne côté hub ; la borne « le hub est minoritaire » est **retirée**, à ne plus propager.

Règles l.408-427.

### (5quater) Charge Minimax/failover — amortissement des préfixes (ajouté 19/10, mandat user « surveiller l'utilisation comme le feu »)

**Contexte** (19/10) : moteur onboardé comme marche de failover Minimax ; régime sain = chaque tour ne paie que son **delta** (gros prefill payé une fois) ; pathologie = **re-prefill massifs récurrents** quand le working set dépasse la capacité KV. Position lane : cap progressif, routage-cloud avant le mur. Règles l.431.

**À relever chaque cycle tant que la charge Minimax est active :**

1. **Hit rate prefix** (compteurs `/metrics`, reset à chaque boot — noter l'âge moteur) : `curl -s http://127.0.0.1:5002/metrics | grep -E '^vllm:(prefix_cache_queries_total|prompt_tokens_cached_by_source_total)'`. **⚠ FORMULE CANONIQUE** : ratio = `Σ prompt_tokens_cached_by_source_total{device,host,disk,p2p} / prefix_cache_queries_total`. **`prefix_cache_hits_total` compte le DEVICE SEUL** — lu seul, il a fabriqué une fausse panne (« 2,8 % » alors que le vrai ratio était **86 %**). En croisière longue le ratio doit **monter** ; vrai ratio plat ~0 avec des corps >100K en jeu = **amortissement cassé** → alerte user + registre — vérifié sur la formule complète avant de publier.
2. **Signature re-prefill** (census §5ter) : même IP/empreinte avec `body_bytes > 100K` **répétés à cadence de tour** (au lieu de delta 1-10K) = le client re-paie tout son contexte à chaque tour.
3. **Préemptions** : `vllm:num_preemptions_total` (reset au boot) qui **monte en continu** = saturation KV réelle (plus discriminant que la VRAM). `kv_offload_cpu_cache_usage_perc` est une gauge in-flight, PAS une jauge de remplissage.
4. **Wedge watch renforcé** : les prefills géants affament les sondes (GEN_TIMEOUT 90 s) ; `WEDGE fail 1/2` pendant un gros prefill = attendu ; `2/2` → vérifier d'abord que des sessions longues sont en vol avant de conclure à une panne.
5. **Escalade = décision user, jamais auto** : si préemptions récurrentes + hit rate cassé + re-prefill massifs → (a) **marge commit d'abord** (§3), (b) **ré-éval NVFP4**. **TQ k8v4 dominé par nvfp4 sur chaque métrique mesurée — ne jamais re-tester.**

Règles l.433-443.

## (5quinquies) Veille amont — UN appel REST par cycle (ajouté 05/11, mandat user)

**Pourquoi cette section** : le 04/11 le user a trouvé deux de nos artefacts amont en attente de **notre** réponse depuis six semaines et dix jours — la spec n'avait aucun volet de veille amont ; nos propres commentaires créent des artefacts publics que personne ne relit. Règles l.447.

**Règle** : une seule passe, **REST uniquement** (jamais GraphQL — seau partagé 5000/h par utilisateur), **1 requête par artefact**, en fin de cycle. Un artefact qui a bougé depuis le dernier relevé = un événement à qualifier dans le rapport ; un artefact inchangé = **une ligne, pas d'analyse**.

```bash
# Passe nominale (depuis le 13/12) : le script de la liste fermée, une ligne par artefact.
GITHUB_TOKEN="$(gh auth token)" python d:/vllm/myia_vllm/scripts/testing/qwen4_upstream_watch.py
#   SAME <id> | WAKE <id>  <clé>: avant -> après | ERR <id>
#   26 artefacts, un critère LITTÉRAL par clé (égalité de valeur, `has <champ> <texte>`, ensemble
#   d'ids), ligne de base gelée dans myia_vllm/configs/qwen4_upstream_watch.json. Exit 0/1/2 :
#   `2` = au moins une erreur — un ERR est une panne d'instrument, jamais « rien de neuf ».
#   `--qualify` = faits de config de chaque id Hub nouveau ; `--write-baseline` ne se lance qu'APRÈS
#   action, sur une branche + PR (jamais pour faire taire un réveil). Élargir la liste = un commit.
# 2e liste fermée — Muse Glimmer 1.5 (candidat upgrade Qwen4, user 18/12) : même script, `--manifest`.
GITHUB_TOKEN="$(gh auth token)" python d:/vllm/myia_vllm/scripts/testing/qwen4_upstream_watch.py --manifest d:/vllm/myia_vllm/configs/muse_glimmer_upstream_watch.json
#   SAME | WAKE | ERR — 6 artefacts (PR vllm#75696, 3 dépôts HF meta-models, 2 PR llama.cpp).
#   vllm-75696 FUSIONNÉ le 21/12 00:31:57Z (db427dc2d09f), ligne de base réécrite à 04:00Z ; reste : à chaque cycle lire le tag nightly-<sha> le plus récent du Hub — dès qu'il est postérieur au merge (compare/db427dc2d09f...<sha> = ahead), demander un créneau GPU 2 et comparer l'image amont à l'image maison (le snapshot servi porte la tour vision ; fiche memory project-muse-glimmer-15-eval).
# Repli manuel, 1 appel par artefact (`updated_at` change sur commentaire/review/label).
# `issues/<n>` rend AUSSI les PR (sous-objet `pull_request`, `merged_at` dedans). Un artefact
# dont on ignore la nature se lit par `issues/`, jamais par `pulls/` : un 404 sur `pulls/` veut dire
# « c'est une issue », pas « l'artefact a disparu » (mesuré 25/11 sur #69715 et #69280).
for n in 71363 71362 58813 58807 53414 69165 69141 69181 69715 69280 69444; do
  gh api "repos/vllm-project/vllm/issues/$n" --jq '"\(.number)\t\(if .pull_request then "PR" else "issue" end)\t\(.state)\tmerged=\(.pull_request.merged_at // "-")\tupdated=\(.updated_at)\tcomments=\(.comments)"' \
    || echo "ERREUR $n — artefact absent ou API en échec : re-mesurer, ne pas conclure"
done
```

**Liste fermée** (élargir = un commit sur ce fichier, pas une improvisation) : le tableau artefact / attendu / réveil (`vllm#71363` → Hub HF) est en règles l.470-485 — **à lire quand un `WAKE` se présente, avant toute décision**.

**Ligne HF Qwen4 — un appel, User-Agent générique, jamais d'identité du user** (le Hub n'est pas GitHub, il ne coûte rien au seau REST) :

```bash
curl -s -A "generic-client/1.0" "https://huggingface.co/api/models?filter=base_model:quantized:Qwen/Qwen4-35B-A3B&sort=lastModified&limit=100" \
  | python -c "import json,sys;[print(m.get('lastModified','')[:10],m['id']) for m in json.load(sys.stdin)]"
# finetunes : même requête avec base_model:finetune:Qwen/Qwen4-35B-A3B
```

⚠️ **`filter=`, jamais `other=`** : l'API ignore `other=` en silence et rend les derniers modèles du Hub, tous sujets confondus (mesuré 06/12 : 40 ids, dont des U-Net et des checkpoints VLA). Une liste qui contient des ids sans « Qwen4 » est ce piège, pas une veille.

- Un cycle fait aussi une passe par nom d'id (`…api/models?search=Qwen4-35B-A3B-AWQ&limit=60` puis `search=Qwen4-35B-A3B-W4A16`) : la liste `lastModified` n'est **pas un recensement** (mesuré 09/12) et **n'écrit jamais « 0 AWQ » sans elles**. Un AWQ/compressed-tensors W4A16 propre est le déclencheur d'un banc AWQ (arbitrage user du 06/12 : le GGUF d'abord sur la carte 2, l'AWQ seulement si le GGUF convainc). Règles l.497.
- **Lignes Inkling** (24/11) : mesures de référence dans `myia_vllm/_iteration_log/inkling_sm89_gpu2/NOTES.md` ; **un résultat de banc s'écrit dans ce journal au cycle qui le produit**. Règles l.499.
- **Un `PR gate` rouge n'est pas forcément un défaut de la PR** (28/11) : `INCONCLUSIVE` (exit 3, quota d'installation GitHub App épuisé) et `STARVED` (jambe `cancelled`, sans runner) se rejouent ou sont re-convergés par le balayage ; `FAILURE` seul = lire le log du job avant d'écrire « la PR est rouge » — un quota épuisé ou un park de runners ne se répare pas côté PR. Règles l.501.

**Ce qui n'est PAS de la veille amont** : re-tester la famille spec-dec (CLOSE 0/4, GO user requis), merger/approuver les PR d'autres lanes (hors mandat, relayer), ni relancer un test dont le critère est mort (`#40798` fermée sans merge le 2026-05-30).

- **★ Fenêtre GPU 2 sous garde — un refus fail-closed peut laisser un hold fantôme visible par la flotte** (28/11) : la publication du registre vers `ops/gpu-ledger` a un budget de 300 s (hook `pre-push` de git-lfs) ; la garde refuse (`guard rc=5`), **aucun banc ne tourne**, mais la branche distante peut porter le hold sans sa libération ⇒ la flotte lit la GPU 2 comme tenue jusqu'à `expected_end`. Remède : republier (`debt_ledger.py publish …`) puis **vérifier** (`git ls-remote gpu-ledger refs/heads/ops/gpu-ledger` **et** id `released` dans `gpu-reservation/<machine>.jsonl`) ; **annuler le préavis par DM**. Correctif proposé : `git push --no-verify` sur la publication du registre. Règles l.505.

**Un « zéro » doit être mesuré** : si `gh` échoue (quota, auth), l'écrire **comme une panne d'instrument**, jamais comme « rien de neuf ». Vérifier `gh api user` avant si un doute existe sur le compte (`gh` dérive entre les lanes).

**★ Une ligne de base périmée masque les deltas** (16/12) : les mêmes lignes `WAKE` d'un cycle à l'autre ne disent plus ce qui a bougé. Un `WAKE` vu **deux cycles de suite sans décision écrite** = travail en souffrance de la lane : qualifier (`--qualify`, puis lire l'artefact), écrire la décision dans les notes du cycle, `--write-baseline` dans le même PR — jamais pour taire un réveil. Avant de qualifier un id `hf-rev-*`, lire son `url` dans le manifeste. Règles § Ajouts (16/12 03:34Z).

**★ `--write-baseline` lit le direct : un changement survenu depuis la passe nominale y est figé sans passer par `WAKE`** (16/12 21:59Z : une revue amont de 21:48Z et un id Hub nouveau, vus seulement dans un `git diff` du manifeste). L'écriture imprime une ligne **`FROZEN <id>  <clé>: avant -> après`** par touche figée, puis un bilan. **Qualifier chaque `FROZEN` hors des `WAKE` déjà qualifiés avant de committer**, puis une passe de contrôle (attendu : exit 0). Règles § Ajouts (16/12 21:59Z).

## (5sexies) Fenêtre d'évaluation moteur (Qwen4) — discipline de lancement (ajouté 12/12, incident 01:34Z)

- **★ Un script de fenêtre ne se lance JAMAIS sans son drapeau `DRY`** (incident du 12/12 01:33:53Z : `bash -n … && …; bash <script>` a lancé la fenêtre pour de vrai, prod arrêtée) : (a) syntaxe = **`bash -n` seul**, jamais enchaînée à une exécution ; (b) toute exécution manuelle passe par `W3_DRY=1` ; (c) un script qui touche à la prod ne se teste jamais « pour voir ». Règles l.511.
- **★ Un `TaskStop` tue le trap `EXIT`** : la restauration intégrée ne s'exécute pas (12/12) — seul le filet planifié `vllm-qwen4w3-restore-net` (`restore_prod.sh`, idempotent, hors session) a remis la prod en service. ⇒ **le filet de sécurité planifié doit être armé et vérifié AVANT toute fenêtre**, et c'est **lui**, pas le trap, qui constitue la reprise. Ne jamais `TaskStop` un script de fenêtre ; si le flux doit s'interrompre, tuer **le processus enfant**, pas le script porteur du trap. Règles l.513.
- **★ La marge de commit hôte, prod abaissée, ne suffit pas à passer la porte de la fenêtre** (12/12) : la perte de la prod rend ~38-46 Gio, or la fenêtre exige **≥ 60 Gio** avant de booter (T3 ~32 Gio + éval ~9 Gio). ⇒ **mesurer la marge AVANT d'abaisser la prod** et pouvoir annoncer un report (`PHASE=abort-margin` = ~20 min d'indisponibilité pour rien) ; le levier qui manque est **du commit hôte** rendu par un autre locataire (runners CI de CoursIA, `coursia-ci.slice` — infra de Maintenance) : **demander, ne pas faire**. Règles l.515.
- **`echo 1` seul dans la fenêtre** (bornes du 11/12, appliquées le 12/12) : les deux `drop_caches` de `window.sh` sont à **`echo 1`** (cache de fichiers seul : ni dentries/inodes, ni cache shared) — sauvegarde `window.sh.pre-echo1-20261212`. Règles l.517.
- **★ Enregistrer les tâches AVANT de rédiger l'annonce, et relire l'heure réelle au dry-run** (13/12, fenêtre 6) — une tâche ne rattrape jamais un déclencheur passé (`StartWhenAvailable=False`). Ordre : (1) `bash -n` ; (2) essai à blanc ; (3) dry-run d'enregistrement, heure lue par `date -u` ; (4) **`-Apply`** ; (5) seulement ensuite le post (dry-run + annonce), avec un départ **≥ 15 min** après l'heure de l'étape (3). **Lecture du résultat** : `267011` (0x41303, « n'a jamais tourné ») sur la tâche de fenêtre **à l'heure de départ ou après** = créneau manqué ; le même code sur le filet **avant** son déclencheur = normal ; `267009` (0x41301) = en cours. Règles l.519.

## (5septies) Après un redémarrage de ce siège : la prod ne revient pas seule (mesuré 12/12, 345 min d'indisponibilité)

**★ Un redémarrage Windows Update laisse Docker Desktop incapable de recréer les montages de la distribution WSL Ubuntu** (12/12 : prod `:5002` down de 02:11:36Z à 07:56:50Z). Cause mesurée : les bind mounts de la prod pointent vers Ubuntu (`/home/user/vllm/.kv-tier-fs`, `/home/user/vllm/.cache/huggingface/hub`), résolus en `/run/desktop/mnt/host/wsl/docker-desktop-bind-mounts/Ubuntu/<hash>` ; tant que la distribution Ubuntu **n'est pas démarrée**, ce chemin n'existe pas et `docker compose up -d` échoue :

```
Error response from daemon: invalid mount config for type "bind":
bind source path does not exist: /run/desktop/mnt/host/wsl/docker-desktop-bind-mounts/Ubuntu/607ca757…
```

**Conséquence à retenir : ni le `trap restore EXIT` d'une fenêtre, ni le filet planifié `vllm-qwen4w3-restore-net` ne peuvent restaurer la prod dans cet état** — tous deux échouent sur la même erreur de montage (mesuré : filet à 06:04Z et 06:24Z, `prod health=000`). La reprise a exigé une intervention humaine (redémarrage manuel à 07:51:37Z).

**Checklist post-redémarrage, dans cet ordre** (à faire avant tout else du cycle) :
1. `wsl -l -v` — la distribution **Ubuntu** doit être `Running` ; si elle est `Stopped`, la démarrer (le reste en dépend : le tier fs, le cache HF, le timer `fstier-prune`, le keeper nb_coder vivent tous dedans).
2. `docker ps` — si la prod est absente ou en `restart`, lire `docker logs --tail` : le message `bind source path does not exist` **signale le montage, pas le moteur**.
3. Relancer la prod — **profil en service = Muse depuis le 21/12 02:30Z** (Qwen4 = rollback, `medium-qwen4-35b-a3b.yml`) : `docker compose -f myia_vllm/configs/docker/profiles/medium-muse-glimmer-15.yml --env-file myia_vllm/.env up -d`, puis `health` sur `127.0.0.1:5002` (jamais `localhost`), puis les 9 portes : `python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py --out .tmp/gates.json`. Le profil Muse attend 3 min le cache HF (garde `[hf-mount-guard]`) puis refuse de démarrer (`HF-CACHE-PHANTOM-MOUNT`) : ce refus signale le montage, pas le moteur.
4. Vérifier que le garde-fou de l'hôte et le keeper nb_coder sont revenus (ils sont dans Ubuntu) — pas seulement que le moteur répond.

**★ `gh` : trois gestes mesurés qui coûtent une provision chacune (12/12).** (1) **La fusion se fait en `PUT` + JSON**, pas en `POST` form : `gh api --method PUT repos/jsboige/vllm/pulls/<n>/merge --input -` avec `{"merge_method":"merge","sha":"<sha de tête>"}` ⇒ 200 ; la même opération en `-X POST -f merge_method=merge` a renvoyé **404** sur l'edge `fra` malgré un token admin et des commits de fusion autorisés (cause **non départagée** entre méthode et edge). (2) **Une PR dont je suis l'auteur ne peut pas être `APPROVE`d** ⇒ 422 « Review Can not approve your own pull request » : utiliser `event: COMMENT` (état final `COMMENTED`). (3) **`commit_id` d'une revue = le sha complet 40 caractères** ; un sha court ⇒ 422 « Variable $commitOID … invalid value ».

Règles l.523-538.

## (5octies) Montages vers Ubuntu et couche RAM de Docker Desktop (ajouté 12/12 ; incident clos le 12/12 22:39Z)

**✅ Incident du 12/12 clos à 22:39Z par un redémarrage de Docker Desktop** (geste du user, Q95 ; coût sur la prod ≈ 4 min 30 s). Deux leçons : (1) **le porteur des pages n'a jamais été identifié** — le redémarrage a **réparé**, il n'a pas expliqué ; (2) **un redémarrage de Docker Desktop répare `add-mount` quand Ubuntu tourne** — le remède le moins coûteux mesuré, à demander avant de tenter `echo 2 > drop_caches`. Règles l.542.

**★ Une source de montage écrite `//wsl.localhost/Ubuntu/…` (barres obliques) n'est PAS un montage d'Ubuntu : c'est un chemin de la distribution docker-desktop, dont la couche d'écriture est en RAM** (mesuré le 12/12 : **35,22 Gio** écrits dans `/run/rootfs.upper/…`, `C:` qui ne bouge pas, `docker diff` muet, octets restants après `docker rm` ; swap de la VM plein ; `earlyoom` aux SIGTERM, dont 299 sur des étapes de jobs CI CoursIA ; à 17:23:24Z il a tué `docker-desktop-user-distro` ⇒ plus aucune liaison `\\wsl.localhost\Ubuntu\…` ne se crée, **la prod tourne mais ne peut plus être recréée**). Détail : `myia_vllm/_iteration_log/qwen4_35b_a3b_prep/NOTES.md`, section « INCIDENT » du 12/12. Règles l.544.

⇒ **Règles** : (a) la seule forme qui lie Ubuntu est **avec antislashs** (`'\\wsl.localhost\Ubuntu\…'`, celle du `.env` et de compose) ; (b) tout script qui monte un chemin de cette manière **contrôle `/proc/mounts` dans le conteneur avant la première écriture** (`/dev/sde … ext4`) ; (c) `//wsl.localhost/…`, et d'une façon générale tout chemin sous `/run` dans docker-desktop, sont **de la RAM**.

**Sondes de pression (hors incident : à lire avant tout téléchargement en conteneur, et au cycle qui suit un redémarrage de Docker Desktop)** : `MSYS_NO_PATHCONV=1 wsl -d docker-desktop -u root -- df -k /run` (attendu hors incident : quelques Ko ; 36 927 928 Ko = la couche orpheline) ; `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- journalctl -t earlyoom -S -10min --utc --no-pager | grep -c 'sending SIGTERM'` (attendu : 0).

**Repères d'instruments** : `journalctl` et `earlyoom` n'existent que côté **Ubuntu** (`journalctl --since` prend l'heure locale de la distribution : écrire `"2026-12-12 17:19:30 UTC"`, ou une fenêtre relative `-S -10min`) ; `wsl.exe` recolle ses arguments ⇒ passer un **fichier script** (`sh /mnt/d/…` côté Ubuntu, `sh /mnt/host/d/…` côté docker-desktop) ; **deux moteurs Docker** sur ai-01 : Docker Desktop (`docker` depuis Windows) et le docker-ce natif d'Ubuntu (`/var/run/docker-ce.sock`, runners CI `myia-ai-01-wsl-waiterb-*`). **Effacer les fichiers de la couche RAM n'a pas rendu la mémoire** (pages retenues, porteur non identifié). Règles l.550.

**Garde fail-closed du téléchargeur (posée le 12/12)** : `dl_guard.sh` tourne **dans le conteneur** et refuse (exit 3) tant que `/proc/mounts` ne donne pas `/dev/sd* ext4` pour `/root/.cache/huggingface` (`overlay`/`tmpfs` = RAM) ; `D:\vllm\.tmp\qwen4_w5\dl_cyankiwi2.sh` lance d'abord un **préflight en lecture seule**, puis le téléchargement détaché, conteneur borné `--memory 6g`. Lancer avec `W5_DRY=1` d'abord. **Le cache de la distribution est un magasin partagé** : **le nom d'un blob est le hachage du hub (Xet), pas son sha256** — vérifier un blob = sha256 contre `lfs.oid` de l'arbre HF à la révision épinglée ; un blob **de même nom mais plus petit** déjà présent est un téléchargement tronqué. Règles l.552.

Suites du 12 et 13/12 (agent des montages relancé à la main, `compose` momentanément proscrit) : **proscription levée** depuis le redémarrage de Docker Desktop de 22:39Z — `compose down` puis `up -d` ont réalisé les restaurations des fenêtres 5 et 6. Règles l.554-556.

**★ Annoncer un gros téléchargement avec son coût réseau, et dater sa fin sur un débit moyen mesuré** (13/12 : 42,32 Go en 7 525 s, fin réelle **+40 min** après l'heure annoncée) : (1) la ligne « latence Internet pour tout le LAN pendant le transfert » (signalé par IISManagement) ; (2) une fin calculée sur **5,6 Mo/s**, plancher mesuré sur ce site, jamais sur les premières minutes ; (3) le débit se relit en cours de transfert et l'annonce se corrige si l'écart dépasse 15 min. Règles l.558.

## (6) Triage coordination

Inbox `roosync_messages` : lire l'adressé `myia-ai-01:vllm`, répondre/ack, `mark_read` ciblé (**`bulk_mark_read` exige un filtre `from`/`subject` — sans filtre il marque TOUT l'inbox**). Adressage machine-only = bug #3960 : ignorer les dispatchs d'autres workspaces. Dashboards : lire global + workspace-vllm ; rendre les lignes demandées (split-brain, matrices, etc.) ; relayer à l'user les réponses aux issues ouvertes par la lane.

**★ Un relevé de CI sur une PR se pagine** (`--paginate`, ou `per_page=100&page=2`) : une seule page de 100 a rendu un « 94 success, 0 échec » faux sur une tête à 141 check-runs (17/12, CoursIA #32394 : 2 échecs réels). Un « Miroir d'objets (hote) » rouge sur une vieille branche = organe absent de la **tête**, arrivé sur `main` après la base : comparer sa présence sur `main` et sur la tête avant d'y voir un défaut du portage. Règles § Ajouts (17/12 07:34Z).

## Clôture (OBLIGATOIRE, cet ordre)

1. **Commit + PR AVANT le rapport** — jamais annoncer du non-committé (`gh auth switch -u jsboige`, PR `--repo jsboige/vllm`, merge `--merge` ; si gh GraphQL limited → fallback REST).
2. `append` **[DONE]** sur workspace-vllm (prod, condensation, G:, watchdog hôte §2bis-a, tapis §2ter, prover, sécurité, registre restitué).

3. Ligne de cycle dans la fiche journal du mois (`memory/project-cycles-journal-202612.md`, sous `~/.claude/projects/d--vllm/memory/`), **pas dans l'index `MEMORY.md`** : depuis le 15/12 l'index ne porte que des pointeurs et reste sous 2 000 jetons.

4. **Re-arm le cron** (2 h à :17, session-only, prompt = `/vllm-surveillance` + fallback) + `CronList` vérifié.

5. Zéro question bloquante au user : toute question va à l'entrée `ASK-USER` de la lane sur le dashboard `global` (mandat user 05/12 ; 5 champs, dont l'attendu et le mécanisme de retrait), restituée en bloc au rapport. **Chaque condensation du `global` sort l'entrée de la vue vive** : la **re-poser** dès que `collect_open_user_questions.py` la lit « journal » au lieu de « live » (motif « entrée condensée »). Une ligne de renvoi vers la question d'une **autre** lane, écrite en tête de puce avec son préfixe `Q-…` en gras, est **comptée par le collecteur comme une question de cette lane** ⇒ l'écrire en prose, sans puce ni préfixe gras, puis revérifier par un passage du collecteur. **Toute l'entrée en un seul `append`** : l'outil la découpe lui-même en `[PART n/N]`, que le collecteur recolle ; une suite postée à part et commencée par `[ASK-USER]` **remplace** la première partie dans sa vue (mesuré 16/12 : 3 questions sur 6 lues). Relire par un passage du collecteur : « live » et toutes les questions. Règles l.570.

Règles standing : famille spec-dec CLOSE (0/4, ne pas re-tester) · jamais de valeur de clé en clair (empreintes sha256[:12] uniquement) · infra d'un autre workspace = demander, pas appliquer.
