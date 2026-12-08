# Mémoire de l'hôte, volume de compilation, images Docker — relevés du 2026-12-08 (ai-01)

Relevés en lecture seule pendant le cycle de surveillance du 08/12 (13:44→14:3xZ). Aucun changement de configuration, aucun geste sur la VM ni sur les images. Unités : Gio = 2^30 octets, Go = 10^9 octets. Les tailles Docker sont les unités décimales de `docker system df -v`.

**Correction d'unités.** Les relevés de commit publiés par la lane le 08/12 avant 14h sous « Go » sont des Gio (lectures `Win32_PerfRawData_PerfOS_Memory` divisées par 2^30) : 364,4 / 383,5 Gio à 09:42Z, 372,8 / 387,6 Gio à 12:53Z.

## 1. Où tient la mémoire engagée de l'hôte

**Commit Windows : 95,7 % (370,9 / 387,6 Gio, 16,7 Gio libres) à 13:54Z.** Il oscille entre 93,4 % (00:0xZ), 95,0 % (09:42Z) et 96,7 % (13:27Z, relevé Maintenance) : un plateau haut, pas une montée régulière. La porte du tapis nb_coder (`swift_capacity_gate.py`, seuil 90 %) est rouge depuis 04:23Z.

| poste | commit privé (13:54Z) | processus |
|---|---|---|
| `vmmemWSL` | 176,0 Gio (working set 109,2 Gio) | — |
| `Code` | 39,4 Gio | 152 |
| `claude.exe` | 30,0 Gio | 46 |
| `node` | 20,1 Gio | — |
| `python` | 14,9 Gio | — |

**Dans la VM (Ubuntu, 13:57Z).** Mémoire totale 125,8 Gio (plafond `memory=128GB`), disponible 25,2 Gio, pages anonymes 54,4 Gio, **shmem 34,4 Gio**, **swap 22,3 Gio utilisés sur 32**. `vm.overcommit_memory=1` vient de l'image WSL.

**Côté moteur (cgroup du conteneur, 13:5xZ).** 44,89 Go utilisés sur 51,54 Go (`mem_limit 48g`), dont **shmem 35,25 Go = le tier KV RAM de 32 GiB** et anonyme 9,30 Go ; **`memory.swap.current = 0`** ; `memory.events.max = 120 497` (65 912 le 24/11), `oom` 0. Le moteur ne swappe pas : le swap de la VM est pris par d'autres résidents.

**Ce que la mesure interdit d'affirmer.** `Committed_AS` de l'invité (176,28 Gio à 13:57Z) et commit de `vmmemWSL` (176,00 Gio à 13:54Z) se ressemblent, et c'est une coïncidence : la lane ai-01:roo-extensions a testé sur ce poste qu'une réservation d'invité non touchée fait monter `Committed_AS` sans faire bouger le commit de `vmmemWSL` (roo-extensions#5222, commentaire du 08/12 13:11Z). Le commit de `vmmemWSL` est une charge réelle. Ce qui reste ouvert est sa composition au-dessus des pages allouées à la VM (environ 48 Gio à ce relevé). Instrument : `measure-wsl-commit.ps1` (roo-extensions#5223).

**Levier mesuré côté moteur.** Le tier KV RAM de 32 GiB est le plus grand bloc identifié du côté de l'invité. Le baisser libérerait au plus sa taille (non mesuré), et il faudrait pour cela un redémarrage du moteur ; il sert 11,3 % des tokens de prompt (relevé 12:45Z), alors que le tier disque est vidé toutes les 30 min tant que le plafond de l'élagueur vaut 0 (`v0320_fstier/NOTES.md` §08/12). Non proposé.

## 2. Le volume de compilation ne contient que `modelinfos`

`profiles_vllm-compile-cache-swift15-27b-v0340`, monté sur `/root/.cache/vllm` : **12 Ko**, un seul fichier (`modelinfos/vllm-models-qwen3_5-Qwen3_5ForConditionalGeneration.json`). `/tmp/torchinductor_root` est vide dans le conteneur (répertoire daté du 21/11 03:14, conteneur parti le 07/12).

Durées de démarrage mesurées :

| démarrage | `StartedAt` | premier décodage in-stack | durée |
|---|---|---|---|
| 27/11 (reboot d'hôte) | 17:56:30Z | 17:59:46Z | 3 min 16 s |
| 07/12 (redémarrage du moteur) | 05:58:52Z | 06:02:48Z | 3 min 56 s au plus |

**Lecture.** Sur cette image, un démarrage ne paie pas la compilation à froid de 10 à 25 min que décrivent les commentaires du profil (mesurée le 19/10 sur v0.31.0). Le mécanisme n'est pas établi : absence de compilation à ces drapeaux, ou cache écrit ailleurs. Les cinq volumes `vllm-compile-cache-swift15-27b-*` déclarés dans le profil ne portent rien qui serve un démarrage.

## 3. Images Docker de la lane : 18 images, 7 chaînes, une en service

Lu dans `docker system df -v` à 13:5xZ et 14:1xZ. Les chaînes ne se recouvrent que par les couches de base Ubuntu (0,42 à 0,53 Go, comparaison des jeux d'empreintes `RootFS.Layers`) : retirer une chaîne entière rend sa taille, retirer une image isolée ne rend que sa part « unique ».

| chaîne | images | taille | conteneurs | ce qui la tient |
|---|---|---|---|---|
| v0.34.0 | `vllm-openai-v0340-fsadmit:v1`, `vllm-openai-v0340-tierpin:v1`, `vllm/vllm-openai:latest` | 36,3 Go | 1 (prod) | en service ; retour image (`tierpin`) |
| v0.32.0 | `vllm/vllm-openai:v0.32.0`, `v0320-tierpin`, `v0320-fsadmit`, `v0320-s58813` | 33,1 Go | 0 | retour de profil (`medium-swift15-27b.yml`) ; image MTP gardée |
| v0.30.0 | `vllm/vllm-openai:v0.30.0` | 30,7 Go | 0 | **retour modèle armé** (`medium-qwen36-stock-tq.yml`) |
| v0.30.0 | `vllm-openai-v0300-s51684:v1`, `vllm-openai-v0300-s56637:v1` | 0,2 + 0,16 Mo en propre | 0 | évals closes ; `s56637` sert `medium-k2-horizon-gptq.yml` |
| v0.29.0 | `vllm/vllm-openai:v0.29.0`, `vllm-openai-v0290-cyankiwi-k2:v1` | 35,0 Go | 0 | K2-Horizon parqué (décision user du 23/09 : artefacts gardés) |
| nightly `3d7020db` | `vllm/vllm-openai:nightly-3d7020db…`, `vllm-openai-nightly-3d7020db-fsadmit:v1` | 36,5 Go | 0 | candidat non déployé (PR #677, fusionnée le 03/12) |
| nightly `647a76866b` | `vllm/vllm-openai:nightly-647a76866b…`, `inkling-sm89-test:v1`, `:v2` | 36,2 Go | 0 | banc Inkling (non concluant, 29/11) ; environnement de test CPU de #63551 (fermée le 06/12) |
| `vllm/vllm-openai@sha256:63a160da…` | image Qwen4, sans étiquette | 35 Go | 1 arrêté (`gguf-serve-q4fix`) | profil `eval-qwen4-35b-a3b.yml` |

**Piège de lecture.** La colonne « taille unique » de `docker system df -v` sous-estime le retrait d'une chaîne : `vllm/vllm-openai:v0.30.0` y figure à 52 Ko parce que ses 30,73 Go sont partagés avec deux overlays. Inversement `docker image history` additionne des tailles compressées (26,2 Go pour la chaîne v0.34.0 contre 36,3 Go décompressés) : cet instrument ne mesure pas l'espace disque.

**Décision.** Rien retiré. Chaque chaîne est tenue par un usage vivant (production, deux retours armés, dossiers parqués par le user, image Qwen4) ou par un doute : le contenu de la liste de préservation Q7 n'est pas connu de cette lane. Les deux chaînes nightly (72,7 Go logiques, 0 conteneur) sont les seules sans usage vivant, et leurs bases sont des nightlies, nettoyées au bout d'environ 5 jours : elles ne sont pas reconstructibles. Elles sont posées au registre du user (Q93 de la lane).

**Effet attendu d'un retrait.** Nul sur C: tant que `docker_data.vhdx` n'est pas compacté (compaction réservée au user). Côté invité, le disque de Docker a 251 Gio libres sur 1 007 Gio (`df` dans docker-desktop, 14:14Z) : aucune pression.

## Instruments

Poste ai-01, hors dépôt : `.tmp/vm_mem_20261208.sh` (composition de la mémoire de l'invité, lecture seule), `.tmp/docker_layers_20261208.py` et `.tmp/docker_layers2_20261208.py` (chaînes, recouvrements ; leurs totaux absolus ne sont pas citables, voir le piège ci-dessus), `.tmp/docker_df_v_20261208.txt`, `.tmp/docker_images_20261208.txt`.

## 4. Complément du 17:45Z — le commit sort du plateau, et ce n'est pas la VM

Relevé en lecture seule entre 17:44Z et 17:46Z, cycle de surveillance suivant, même poste et même méthode. Aucun travail lourd lancé.

**Commit Windows : 98,7 % (382,5 / 387,6 Gio, 5,1 Gio libres).** C'est le plus haut relevé de la journée, au-dessus de la bande 93,4-96,7 % des cycles précédents, et **+11,6 Gio depuis 13:54Z** (370,9 Gio).

| poste | commit privé (17:46Z) | processus |
|---|---|---|
| `vmmemWSL` | 175,3 Gio (ensemble de travail 104,3 Gio) | 1 |
| `Code` | 40,5 Gio | 152 |
| `claude.exe` | 31,2 Gio | 48 |
| `node` | 21,5 Gio | 250 |
| `python` | 16,2 Gio | 181 |

Somme des octets privés de tous les processus de l'hôte : **300,7 Gio pour 1 692 processus**. Les ≈81,8 Gio de commit restants ne sont portés par aucun processus ; leur nature n'est pas mesurée ici.

**Ce que la comparaison avec 13:54Z établit.** `vmmemWSL` est plat (176,0 → 175,3 Gio) et le conteneur moteur aussi (41,85 GiB soit 44,9 Go de part et d'autre). Les quatre familles de processus Windows gagnent 5,0 Gio ensemble (`Code` +1,1, `claude.exe` +1,2, `node` +1,4, `python` +1,3). **La hausse de 11,6 Gio ne vient donc ni du moteur ni de la VM sur cette fenêtre** ; ≈6,6 Gio restent sans attribution.

**Dans la VM (Ubuntu, 17:45Z, `free -m`).** Total 128 810 Mio (125,8 Gio, plafond `memory=128GB`), libre 8 042, partagé 35 252 (le tier KV), buff/cache 72 558, disponible 36 665 ; **swap 26 541 Mio utilisés sur 32 768** (25,9 sur 32,0 Gio, contre 22,3 Gio à 13:57Z). Y tournaient huit processus `python` de 0,74 à 1,30 Gio de RSS âgés de 79 à 202 s, un `pytest` et trois `Runner.Worker` : la CI CoursIA est active dans la distro. Le lien avec la hausse du commit de l'hôte est **SUPPOSÉ** (une corrélation à un instant, et `vmmemWSL` est plat).

**Conteneurs (`docker stats --no-stream` : 55 conteneurs, 72,5 GiB au total).** `myia_vllm-medium-swift15-27b` 41,85 GiB / 48 GiB ; `qdrant_production` 16,6 / 60 ; `tts-qwen` 7,56 / 16 (GPU 2, CoursIA) ; tous les autres ≤ 1,2 GiB.

**Rapporté par roo-extensions le même jour, non rejoué ici.** Le worker d'`ai-01` (PR `roo-extensions#5223`, issue #5222) réfute par l'expérience « l'hôte paie les réservations de l'invité » : 3 puis 4 Gio réservés sans être touchés pendant 15 min font monter le `Committed_AS` de l'invité du montant exact et laissent le commit hôte inchangé. L'écart entre la mémoire vue depuis `Ubuntu` (17 Gio) et depuis `docker-desktop` (199 Gio) est un angle mort d'espace de noms PID. La composition de l'excédent de `vmmemWSL` sur la RAM de la VM (175,3 − 125,8 ≈ 46 Gio) reste non identifiée.

**Ce que la mesure interdit d'affirmer.** Qu'un redémarrage de la VM WSL ferait baisser le commit : `vmmemWSL` n'a pas bougé de la journée alors que le commit a gagné 11,6 Gio ailleurs. Le gain d'un tel geste n'est pas mesuré. Les postes qui ont monté sont côté Windows.

Instruments (poste ai-01, hors dépôt) : `Get-Process` groupé par nom de processus (`PrivateMemorySize64`), `Win32_PerfRawData_PerfOS_Memory`, `wsl.exe -d Ubuntu -u root --exec free -m` et `ps -eo rss,etimes,comm --sort=-rss`, `docker stats --no-stream`.
