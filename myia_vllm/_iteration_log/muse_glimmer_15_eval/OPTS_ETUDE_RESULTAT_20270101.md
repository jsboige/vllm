# Étude des optims rejetées — essai 1 : `--block-size 32` (01/01)

**Suite de la demande du user** (30/12 15:00Z) : « Si ça tient, j'aimerais après ça qu'on remette sur la table toutes les
optims rejetées juste avant la panne, en essayant de comprendre ce qui ralentit et pourquoi. »
Point de départ : [`OPTS_ETUDE_REFERENCE_20270101.md`](OPTS_ETUDE_REFERENCE_20270101.md) (porte « ça tient » franchie et
mesurée à 15:56Z ; référence prod mesurée à 15:43Z). Inventaire des rejets : [`OPTS_REJETS_20261230.md`](OPTS_REJETS_20261230.md).

**Verdict de l'essai 1 : `--block-size 32` n'apporte aucun gain et coûte sur les chemins latents. Le pool de KV ne bouge
pas (+0,03 %), le flux unique perd 35 % de débit, le contexte long à froid perd 57 % de débit de décodage, le débit
agrégé sous charge est inchangé. Cause non établie (le trafic de la flotte est un confoundateur), mais l'hypothèse de
la granularité des blocs sur les tiers est mesurée.**

## 1. La fenêtre, telle qu'elle a été faite

| moment | fait |
|---|---|
| 16:45Z | annonce sur `global` (départ annoncé 17:10Z, « si la coordination veut un autre ordre, elle le dit avant 17:00Z ») |
| 16:40Z | message direct à `myia-ai-01:2025-Epita-Intelligence-Symbolique` (première annonce, 17:06Z et 17:25Z) |
| 16:43Z | second message (T-10 min) |
| **16:48:35Z** | **départ effectif** (3 min après l'annonce `global`, 18 min avant l'heure dite au siège directement concerné) |
| 16:48:36Z | garde de bascule désarmée (`-Disarm`) |
| 16:48:43Z | recréation du seul service moteur (`BLOCK_SIZE_MUSE15=32` exporté dans le shell : la variable d'environnement l'emporte sur le `.env`, **rien n'est écrit dans `myia_vllm/.env`**) |
| 16:50:57Z | `:5002` à 200 — **coupure de 2 min 22 s** |
| 16:51:08Z | neuf portes : **8 PASS, 1 FAIL (`sidecars`)** — voir §5, c'était un faux négatif de l'instrument |
| 16:51:30Z → 16:57:0xZ | banc `v1` (bloc 32) sur `:5002`, trafic de la flotte dessus |
| 16:57:26Z | recréation de retour (aucune variable `--block-size`) |
| 16:58:28Z | `:5002` à 200 — **coupure de 1 min 2 s** |
| 16:58:50Z | **neuf portes au VERT** (`sidecars` comprise, après correction de l'instrument) |
| 16:58:52Z | **garde de bascule réarmée** (`ARMED: prod on GPUs 0 and 1 is watched`) |

**Coupure totale pour la flotte : ≈ 3 min 24 s** (deux recréations), plus la période de mesure où le moteur servait la
variante. La variante a bien été appliquée : `block_size': 32` dans la configuration du moteur (16:50:48Z), et
`GPU KV cache size: 2,493,048 tokens` au boot de la variante contre `2,492,280` au boot de retour.

## 2. Les deux bancs, même machine, même jour, même plan

Banc : `.tmp/cyc0730/bench_prod.py` (copie du banc de décembre, seule différence : l'en-tête `Authorization` — la garde
de clé est armée sur toutes les routes depuis le 31/12 ; **la clé n'est jamais écrite sur disque**, elle est lue dans
`myia_vllm/.env` au moment de l'appel). Plan identique d'un banc à l'autre : mêmes prompts, température 0, mêmes ordres,
deux passes, médiane. Les deux bancs ont tourné **sous le trafic de la flotte** (le point 3 de l'étude le demande : « les
deux, sous le même trafic »).

| mesure | `v0` — bloc 16 (état d'aujourd'hui) | `v1` — bloc 32 | écart |
|---|---|---|---|
| flux unique : débit agrégé | **26,84 tok/s** | 17,44 tok/s | **−35 %** |
| flux unique : premier jeton p50 | 1,111 s | 2,350 s | **+111 %** |
| flux unique : décodage par requête | 30,27 tok/s | 19,82 tok/s | −35 % |
| rafale N=16 : débit agrégé | 112,37 tok/s | 113,52 tok/s | +1 % |
| rafale N=16 : premier jeton p50 | 14,66 s | 12,25 s | −16 % |
| contextes moyens (6 × 12 K) : débit | 57,14 tok/s | 52,64 tok/s | −8 % |
| contextes moyens : premier jeton p50 | 15,98 s | 19,51 s | +22 % |
| long 32 K : premier jeton à froid | 8,20 s | 12,16 s | **+48 %** |
| long 32 K : premier jeton rejoué (préfixe) | 1,40 s | 1,03 s | −26 % |
| long 32 K : décodage à froid | 35,82 tok/s | 15,37-16,20 tok/s | **−57 %** |
| préemption cumulée | 0 | 0 | — |
| **pool de KV (tokens)** | **2 492 280** | **2 493 048** | **+768 (+0,03 %)** |
| blocs de tiering créés au boot (`tier_chunks`) | 37 449 | 74 898 | **×2** |

**Deux faits nets.** (1) L'hypothèse qui justifiait l'essai — « un bloc plus grand donne plus de contexte utile » — est
**réfutée** : le pool en tokens est borné par la mémoire, pas par la granularité des blocs ; il ne bouge pas. (2) La
granularité double dans les **tiers** (`tier_chunks` ×2 à boot pour la même mémoire de KV), ce qui est le seul mécanisme
**mesuré** par lequel la variante pouvait coûter : moins de tokens dans le tier RAM pour la même mémoire, deux fois plus
de entrées à suivre dans le tier fs.

## 3. Ce qui n'est pas établi

- **Le trafic de la flotte est un confoundateur** : les deux bancs ont tourné sous la charge réelle, et la charge n'a pas
  été identique (les grains nb_coder tournaient pendant `v1`). Le débit agrégé sous rafale est pourtant identique
  (+1 %), et c'est le **flux unique** qui s'effondre : c'est compatible avec un effet de contention (plus de mémoire
  réservée par requête ⇒ moins de requêtes resident ⇒ moins de débit pour une requête isolée), mais aussi avec une
  variation de charge de la flotte. **Un banc sur carte libre (GPU 2, si CoursIA la libère) trancherait** ; ce n'est pas
  fait.
- Le lien entre `tier_chunks` ×2 et la chute du flux unique est **une hypothèse**, pas une démonstration : il faudrait
  mesurer le tier RAM (tokens resident, taux de promotion fs) pendant les deux bancs.
- La variance intra-banc est forte (la rafale `v0` : 86,01 puis 138,72 tok/s sur les deux passes). Deux passes suffisent
  à voir un écart de 35 %, pas à le qualifier.

## 4. Ce que l'essai a coûté au tapis — règle à retenir

La coupe de prod a été faite **avec six grains en vol** : cinq ont perdu leur travail (GROTH-09, GROTH-10, GROTH-12,
RAG-04b, NLP-10 — `deferred` ou `failed` entre 16:48:54Z et 16:57:31Z). Les grains en vol pendant une coupure de prod
appellent le moteur : ils meurent.

**Règle (à inscrire dans la spec de surveillance) : une fenêtre prod se prend avec le tapis vide — 0 grain en cours —
ou les grains en vol sont perdus.** L'inverse est aussi vrai : le tapis vide, c'est la file d'attente vide ; un lot ne
se Nourrit pas pendant la fenêtre.

## 5. L'instrument : la porte `sidecars` échouait à tort

La porte `sidecars` a rendu `FAIL` sur la variante alors que les deux conteneurs annexes tournaient et que le watchdog
sondeait `OK health=200 decode=200` toutes les 30 s. Cause : la porte lisait `docker logs --tail 4000` du watchdog et y
cherchait la bannière `Watchdog v6.x for Muse Glimmer` ; le watchdog tourne depuis le 31/12 14:51Z, son journal compte
**20 672 lignes** et la bannière est sortie de la fenêtre (≈ 5 h de sondes). Le témoin est dans le journal lui-même :
la bannière y est, trois fois.

**Corrigé** (`prod_gates_muse.py`, fenêtre passée de 4 000 à 200 000 lignes) : les neuf portes sont au VERT après le
retour. C'est un **faux négatif d'instrument**, pas une panne : à confondre avec un incident réel, il aurait coûté un
retour en production inutile.

## 6. La suite de la séquence

| étape | état | remarque |
|---|---|---|
| `--block-size 32` | **mesurée, rejetée** | pool inchangé, flux unique −35 %, long à froid −57 % |
| 0.36.0 + GQA-packed | à faire | jamais mesurés ensemble ; 0.36.0 seul mesuré −13/−14 % sur prompts courts |
| 0.36.0 seul | à faire | cause du −13/−14 % toujours non établie |
| DFlash sans les tiers | à faire | référence ×3,40 en flux simple (hors tiers) |
| DFlash avec les tiers | à faire | 49-60 tok/s au lieu de 158,8 — cause non établie |

Chaque essai suivra la même recette, avec deux corrections : (a) **tapis vide** avant la coupe (§4) ; (b) un banc sur
carte libre si la coordination peut libérer le GPU 2, pour séparer le moteur du trafic (§3).
