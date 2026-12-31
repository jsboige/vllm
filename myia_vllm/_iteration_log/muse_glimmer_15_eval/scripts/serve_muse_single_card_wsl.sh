#!/usr/bin/env bash
# Secours : moteur Muse Glimmer sur UNE carte, sans le toolkit NVIDIA de conteneur.
# ============================================================================
# Pourquoi ce script existe (incident du 28/12 22:00Z)
#   GPU 1 (0000:02:00.0) est tombe du bus PCIe (WHEA 17 sur le root port, puis
#   nvlddmkm 153) : `nvidia-smi` ne peut plus ouvrir de descripteur sur cette
#   carte, et TOUT conteneur GPU echoue au hook prestart de nvidia-container-cli
#   ("nvml error: generic operating system error") -- y compris pour la carte
#   0, parce que l'outil enumere toutes les cartes avant de les attribuer.
#   Le repli Qwen4 etait donc lui aussi impossible.
#
# Le contournement : sous WSL2, le GPU est expose par /dev/dxg et les
# bibliotheques pilote dans /usr/lib/wsl/lib. Un conteneur qui monte
#   --device /dev/dxg  +  -v /usr/lib/wsl:/usr/lib/wsl  +  LD_LIBRARY_PATH=/usr/lib/wsl/lib
#   initialise CUDA sans passer par nvidia-container-cli. Les cartes
#   individuellement saines restent utilisables (mesure : 2 cartes visibles,
#   la carte 1 cassee est absente de l'enumeration, un tenseur CUDA sur la
#   carte 0 calcule correctement).
#
# Ce que ce script fait de MOINS que la prod (a dire dans le rapport, jamais
# a taire) :
#   - une seule carte (GPU 0) au lieu de PP=2 sur GPU 0+1 ;
#   - pas de tier de KV (ni RAM ni fs) ; le pool GPU fait 513 185 jetons, soit
#     1,96 contexte de 262 144. Avec des demandes de ~130 000 jetons, 3 ou 4
#     requetes le remplissent : 2 a 4 tok/s au total (29/12 00:02Z).
#
# Deux cartes saines : serve_muse_pair_wsl.sh appelle ce script avec CUDA_DEVS,
# CHECK_GPUS et PARALLEL.
#   Ce n'est pas la prod de reference : c'est un secours mesure.
#
# Usage : wsl -d Ubuntu --exec bash /mnt/d/vllm/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/serve_muse_single_card_wsl.sh [--stop]
set -uo pipefail

CNAME=${CNAME:-myia-vllm-muse15-secours}
PORT=${PORT:-5002}
GPU=${GPU:-0}
# CUDA_DEVS = UUID des cartes, ou indices vus par CUDA (cartes saines seulement, ordre
# du bus PCI) ; CHECK_GPUS = UUID ou indices nvidia-smi des memes cartes, pour verifier
# qu'elles sont libres. Preferer les UUID : ils ne changent ni quand une carte est
# perdue, ni quand on deplace une carte.
CUDA_DEVS=${CUDA_DEVS:-0}
CHECK_GPUS=${CHECK_GPUS:-$GPU}
PARALLEL=${PARALLEL:---tensor-parallel-size 1}
EXTRA_FLAGS=${EXTRA_FLAGS:-}
IMAGE=${IMAGE:-vllm-openai-muse15-test:tiers-v1}
REPO=/mnt/d/vllm
# Dans la distribution WSL, HF_CACHE_PATH du .env pointe deja sur le repertoire
# "hub" : le modele est donc sous <cache>/hub/models--... (mesure le 28/12).
HF_CACHE=${HF_CACHE:-/home/user/vllm/.cache/huggingface/hub}
KV_FS=${KV_FS:-/home/user/vllm/.kv-tier-fs}
# NVML de remplacement (nvml_shim.c) : NCCL ouvre toutes les cartes que NVML compte et
# abandonne sur la carte perdue ; sans lui, deux cartes saines ne se parlent pas.
NVML_SHIM=${NVML_SHIM:-/home/user/vllm/nvml_shim}
MIDDLEWARE=$REPO/myia_vllm/middleware
ENVFILE=$REPO/myia_vllm/.env
# Meme dossier que la prod : le controle des acces (cycle_check.py) y lit error_sources.jsonl.
LOGS=${LOGS:-$REPO/myia_vllm/logs}
GQA=$REPO/myia_vllm/_iteration_log/muse_glimmer_15_eval/community_recipe/gqa_attn
MODEL=/root/.cache/huggingface/hub/models--GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-vLLM/snapshots/27363bc1cb8edc7c5d9714588c00487a20b4c7c3

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }

if [ "${1:-}" = "--stop" ]; then
  docker rm -f "$CNAME" >/dev/null 2>&1 && echo "[$(ts)] $CNAME arrete"
  exit 0
fi

# --- cle d'API : jamais en ligne de commande, jamais affichee ---------------
KEY=""
if [ -f "$ENVFILE" ]; then
  KEY=$(tr -d '\r' < "$ENVFILE" | sed -n 's/^VLLM_API_KEY_MEDIUM=//p' | head -1)
fi
if [ -z "$KEY" ]; then
  echo "[$(ts)] PAS DE CLE : VLLM_API_KEY_MEDIUM absent de $ENVFILE -- refus de lancer un moteur ouvert"
  exit 1
fi

# --- preflights -------------------------------------------------------------
echo "[$(ts)] mode secours | $IMAGE | GPU $CHECK_GPUS | port $PORT | $PARALLEL $EXTRA_FLAGS"
for g in $CHECK_GPUS; do
  # Sans -i : avec une carte perdue, "nvidia-smi -i <UUID>" echoue meme pour une carte saine.
  USED=$(nvidia-smi --query-gpu=index,uuid,memory.used --format=csv,noheader,nounits 2>/dev/null | awk -F', *' -v g="$g" '$1 == g || $2 == g { print $3 }')
  echo "[$(ts)] GPU $g utilise : ${USED} MiB"
  if [ -z "$USED" ] || [ "$USED" -gt 4000 ] 2>/dev/null; then
    echo "[$(ts)] GPU $g illisible ou occupe (${USED:-?} MiB > 4000) -- refus de demarrer par-dessus"
    exit 1
  fi
done
if ss -ltn 2>/dev/null | grep -q ":$PORT "; then
  echo "[$(ts)] port $PORT deja occupe -- refus"
  exit 1
fi
SNAP="$HF_CACHE/hub/models--GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-vLLM/snapshots/27363bc1cb8edc7c5d9714588c00487a20b4c7c3"
N=$(ls "$SNAP"/*.safetensors 2>/dev/null | wc -l)
echo "[$(ts)] snapshot : $N fichiers de poids ($SNAP)"
if [ "$N" -lt 265 ]; then
  echo "[$(ts)] SNAPSHOT INCOMPLET ($N < 265) -- refus"
  exit 1
fi

[ -f "$NVML_SHIM/libnvidia-ml.so.1" ] || sh "$(dirname "$0")/build_nvml_shim.sh" "$NVML_SHIM" "$IMAGE"
if [ ! -f "$NVML_SHIM/libnvidia-ml.so.1" ]; then
  echo "[$(ts)] NVML de remplacement absent de $NVML_SHIM -- refus"
  exit 1
fi

docker rm -f "$CNAME" >/dev/null 2>&1

# `-e VLLM_API_KEY` sans valeur : docker la lit dans l'environnement, `ps` ne la montre pas.
export VLLM_API_KEY="$KEY"
echo "[$(ts)] commande :"
docker run -d --name "$CNAME" \
  --device /dev/dxg \
  -v /usr/lib/wsl:/usr/lib/wsl \
  -v "$NVML_SHIM":/opt/nvml_shim:ro \
  -e LD_LIBRARY_PATH=/opt/nvml_shim:/usr/lib/wsl/lib \
  -e NVIDIA_DRIVER_CAPABILITIES=compute,utility \
  -e CUDA_DEVICE_ORDER=PCI_BUS_ID \
  -e CUDA_VISIBLE_DEVICES="$CUDA_DEVS" \
  -e NCCL_P2P_DISABLE=1 \
  -e NCCL_CUMEM_ENABLE=0 \
  -e PARALLEL="$PARALLEL" \
  -e EXTRA_FLAGS="$EXTRA_FLAGS" \
  -e MUSE_GQA_ATTN="${MUSE_GQA_ATTN:-0}" \
  -e MUSE_GQA_QMAX="${MUSE_GQA_QMAX:-128}" \
  --restart on-failure:3 \
  -e HF_HOME=/root/.cache/huggingface \
  -e HF_HUB_OFFLINE=1 \
  -e HF_HUB_DISABLE_TELEMETRY=1 \
  -e VLLM_API_KEY \
  -e VLLM_LOG_DIR=/logs \
  -v "$LOGS":/logs \
  -e VLLM_WSL2_ENABLE_PIN_MEMORY=0 \
  -e VLLM_MAX_REQUEST_BODY_BYTES=0 \
  -e VLLM_FLOAT32_MATMUL_PRECISION=high \
  -e VLLM_ALLOW_LONG_MAX_MODEL_LEN=1 \
  -e MYIA_FS_ADMIT_MIN_HITS=2 \
  -e KEY_GUARD_MUSE15="${KEY_GUARD_MUSE15:-1}" \
  -e OMP_NUM_THREADS=1 \
  -e VLLM_WORKER_MULTIPROC_METHOD=spawn \
  -e PYTHONPATH=/middleware:/opt/kv_tier \
  -v "$HF_CACHE":/root/.cache/huggingface \
  -v "$KV_FS":/kv-tier-fs \
  -v "$MIDDLEWARE":/middleware:ro \
  -v "$REPO/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/patch_nvml_lost_gpu.py":/opt/patch_nvml_lost_gpu.py:ro \
  -v "$REPO/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/serve_muse_single_card_entrypoint.sh":/opt/entrypoint.sh:ro \
  -v "$GQA/muse_gqa_attn.py":/usr/local/lib/python3.14/dist-packages/muse_gqa_attn.py:ro \
  -v "$GQA/muse_gqa_hook.py":/usr/local/lib/python3.14/dist-packages/muse_gqa_hook.py:ro \
  -v "$GQA/muse_gqa.pth":/usr/local/lib/python3.14/dist-packages/muse_gqa.pth:ro \
  -v vllm-compile-cache-muse-secours:/root/.cache/vllm \
  --shm-size "${SHM:-12g}" \
  --memory "${MEMORY:-56g}" --memory-swap "${MEMORY:-56g}" \
  -p "$PORT":8000 \
  -e MODEL="$MODEL" \
  -e PORT=8000 \
  -e GPU_UTIL=0.90 \
  -e MAX_LEN=262144 \
  -e MAX_SEQS=32 \
  -e KV_GB=${KV_GB:-0} \
  --entrypoint /bin/sh \
  "$IMAGE" \
  /opt/entrypoint.sh

echo "[$(ts)] conteneur lance, attente de sante (jusqu'a 30 min)..."
for i in $(seq 1 180); do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://127.0.0.1:$PORT/health" 2>/dev/null)
  if [ "$code" = "200" ]; then
    echo "[$(ts)] SANTE 200 apres $((i * 10)) s"
    docker logs --tail 4000 "$CNAME" 2>&1 | grep -E "GPU KV cache size|Available KV cache memory|Maximum concurrency|model weights take|Application startup complete" | tail -8
    exit 0
  fi
  sleep 10
done
echo "[$(ts)] PAS DE SANTE apres 30 min -- voir : docker logs --tail 200 $CNAME"
exit 1
