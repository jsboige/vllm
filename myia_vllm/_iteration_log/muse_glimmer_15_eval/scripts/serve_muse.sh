#!/usr/bin/env bash
# TEST server for the Muse Glimmer 1.5 30B evaluation (INT4-vLLM) -- GPU 2 ONLY, 127.0.0.1:5012.
#
# DRY BY DEFAULT: unless MUSE_DRY=0, every preflight is run and reported, the command is printed,
# and NOTHING is launched.
#
# It never touches the production containers (myia_vllm-*), never uses GPUs 0/1, never writes to
# the HF cache (mounted read-only) and never needs the network (HF_HUB_OFFLINE=1, local snapshot).
#
# Preflights (real mode stops at the first refusal):
#   1. the test image is present locally
#   2. no container named vllm-muse15-test yet
#   3. nothing listens on 127.0.0.1:5012 / 0.0.0.0:5012
#   4. GPU 2 carries less than MUSE_GPU2_MAX_MIB used (default 1000): GPU 2 belongs to the CoursIA
#      training jobs (78 MiB = idle driver baseline, CLAUDE.md)
#   5. a throwaway read-only container sees the INT4-vLLM snapshot complete on the Ubuntu ext4
#      disk (/dev/sd* ext4 at /root/.cache/huggingface): config.json + every file of the index
#      `docker run` pulls a missing image by default: on 25/12 10:42Z the DRY run of this script,
#      pointed at an upstream image that was not local yet, started its 8.8 GiB download. The
#      throwaway container now runs with `--pull never` (Docker 20.10+): an absent image refuses.
#
# Configuration = the author's measured TEXT configuration on one card, overlay v1 (patches 0001
# + 0002): --tensor-parallel-size 1 (the offset groups must not be split), FP8 KV cache on the
# global-attention layers only, Muse Glimmer tool and reasoning parsers.
#   --limit-mm-per-prompt '{"image":0,"video":0}' is REQUIRED with overlay v1: the unpatched
#   vision tower is built unquantized (nn.Linear without quant_config) while this checkpoint's
#   vision weights are 4/8-bit packed; patch 0004 is what wires quantization into the tower.
#   With image and video at 0, vLLM skips the tower ("Tower model components are automatically
#   skipped when --limit-mm-per-prompt is set to zero for all of their modalities",
#   vllm/model_executor/models/interfaces.py) -- the author's text-only setup.
#
# Flags checked in this image (vLLM 0.35.0rc1.dev928+g44d15cc43), `vllm serve --help` built with
# the platform forced to CPU: --kv-cache-dtype (fp8 among the choices), --kv-cache-dtype-skip-layers
# ('sliding_window' is a documented value), --speculative-config with method 'dflash',
# --tool-call-parser muse_glimmer (63 choices, muse_glimmer among them), --reasoning-parser.
# The image has NO default CMD (ENTRYPOINT ["vllm","serve"]): --host and --port are passed.
#
# Syntax check: `bash -n` ALONE.  Follow: docker logs --tail 80 vllm-muse15-test
# Health (once up): curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5012/health
# Stop (this test container only): docker stop vllm-muse15-test
set -uo pipefail

HERE=/d/vllm/.tmp/muse_eval_20261220
IMG="${MUSE_IMG:-vllm-openai-muse15-test:v1}"
# BACKSLASH form on purpose (binds the Ubuntu ext4 disk itself; the forward-slash form goes
# through the Windows share into the RAM of the docker-desktop VM, incident of 2026-12-12).
SRC='\\wsl.localhost\Ubuntu\home\user\vllm\.cache\huggingface\hub'
DST=/root/.cache/huggingface
NAME=vllm-muse15-test
PORT=5012
REV_INT4=27363bc1cb8edc7c5d9714588c00487a20b4c7c3
REV_DRAFTER=a1902fe681e3a827df540a378397a084a41fa1aa
MODEL="$DST/hub/models--GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-vLLM/snapshots/$REV_INT4"
DRAFTER="$DST/hub/models--GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-assistant-vLLM/snapshots/$REV_DRAFTER"
DRY="${MUSE_DRY:-1}"
GPU2_MAX_MIB="${MUSE_GPU2_MAX_MIB:-1000}"
# GPU memory utilization: 0.90 for the model alone; the DFlash-2 drafter needs more room for the
# KV cache (0.90 + drafter => "No available memory for the cache blocks" at boot, 20/12 19:49Z;
# the author serves at 0.95). Override with MUSE_GPU_UTIL=0.95.
GPU_UTIL="${MUSE_GPU_UTIL:-0.90}"
# On one 24 GB card the drafter costs +2.1 GiB (weights + non-torch), +2.0 GiB peak activations and +1.8 GiB
# CUDA graphs: even at 0.95 "0 KV cache blocks fit" (20/12 19:55Z). MUSE_EXTRA_ARGS appends flags verbatim
# (word-split; a repeated flag keeps its LAST value), e.g. for the drafter on one card:
#   MUSE_EXTRA_ARGS="--max-num-seqs 32 --max-model-len 32768 --compilation-config {\"cudagraph_mode\":\"PIECEWISE\"}"
EXTRA=()
[ -z "${MUSE_EXTRA_ARGS:-}" ] || read -r -a EXTRA <<< "$MUSE_EXTRA_ARGS"
ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
FAILED=0
ok() { echo "[$(ts)] OK     $*"; }
refuse() {  # $1 = exit code for real mode, rest = message; dry mode records and goes on
  local rc=$1; shift
  echo "[$(ts)] REFUSE $*" >&2
  FAILED=1
  if [ "$DRY" = 0 ]; then exit "$rc"; fi
}
[ "$DRY" = 0 ] || [ "$DRY" = 1 ] || { echo "[$(ts)] REFUSE MUSE_DRY must be 0 (launch) or 1 (dry, default), got '$DRY'" >&2; exit 2; }
echo "[$(ts)] mode: $([ "$DRY" = 0 ] && echo REAL || echo DRY) | image $IMG | GPU 2 only | port 127.0.0.1:$PORT"

# 1. image
docker image inspect "$IMG" >/dev/null 2>&1 || refuse 4 "test image absent: $IMG (build it from $HERE/image)"

# 2. container name
if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
  refuse 4 "a container $NAME already exists (docker logs --tail 80 $NAME to read it)"
else
  ok "no container named $NAME"
fi

# 3. port
if netstat -ano 2>/dev/null | grep -E -q -e '^\s*TCP\s+(127\.0\.0\.1|0\.0\.0\.0):'"$PORT"'\s+\S+\s+LISTENING' -e '^\s*TCP\s+(\[::\]|\[::1\]):'"$PORT"'\s+\S+\s+LISTENING'; then
  refuse 4 "port $PORT is already bound on this host"
else
  ok "port $PORT is free"
fi

# 4. GPU 2
used=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits 2>/dev/null | tr -d ' ' | awk -F',' '$1==2{print $2}')
if [ -z "$used" ]; then
  refuse 6 "GPU 2 not readable through nvidia-smi"
elif [ "$used" -gt "$GPU2_MAX_MIB" ]; then
  refuse 5 "GPU 2 carries ${used} MiB (limit ${GPU2_MAX_MIB} MiB): a CoursIA job is using it, not launching"
else
  ok "GPU 2 carries ${used} MiB (limit ${GPU2_MAX_MIB} MiB)"
fi

# 5. snapshot, seen from a read-only throwaway container (no GPU)
echo "[$(ts)] snapshot check (read-only container, no GPU, --pull never):"
MSYS_NO_PATHCONV=1 docker run --rm -i --pull never --name "${NAME}-pre" \
  -e HF_HOME="$DST" -e HF_HUB_OFFLINE=1 -e MUSE_MODEL="$MODEL" -e MUSE_DRAFTER="$DRAFTER" -e MUSE_WANT_DRAFTER="${MUSE_DRAFTER:-0}" \
  -v "$SRC:$DST:ro" --entrypoint sh "$IMG" -s <<'EOF'
set -u
rc=0
m=$(awk -v d=/root/.cache/huggingface '$2==d{print $1,$3}' /proc/mounts)
echo "  mount of /root/.cache/huggingface = ${m:-ABSENT}"
case "$m" in /dev/sd*\ ext4) ;; *) echo "  REFUSE (exit 3): the cache is not a bind mount of the Ubuntu ext4 disk"; exit 3 ;; esac
check_dir() {  # $1 = label, $2 = directory
  if [ ! -f "$2/config.json" ]; then echo "  REFUSE: $1: no config.json under $2"; rc=3; return; fi
  python3 - "$1" "$2" <<'PY'
import json, os, sys
label, d = sys.argv[1], sys.argv[2]
names = []
idx = os.path.join(d, "model.safetensors.index.json")
if os.path.exists(idx):
    with open(idx, encoding="utf-8") as f:
        names = sorted(set(json.load(f)["weight_map"].values()))
else:
    names = sorted(n for n in os.listdir(d) if n.endswith(".safetensors"))
missing = [n for n in names if not os.path.exists(os.path.join(d, n))]
total = sum(os.path.getsize(os.path.join(d, n)) for n in names if n not in missing)
print("  %s: %d weight files in the index, %d missing, %.2f GiB resolved" % (label, len(names), len(missing), total / 2**30))
sys.exit(1 if missing else 0)
PY
  [ $? = 0 ] || rc=3
}
check_dir "INT4-vLLM@${MUSE_MODEL##*/}" "$MUSE_MODEL"
if [ "${MUSE_WANT_DRAFTER:-0}" = 1 ]; then check_dir "drafter@${MUSE_DRAFTER##*/}" "$MUSE_DRAFTER"; fi
exit $rc
EOF
prc=$?
[ "$prc" = 0 ] && ok "snapshot(s) complete" || refuse 3 "snapshot check rc=$prc (download not finished, or cache not mounted from the Ubuntu disk)"

# The command. --memory-swap equals --memory: no swap beyond the limit, like the production
# profile (memswap_limit: 64g). --ipc host as specified by the lane: tensor parallel 1 opens no
# shared-memory file; note the production watchdog purges /dev/shm/vllm_offload_*, psm_* and
# sem.mp-* in that shared namespace at each production restart.
# MUSE_SHM_SIZE=<size> switches to a PRIVATE /dev/shm (--shm-size) instead of --ipc host: required
# for a TIERED test (the RAM offload region lives in the container's shm; the prod watchdog purges
# /dev/shm/vllm_offload_*, psm_* and sem.mp-* in the shared --ipc host namespace at each prod
# restart). MUSE_MEMORY bounds the container (default 64g; --memory-swap equals --memory, no swap
# beyond the limit, like the production profile).
SHM_SIZE="${MUSE_SHM_SIZE:-}"
MEMORY="${MUSE_MEMORY:-64g}"
IPC_ARGS=(--ipc host)
if [ -n "$SHM_SIZE" ]; then IPC_ARGS=(--shm-size "$SHM_SIZE"); fi
CMD=(docker run -d --name "$NAME" --gpus '"device=2"' "${IPC_ARGS[@]}" --memory "$MEMORY" --memory-swap "$MEMORY"
  -p "127.0.0.1:${PORT}:8000"
  -v "$SRC:$DST:ro"
  -e HF_HOME="$DST" -e HF_HUB_OFFLINE=1 -e HF_HUB_DISABLE_TELEMETRY=1
  -e CUDA_DEVICE_ORDER=PCI_BUS_ID -e CUDA_VISIBLE_DEVICES=2
  "$IMG"
  --host 0.0.0.0 --port 8000
  --model "$MODEL"
  --served-model-name muse-glimmer-15-test
  --dtype bfloat16
  --tensor-parallel-size 1
  --max-model-len 65536
  --gpu-memory-utilization "$GPU_UTIL"
  --enable-prefix-caching
  --kv-cache-dtype fp8
  --kv-cache-dtype-skip-layers sliding_window
  --limit-mm-per-prompt '{"image":0,"video":0}'
  --tool-call-parser muse_glimmer
  --reasoning-parser muse_glimmer
  --enable-auto-tool-choice)
# Default reasoning effort, server-side: this build registers FrontendArgs.default_chat_template_kwargs
# as `--default-chat-template-kwargs` (vllm/entrypoints/common/cli_args.py) and merges it UNDER the
# request's chat_template_kwargs (ChatParams.with_defaults -> merge_kwargs(defaults, request); an
# explicit request value wins, None keeps the default). The Muse template defaults to xhigh
# ("Reasoning strength: 512.") when the caller passes nothing; MUSE_REASONING_EFFORT (default
# medium -> "Reasoning strength: 32.") makes medium the default for every caller (user choice
# 2026-12-21 for the migration). MUSE_REASONING_EFFORT=off omits the flag (template default xhigh).
REASONING_EFFORT="${MUSE_REASONING_EFFORT:-medium}"
if [ "$REASONING_EFFORT" != off ]; then
  CMD+=(--default-chat-template-kwargs "{\"reasoning_effort\":\"$REASONING_EFFORT\"}")
fi
# Optional DFlash-2 drafter (Meta's INT4 assistant in the same layout, 1.67 GiB). The author
# measured 1.78 tokens per step with INT4-vLLM on two RTX 3090. On this host speculative decoding
# lost aggregate throughput under load for every method measured on Qwen4 (CLAUDE.md, "CLOSE
# 0/5"): measure before keeping it. MUSE_DRAFTER=1 appends:
#   --speculative-config '{"method":"dflash","model":"<drafter snapshot>","num_speculative_tokens":7}'
if [ "${MUSE_DRAFTER:-0}" = 1 ]; then
  CMD+=(--speculative-config "{\"method\":\"dflash\",\"model\":\"$DRAFTER\",\"num_speculative_tokens\":7}")
fi
[ ${#EXTRA[@]} -eq 0 ] || CMD+=("${EXTRA[@]}")
echo "[$(ts)] command:"
printf '  MSYS_NO_PATHCONV=1'; printf ' %q' "${CMD[@]}"; echo

if [ "$FAILED" != 0 ]; then
  echo "[$(ts)] NOT launched: at least one preflight refused (see REFUSE lines above)" >&2
  exit 1
fi
if [ "$DRY" != 0 ]; then
  echo "[$(ts)] DRY: nothing launched (MUSE_DRY=0 launches, GPU 2 only)"
  exit 0
fi
MSYS_NO_PATHCONV=1 "${CMD[@]}"
rc=$?
echo "[$(ts)] rc=$rc ; follow: docker logs --tail 80 $NAME ; health: curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORT/health"
exit "$rc"
