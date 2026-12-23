#!/usr/bin/env bash
# Window: two settings of Muse Glimmer 1.5 30B on GPUs 0/1, each judged on its own measurement:
#   PP=2 instead of TP=2 (throughput) and a cap on long prefills (waiting time of short requests).
#
#   bash myia_vllm/scripts/muse_pp2_window.sh                                   # DRY RUN (default)
#
# WHY. TP=2 synchronises the two cards twice per layer (52 layers) and these cards have no P2P
# (NCCL_P2P_DISABLE=1): a decode step takes about 30 ms in production (engine log of 2026-12-21/22,
# 1 to 5 concurrent requests) against 21 ms on ONE card (46.7 tok/s, 2026-12-20). PP=2 exchanges one
# activation per step and the scheduler staggers two micro-batches. EXPECTED (not measured): a step
# close to 21 ms. PRICE (computed): the 13 full-attention layers split 6 + 7, the KV pool follows the
# larger stage: about 7 % fewer tokens. CHECKED without a boot (2026-12-22): this image accepts the
# config (AsyncScheduler, OffloadingConnector, tiers), the RAM tier sizes its rows on the larger
# stage, the fs tier keys its folder on tp_size/pp_size (no TP=2 block can be read by a PP=2 engine).
#
# THE CAP. The scheduler serves RUNNING requests first and a step holds 2 048 tokens: one big uncached
# prompt takes every step until it is done. MEASURED in production (2026-12-22 02:40Z, one prompt of 30 000 tokens,
# probe_prefill_fairness.py): a short request waits 11.8 s (median) to 26.9 s (max) instead of 1.1 s,
# an open stream freezes up to 4.7 s. `--long-prefill-token-threshold 512` with `-adaptive` gives a
# long prefill max(512, 2048 / requests) tokens per step, the whole step when it is alone.
#
# Preview only. Running either variant requires user approval, a window announced on the global
# dashboard, and a tested independent rollback (a session exit may kill an inline rollback).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PROFILE="$ROOT/myia_vllm/configs/docker/profiles/medium-muse-glimmer-15.yml"
ENV_FILE="$ROOT/myia_vllm/.env"
SVC=vllm-medium-muse-glimmer-15
C=myia_vllm-$( echo "$SVC" | sed 's/^vllm-//' )
GATES="$ROOT/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py"
BENCH="$ROOT/myia_vllm/scripts/testing/bench_qwen4_serving.py"
CAP="--long-prefill-token-threshold 512 --long-prefill-token-threshold-adaptive"
PP="--pipeline-parallel-size 2 $CAP"
TPCAP="--tensor-parallel-size 2 $CAP"
FAIR="$ROOT/myia_vllm/scripts/testing/probe_prefill_fairness.py"
KEEP_RATIO="${KEEP_RATIO:-1.10}"
BOOT_MAX_S="${BOOT_MAX_S:-900}"
ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
say() { echo "[$(ts)] $*"; }
die() { echo "[$(ts)] REFUSE $*" >&2; exit "${1:-2}"; }

[ $# -eq 0 ] || die 2 "preview only; no apply action is available"

compose() { docker compose -f "$PROFILE" --env-file "$ENV_FILE" "$@"; }
hash_of() { PARALLEL_FLAGS_MUSE15="$1" compose config --hash "$SVC" 2>/dev/null | awk '{print $2}'; }
health() { curl -s -o /dev/null -w '%{http_code}' --max-time 8 http://127.0.0.1:5002/health; }

# --- preflight (the dry run stops here on a refusal) ---
for f in "$PROFILE" "$ENV_FILE" "$GATES" "$BENCH" "$FAIR"; do [ -f "$f" ] || die 3 "absent: $f"; done
docker info >/dev/null 2>&1 || die 4 "docker daemon unreachable"
[ -z "${PARALLEL_FLAGS_MUSE15:-}" ] || die 3 "PARALLEL_FLAGS_MUSE15 is already set in this shell: unset it first"
grep -q '^PARALLEL_FLAGS_MUSE15=' "$ENV_FILE" && die 3 "PARALLEL_FLAGS_MUSE15 is already set in .env: read it first"
LIVE="$(docker inspect "$C" --format '{{index .Config.Labels "com.docker.compose.config-hash"}}' 2>/dev/null)"
[ -n "$LIVE" ] || die 4 "engine container absent: $C"
TPH="$(hash_of "")"; PPH="$(hash_of "$PP")"
if [ "$LIVE" != "$TPH" ]; then
  # The profile may have changed since the boot (the engine keeps its old command until it is recreated).
  # Count only: the command of an engine booted before 2026-12-23 holds the API key.
  TP2="$(docker inspect "$C" --format '{{json .Config.Cmd}}' 2>/dev/null | grep -c -- '--tensor-parallel-size 2')"
  [ "$TP2" = 1 ] || die 5 "the running engine is not in TP=2 (running ${LIVE:0:12}, profile ${TPH:0:12})"
  say "NOTE the profile changed since this boot (running ${LIVE:0:12}, profile ${TPH:0:12}): recreating the engine also applies those changes; read git log of the profile first"
fi
[ -n "$PPH" ] && [ "$PPH" != "$TPH" ] || die 5 "the PP=2 configuration does not differ from TP=2"
[ "$(health)" = 200 ] || die 4 "engine not healthy before the window"
COMMIT="$(powershell -NoProfile -Command '$m=Get-CimInstance Win32_PerfRawData_PerfOS_Memory; [int](100*$m.CommittedBytes/$m.CommitLimit)' | tr -d '\r')"
RUN="$(curl -s --max-time 8 http://127.0.0.1:5002/metrics | awk '/^vllm:num_requests_running\{/{print $2}')"
CAPH="$(hash_of "$TPCAP")"; [ -n "$CAPH" ] && [ "$CAPH" != "$TPH" ] && [ "$CAPH" != "$PPH" ] || die 5 "the TP=2 + cap configuration is not distinct"
say "engine TP=2 ${TPH:0:12} -> PP=2 + cap ${PPH:0:12} (fallback TP=2 + cap ${CAPH:0:12}); health 200; requests running: ${RUN:-?}; host commit ${COMMIT:-?} %"
[ "${COMMIT:-100}" -lt 88 ] || die 6 "host commit ${COMMIT} % >= 88 %"
say "plan: measure TP=2 -> recreate $SVC with '$PP' -> wait boot (max ${BOOT_MAX_S}s) -> 9 gates -> measure -> PP=2 kept if N=8 and N=16 >= ${KEEP_RATIO}x and single >= 1.00x, else TP=2 + cap; cap kept if the longest short wait is halved, else today's configuration"
say "DRY RUN: no benchmark, restart, or environment change performed."
