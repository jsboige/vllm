#!/usr/bin/env bash
# Muse Glimmer sur les DEUX cartes saines quand la troisieme est perdue.
#
# Meme voie que serve_muse_single_card_wsl.sh (/dev/dxg, sans nvidia-container-cli),
# avec les drapeaux paralleles de la prod : PP=2 et plafond de pre-remplissage de
# 512 jetons. Les cartes sont nommees par UUID, jamais par numero : CUDA renumerote
# quand une carte est perdue (CUDA_VISIBLE_DEVICES=2 ne rend alors aucune carte,
# mesure le 29/12), et l'echange des cartes 1 et 2 prevu le 30/12 change les numeros.
# La seconde carte est pretee par CoursIA : ne pas lancer sans son accord ecrit.
#
# Usage : MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu --exec bash /mnt/d/vllm/.../serve_muse_pair_wsl.sh [--stop]
# IMAGE, EXTRA_FLAGS (ex. "--block-size 32"), MUSE_GQA_ATTN=1 : voir le script appele.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
# Emplacements au 29/12 : 01:00.0 (GPU 0), puis 72:00.0 (GPU 2).
HEALTHY=GPU-4100579c-0723-9ba3-0123-e9e439ec1636,GPU-b2d7d542-280b-79f8-2d92-56e57409784d
export CUDA_DEVS=${CUDA_DEVS:-$HEALTHY}
export CHECK_GPUS=${CHECK_GPUS:-${CUDA_DEVS//,/ }}
export PARALLEL=${PARALLEL:---pipeline-parallel-size 2 --long-prefill-token-threshold 512 --long-prefill-token-threshold-adaptive --disable-custom-all-reduce --distributed-executor-backend mp}
export MEMORY=${MEMORY:-64g}
exec bash "$HERE/serve_muse_single_card_wsl.sh" "$@"
