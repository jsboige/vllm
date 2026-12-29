#!/usr/bin/env bash
# Lanceur de variante pour la mesure GPU 2 (Muse Glimmer 1.5 30B, une carte, port 5012).
#
# Variante de myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/serve_muse.sh :
# celle-ci lance, attend la sante, et n'applique que ce qui est demande.
#
# DRY PAR DEFAUT : MUSE_DRY=0 lance reellement.
#
# Variables :
#   MUSE_IMG          image locale (defaut : l'image de prod)
#   MUSE_NAME         nom du conteneur (defaut vllm-muse15-var)
#   MUSE_PORT         port hote (defaut 5012)
#   MUSE_GPU          index GPU (defaut 2)
#   MUSE_GPU_UTIL     gpu-memory-utilization (defaut 0.90)
#   MUSE_MODEL        chemin du modele dans le conteneur
#   MUSE_EXTRA_ARGS   drapeaux vLLM supplementaires (word-split)
#   MUSE_ENV          env supplementaires du conteneur, "K=V K2=V2"
#   MUSE_MOUNTS       volumes supplementaires, "src:dst[:ro] src2:dst2"
#   MUSE_MEMORY       limite memoire du conteneur (defaut 64g)
#   MUSE_VIA          "toolkit" (defaut, --gpus) ou "dxg" : sans nvidia-container-cli,
#                     par /dev/dxg depuis la distribution Ubuntu. Seule voie possible
#                     quand une carte est perdue (28/12 : tout --gpus echoue).
#
# Garde-fous : GPU libre (< 1000 MiB), port libre, conteneur inexistant,
# image presente localement (--pull never), snapshot complet vu d'un conteneur jetable.
set -uo pipefail

IMG="${MUSE_IMG:-vllm-openai-muse15-test:tiers-v1}"
NAME="${MUSE_NAME:-vllm-muse15-var}"
PORT="${MUSE_PORT:-5012}"
GPU="${MUSE_GPU:-2}"
GPU_UTIL="${MUSE_GPU_UTIL:-0.90}"
MEMORY="${MUSE_MEMORY:-64g}"
DRY="${MUSE_DRY:-1}"
GPU_MAX_MIB="${MUSE_GPU_MAX_MIB:-1000}"
# Forma antislashes : la forme oblique passe par le partage Windows (RAM de la VM),
# incident du 2026-12-12.
SRC='\\wsl.localhost\Ubuntu\home\user\vllm\.cache\huggingface\hub'
DST=/root/.cache/huggingface
REV_INT4=27363bc1cb8edc7c5d9714588c00487a20b4c7c3
MODEL="${MUSE_MODEL:-$DST/hub/models--GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-vLLM/snapshots/$REV_INT4}"

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
ok() { echo "[$(ts)] OK     $*"; }
refuse() { local rc=$1; shift; echo "[$(ts)] REFUSE $*" >&2; FAILED=1; if [ "$DRY" = 0 ]; then exit "$rc"; fi; }
FAILED=0
echo "[$(ts)] mode: $([ "$DRY" = 0 ] && echo REAL || echo DRY) | $IMG | GPU $GPU | port $PORT | util $GPU_UTIL"

docker image inspect "$IMG" >/dev/null 2>&1 || refuse 4 "image absente : $IMG"

if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
  refuse 4 "un conteneur $NAME existe deja (docker logs --tail 80 $NAME)"
else
  ok "pas de conteneur $NAME"
fi

if netstat -ano 2>/dev/null | grep -E -q -e '^\s*TCP\s+(127\.0\.0\.1|0\.0\.0\.0):'"$PORT"'\s+\S+\s+LISTENING' -e '^\s*TCP\s+(\[::\]|\[::1\]):'"$PORT"'\s+\S+\s+LISTENING'; then
  refuse 4 "le port $PORT est deja pris"
else
  ok "port $PORT libre"
fi

used=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits 2>/dev/null | tr -d ' ' | awk -F',' -v g="$GPU" '$1==g{print $2}')
if [ -z "$used" ]; then
  refuse 6 "GPU $GPU illisible par nvidia-smi"
elif [ "$used" -gt "$GPU_MAX_MIB" ]; then
  refuse 5 "GPU $GPU porte ${used} MiB (limite ${GPU_MAX_MIB} MiB) : un job l'utilise, pas de lancement"
else
  ok "GPU $GPU porte ${used} MiB"
fi

echo "[$(ts)] snapshot (conteneur jetable, --pull never) :"
MSYS_NO_PATHCONV=1 docker run --rm -i --pull never --name "${NAME}-pre" \
  -e HF_HOME="$DST" -e HF_HUB_OFFLINE=1 -e MUSE_MODEL="$MODEL" \
  -v "$SRC:$DST:ro" --entrypoint sh "$IMG" -s <<'EOF'
set -u
m=$(awk -v d=/root/.cache/huggingface '$2==d{print $1,$3}' /proc/mounts)
echo "  montage de /root/.cache/huggingface = ${m:-ABSENT}"
case "$m" in /dev/sd*\ ext4) ;; *) echo "  REFUSE: le cache n'est pas un bind mount du disque ext4 Ubuntu"; exit 3 ;; esac
python3 - "$MUSE_MODEL" <<'PY'
import json, os, sys
d = sys.argv[1]
idx = os.path.join(d, "model.safetensors.index.json")
names = sorted(set(json.load(open(idx, encoding="utf-8"))["weight_map"].values())) if os.path.exists(idx) else []
missing = [n for n in names if not os.path.exists(os.path.join(d, n))]
total = sum(os.path.getsize(os.path.join(d, n)) for n in names if n not in missing)
print("  %d fichiers de poids, %d manquants, %.2f GiB resolus" % (len(names), len(missing), total / 2**30))
sys.exit(1 if missing else 0)
PY
EOF
prc=$?
[ "$prc" = 0 ] && ok "snapshot complet" || refuse 3 "controle du snapshot rc=$prc"

EXTRA=()
[ -z "${MUSE_EXTRA_ARGS:-}" ] || read -r -a EXTRA <<< "$MUSE_EXTRA_ARGS"
ENVS=()
if [ -n "${MUSE_ENV:-}" ]; then
  # Each variable needs its own -e: passed bare, docker read the first one as the image name.
  for e in $MUSE_ENV; do ENVS+=(-e "$e"); done
fi
MOUNTS=()
if [ -n "${MUSE_MOUNTS:-}" ]; then
  for m in $MUSE_MOUNTS; do MOUNTS+=(-v "$m"); done
fi
# Le plugin de raisonnement "muse_answer" est enregistre par vLLM au demarrage
# (--reasoning-parser-plugin) : sans le middleware monte, le nom n'existe pas et
# le moteur refuse de demarrer (KeyError, 28/12 21:45Z).
MIDDLEWARE="${MUSE_MIDDLEWARE:-D:/vllm/myia_vllm/middleware}"
if [ -d "$MIDDLEWARE" ]; then
  MOUNTS+=(-v "D:\\vllm\\myia_vllm\\middleware:/middleware:ro")
  EXTRA_PARSER=(--reasoning-parser muse_answer --reasoning-parser-plugin /middleware/muse_answer_constraint.py)
  echo "[$(ts)] middleware monte : $MIDDLEWARE -> /middleware (plugin muse_answer)"
else
  EXTRA_PARSER=(--reasoning-parser muse)
  echo "[$(ts)] middleware ABSENT ($MIDDLEWARE) : raisonnement 'muse' (pas de plugin)"
fi

CMD=(docker run -d --name "$NAME" --gpus "\"device=$GPU\"" --ipc host --memory "$MEMORY" --memory-swap "$MEMORY"
  -p "127.0.0.1:${PORT}:8000"
  -v "$SRC:$DST:ro"
  -e HF_HOME="$DST" -e HF_HUB_OFFLINE=1 -e HF_HUB_DISABLE_TELEMETRY=1
  -e CUDA_DEVICE_ORDER=PCI_BUS_ID -e CUDA_VISIBLE_DEVICES="$GPU"
  "${MOUNTS[@]}" "${ENVS[@]}"
  "$IMG"
  --host 0.0.0.0 --port 8000
  --model "$MODEL"
  --served-model-name muse-glimmer-15-test
  --dtype bfloat16
  --tensor-parallel-size 1
  --max-model-len "${MUSE_MAX_LEN:-262144}"
  --max-num-seqs "${MUSE_MAX_SEQS:-32}"
  --gpu-memory-utilization "$GPU_UTIL"
  --enable-chunked-prefill
  --enable-prefix-caching
  --enable-prompt-tokens-details
  --kv-cache-dtype fp8
  --kv-cache-dtype-skip-layers sliding_window
  --limit-mm-per-prompt '{"image":0,"video":0}'
  --tool-call-parser "${MUSE_TOOL_PARSER:-muse}"
  "${EXTRA_PARSER[@]}"
  --enable-auto-tool-choice
  --default-chat-template-kwargs '{"reasoning_effort":"medium"}')
[ ${#EXTRA[@]} -eq 0 ] || CMD+=("${EXTRA[@]}")

echo "[$(ts)] commande :"
printf '  MSYS_NO_PATHCONV=1'; printf ' %q' "${CMD[@]}"; echo

if [ "$FAILED" != 0 ]; then
  echo "[$(ts)] PAS de lancement : un controle a refuse" >&2
  exit 1
fi
if [ "$DRY" != 0 ]; then
  echo "[$(ts)] DRY : rien de lance"
  exit 0
fi
if [ "${MUSE_VIA:-toolkit}" = dxg ]; then
  # Meme commande vLLM ; seuls changent l'acces a la carte et la forme des chemins.
  lin() { local s="${1//\\//}"; printf '%s' "${s/#D://mnt/d}"; }
  REPO_LIN=/mnt/d/vllm/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts
  SRC_LIN=/home/user/vllm/.cache/huggingface/hub
  BUS=$(nvidia-smi --query-gpu=index,pci.bus_id --format=csv,noheader 2>/dev/null | tr -d ' ' | awk -F',' -v g="$GPU" '$1==g{split($2,b,":"); print b[2]}')
  LAUNCH="${MUSE_LAUNCH_DIR:-D:/vllm/.tmp}/launch_dxg_${NAME}.sh"
  DXG=(--device /dev/dxg -v /usr/lib/wsl:/usr/lib/wsl -e LD_LIBRARY_PATH=/usr/lib/wsl/lib -e CUDA_DEVICE_ORDER=PCI_BUS_ID)
  VLLM_ARGS=(); seen=0
  for a in "${CMD[@]}"; do
    [ "$seen" = 1 ] && VLLM_ARGS+=("$a")
    [ "$a" = "$IMG" ] && seen=1
  done
  LMOUNTS=()
  for ((i = 1; i < ${#MOUNTS[@]}; i += 2)); do LMOUNTS+=(-v "$(lin "${MOUNTS[$i]}")"); done
  RUN=(docker run -d --name "$NAME" "${DXG[@]}" --ipc host --memory "$MEMORY" --memory-swap "$MEMORY"
    -p "127.0.0.1:${PORT}:8000" -v "$SRC_LIN:$DST:ro"
    -v "$REPO_LIN/patch_nvml_lost_gpu.py:/opt/patch_nvml_lost_gpu.py:ro"
    -e HF_HOME="$DST" -e HF_HUB_OFFLINE=1 -e HF_HUB_DISABLE_TELEMETRY=1
    -e VLLM_WORKER_MULTIPROC_METHOD=spawn
    "${LMOUNTS[@]}" "${ENVS[@]}")
  {
    echo '#!/usr/bin/env bash'
    echo '# Genere par serve_muse_variant.sh (MUSE_VIA=dxg) -- ne pas editer.'
    echo 'set -uo pipefail'
    echo "want=$((16#${BUS:-0}))"
    printf 'idx=$(docker run --rm --pull never'; printf ' %q' "${DXG[@]}" --entrypoint python3 "$IMG"
    printf ' -c %q 2>/dev/null)\n' "import torch; print([i for i in range(torch.cuda.device_count()) if torch.cuda.get_device_properties(i).pci_bus_id == $((16#${BUS:-0}))][0])"
    echo 'case "$idx" in [0-9]) ;; *) echo "REFUSE carte introuvable pour CUDA (bus $want) : $idx"; exit 6 ;; esac'
    echo 'echo "indice CUDA $idx pour le bus $want"'
    printf '%q ' "${RUN[@]}"; printf -- '-e CUDA_VISIBLE_DEVICES="$idx" --entrypoint sh %q -c %q sh' "$IMG" 'python3 /opt/patch_nvml_lost_gpu.py; exec vllm serve "$@"'
    printf ' %q' "${VLLM_ARGS[@]}"; echo
  } > "$LAUNCH"
  echo "[$(ts)] voie dxg : $LAUNCH (bus ${BUS:-?})"
  MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu --exec bash "$(lin "$LAUNCH")"
else
  MSYS_NO_PATHCONV=1 "${CMD[@]}"
fi
rc=$?
echo "[$(ts)] rc=$rc ; suivi : docker logs --tail 80 $NAME ; sante : curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORT/health"
exit "$rc"
