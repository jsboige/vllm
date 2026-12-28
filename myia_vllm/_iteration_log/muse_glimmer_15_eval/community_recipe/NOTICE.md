# NOTICE — `gqa_attn/`

Les fichiers de `gqa_attn/` sont des **copies verbatim** de la recette tierce
`lulakien/muse-glimmer-1.5-30b-rtx3090` (<https://github.com/lulakien/muse-glimmer-1.5-30b-rtx3090>),
licence **Apache-2.0**. Ils sont repris ici pour etre montes en lecture seule dans notre
image de service ; aucun fichier de la recette n'est modifie.

Fichiers repris :

| Fichier | Role | Emplacement dans l'image |
|---|---|---|
| `muse_gqa_attn.py` | noyau Triton d'attention paged GQA-packed | `/usr/local/lib/python3.14/dist-packages/muse_gqa_attn.py` |
| `muse_gqa_hook.py` | accroche d'import qui enveloppe `FlashAttentionImpl.forward` | `/usr/local/lib/python3.14/dist-packages/muse_gqa_hook.py` |
| `muse_gqa.pth` | declencheur au demarrage de l'interpreteur | `/usr/local/lib/python3.14/dist-packages/muse_gqa.pth` |
| `test_gqa_attn.py` | banc de justesse et micro-bench du noyau | - |
| `env`, `mounts.txt`, `ab.sh` | reglages et procedure de l'auteur | - |

Condition d'activation : `MUSE_GQA_ATTN=1` (sans cette variable, l'accroche est une
innocuite : le chemin FA2 de l'amont est appele). `MUSE_GQA_QMAX` borne la longueur de
requete servie par le noyau.

Licence amont : Apache-2.0 (fichier `LICENSE` du depot de la recette). Le depot n'indique
pas de copyright nominatif dans son en-tete ; l'attribution faite ici est celle de l'URL et
de la date de reprise (28/12/2026).

Le modele et les projections ne sont pas repris : notre service utilise le quant
communautaire `GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM`, pas la conversion de la
recette.
