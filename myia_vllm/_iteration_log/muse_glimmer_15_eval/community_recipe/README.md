# Recette communautaire : `lulakien/muse-glimmer-1.5-30b-rtx3090`

Recette tierce lue le 28/12/2026 : faire tourner **Muse Glimmer 1.5 30B** sur 1-2 RTX 3090
avec des **couches d'overlay** montees en lecture seule par-dessus l'image officielle
`vllm/vllm-openai` (rien n'est recompile). Depot : <https://github.com/lulakien/muse-glimmer-1.5-30b-rtx3090>,
**Apache-2.0** (modele : Meta, Apache-2.0).

Ce dossier ne contient que ce que la lane a **adapte et mesure** sur notre service
(PP=2 sur deux RTX 4090, image maison `vllm-openai-muse15-test:tiers-v1`, vLLM
0.35.0rc1.dev928).

## Ce qui a ete adapte

| Element de la recette | Etat chez nous | Preuve |
|---|---|---|
| `--language-model-only` (le serveur ne sert que le LM) | **sans objet** : la tour de vision est deja ecartee par `--limit-mm-per-prompt '{"image":0,"video":0}'` (la tour est sautee a la construction). Mesure : le profil memoire de la prod donne **8,02 Gio** de poids sur PP0 (les 7 Gio du LM + non-torch), pas 9,8 Gio ; la tour pese 1 767 Mio sur le disque | journal de boot de la prod (28/12), `Available KV cache memory: 12.93 GiB` |
| Overlay `gqa_attn` (noyau Triton d'attention GQA-packed pour la verification de decodage speculatif et les requetes du drafteur) | **vendu et teste** : 120 cas de justesse + 180 cas de court pre-remplissage passent sur **sm_89** dans notre image (erreur max 1,25 x FA2) | `gqa_attn/test_gqa_attn.py`, 28/12 ; **mesure le 29/12** : +4 % de debit sur des contextes de 12K jetons, +9 % par requete qui decode ; en service ([tableau](../GPU1_LOSS_20261228.md)) |
| `--block-size 32` (granularite du cache de prefixe : 128 jetons au lieu de 256) | **non mesure** : la chaine de mesure s'est arretee avant la variante `v1` | - |
| Drafteur DFlash-2 + overlay GQA | a mesurer (le drafteur n'a jamais ete essaye en PP=2) | idem |
| `MNBT=3840` (chunk de pre-remplissage) | **ecarte** : notre plafond de long pre-remplissage (512, adaptatif) est deja mesure (premier jeton p95 56 s -> 13 s) ; le gain annonce par la recette est de 1,7 % de pool KV | `ROUND2_20261221.md` |
| `RETAIN=256` (conserver les blocs a fenetre glissante), `--prefill-schedule-interval`, `--cache-aware-admission-window` | drapeaux presents en amont (v0.35), non mesures chez nous ; reserves | `vllm serve --help` de l'image |
| Modele : checkpoint INT4 officiel de Meta servi sans re-quantification | **non applique** : changement de modele, decision du user ; notre quant communautaire (INT4) reste en service | - |

## Codes de leurs deux machines

- Nous : PP=2 sur deux RTX 4090 (24 Go), `--gpu-memory-utilization 0.90`, KV fp8 sur les 13
  couches pleine attention, BF16 sur les 39 couches a fenetre glissante (2048).
- Eux : TP=2 sur deux RTX 3090 (24 Go) **sur PCIe sans P2P**, `gpu-util 0.94`, servies en
  **fp16** (nous en **bfloat16**), overlays ecrits pour **sm_86** (nous sommes **sm_89** ;
  le noyau GQA est en Triton, compile a la volee pour l'architecture locale -> il passe,
  mesure le 28/12).
- Leur modele n'a pas de tour de vision et encode les activations en INT8 apres rotation de
  Hadamard pour les pre-remplissages de 512 jetons ou plus (gain de perplexite : +0,5 % de KL).
  Nous n'avons pas cette voie : notre checkpoint est different.

## Fichiers vendors

`gqa_attn/` contient les fichiers de la recette **tels quels** (`muse_gqa_attn.py`,
`muse_gqa_hook.py`, `muse_gqa.pth`, `test_gqa_attn.py`, `env`, `mounts.txt`, `ab.sh`),
sous licence Apache-2.0 (depot amont, voir `LICENSE` de la recette). Voir `NOTICE.md`.
