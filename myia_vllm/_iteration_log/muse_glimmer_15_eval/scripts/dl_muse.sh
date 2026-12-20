#!/usr/bin/env bash
# Guarded download of the Muse Glimmer 1.5 30B evaluation checkpoints into the HF cache of the
# Ubuntu distribution (its ext4 disk), through the bind mount written in the BACKSLASH form.
# Same shape as the proven D:/vllm/.tmp/qwen4_w5/dl_swiftq4.sh (validated 2026-12-13):
#   1. read-only preflight (the cache is mounted :ro)  ->  2. fail-closed guard INSIDE the
#   container (dl_guard_muse.sh)  ->  3. detached container limited to 6g.
# Idempotent: `hf download` resumes and skips what is already there. The three repositories are
# downloaded one after the other, in the order of DL_JOBS; the run stops at the first failure.
#
# DRY BY DEFAULT: unless MUSE_DRY=0, only the read-only preflight runs and nothing is downloaded.
#
# Syntax check: `bash -n` ALONE before any launch (never chain `bash -n x && bash x`: that trap
# launched a real production window on 2026-12-12).
#
# After a run the container `muse15-dl` stays (exited). Read it with
# `docker logs --tail 60 muse15-dl`; remove it by hand before re-running the launcher (which
# refuses, exit 4, while it exists). The state of the cache itself: dl_stat_muse.sh (inside Ubuntu).
set -uo pipefail

HERE=/d/vllm/.tmp/muse_eval_20261220
# Upstream nightly 44d15cc43dd72c1ef9eca8e37ff08704897eb7b8, pinned by its index digest (it has
# the `hf` CLI; nothing else of it is used here).
IMG="vllm/vllm-openai@sha256:f77ba7b4837709e327164434ed072d104e2ba16c30dcdcc47ceec2692c4cb070"
# BACKSLASH form on purpose: Docker then binds the Ubuntu ext4 disk itself. The forward-slash
# form (//wsl.localhost/...) wrote 35.2 GiB into the RAM of the docker-desktop VM on 2026-12-12.
SRC='\\wsl.localhost\Ubuntu\home\user\vllm\.cache\huggingface\hub'
DST=/root/.cache/huggingface
GUARD='D:\vllm\.tmp\muse_eval_20261220\dl_guard_muse.sh'
NAME=muse15-dl
LOG="$HERE/dl_muse.log"
# Repo id @ pinned revision (full sha), in download order: 15.54 GiB, 1.67 GiB, 17.01 GiB.
DL_JOBS="GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM@27363bc1cb8edc7c5d9714588c00487a20b4c7c3 \
GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-assistant-vLLM@a1902fe681e3a827df540a378397a084a41fa1aa \
GuilhermeCBR/Muse-Glimmer-1.5-30B-W4@70514800364374750f7533dbc0edfa242c216f29"
export DL_JOBS
ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }

[ -f "$HERE/dl_guard_muse.sh" ] || { echo "[$(ts)] guard missing: $HERE/dl_guard_muse.sh"; exit 2; }
if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
  echo "[$(ts)] a container $NAME already exists:" | tee -a "$LOG"
  docker ps -a --filter "name=^${NAME}\$" --format '{{.Names}} {{.Status}}' | tee -a "$LOG"
  exit 4
fi

echo "[$(ts)] preflight: cache mounted READ-ONLY" | tee -a "$LOG"
MSYS_NO_PATHCONV=1 docker run --rm --name "${NAME}-pre" \
  -e HF_HOME="$DST" -e MUSE_PREFLIGHT=1 -e DL_JOBS \
  -v "$SRC:$DST:ro" \
  -v "$GUARD:/dl_guard.sh:ro" \
  --entrypoint sh "$IMG" /dl_guard.sh 2>&1 | tee -a "$LOG"
rc=${PIPESTATUS[0]}
if [ "$rc" != 0 ]; then
  echo "[$(ts)] preflight rc=$rc : NO download launched" | tee -a "$LOG"
  exit "$rc"
fi
if [ "${MUSE_DRY:-1}" != 0 ]; then
  echo "[$(ts)] MUSE_DRY=${MUSE_DRY:-1} : stop after the preflight (MUSE_DRY=0 downloads)" | tee -a "$LOG"
  exit 0
fi

echo "[$(ts)] detached launch: $NAME" | tee -a "$LOG"
MSYS_NO_PATHCONV=1 docker run -d --name "$NAME" \
  --memory 6g --memory-swap 6g \
  -e HF_HOME="$DST" -e HF_HUB_DISABLE_PROGRESS_BARS=1 -e HF_HUB_DISABLE_TELEMETRY=1 -e DL_JOBS \
  -v "$SRC:$DST" \
  -v "$GUARD:/dl_guard.sh:ro" \
  --entrypoint sh "$IMG" /dl_guard.sh >> "$LOG" 2>&1
rc=$?
echo "[$(ts)] rc=$rc ; log: docker logs --tail 60 $NAME ; state: wsl -d Ubuntu -u root -- sh /mnt/d/vllm/.tmp/muse_eval_20261220/dl_stat_muse.sh" | tee -a "$LOG"
exit "$rc"
