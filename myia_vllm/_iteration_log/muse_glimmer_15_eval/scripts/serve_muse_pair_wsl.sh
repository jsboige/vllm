#!/usr/bin/env bash
# Muse Glimmer sur les DEUX cartes saines (GPU 0 et 2) quand GPU 1 est perdue.
#
# Meme voie que serve_muse_single_card_wsl.sh (/dev/dxg, sans nvidia-container-cli),
# avec les drapeaux paralleles de la prod : PP=2 et plafond de pre-remplissage de
# 512 jetons. CUDA ne compte que les cartes saines : 0 = GPU 0, 1 = GPU 2.
# GPU 2 appartient a CoursIA : ne pas lancer sans son accord ecrit.
#
# Usage : MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu --exec bash /mnt/d/vllm/.../serve_muse_pair_wsl.sh [--stop]
# IMAGE, EXTRA_FLAGS (ex. "--block-size 32"), MUSE_GQA_ATTN=1 : voir le script appele.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
export CUDA_DEVS=${CUDA_DEVS:-0,1}
export CHECK_GPUS=${CHECK_GPUS:-0 2}
export PARALLEL=${PARALLEL:---pipeline-parallel-size 2 --long-prefill-token-threshold 512 --long-prefill-token-threshold-adaptive --disable-custom-all-reduce --distributed-executor-backend mp}
export MEMORY=${MEMORY:-64g}
exec bash "$HERE/serve_muse_single_card_wsl.sh" "$@"
