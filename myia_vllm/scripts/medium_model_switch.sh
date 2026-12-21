#!/usr/bin/env bash
# Switch the medium model of :5002 between the profiles this lane keeps armed (ai-01, GPUs 0/1).
#
#   bash myia_vllm/scripts/medium_model_switch.sh <muse|qwen4>            # DRY RUN (default): prints the plan
#   bash myia_vllm/scripts/medium_model_switch.sh <muse|qwen4> --apply    # does it
#
# What --apply does: `docker compose down` of the OTHER known profile if its engine container
# exists, then `docker compose up -d` of the target. Nothing else: no image build, no pull.
#
# RULES (CLAUDE.md, "Common Commands"): a prod restart, a switch or a rollback is a user GO plus a
# window announced on the `global` dashboard BEFORE the gesture (start time + expected duration).
# The switch itself cuts the requests in flight: read `num_requests_running` on /metrics first.
#
# Rollback to Qwen4 = the same script with `qwen4`. The Swift rollback (medium-swift15-27b-fstier.yml)
# stays the two documented commands of CLAUDE.md (different image, same port/keys/aliases).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_FILE="$ROOT/myia_vllm/.env"

declare -A PROFILE CONTAINER
PROFILE[muse]="myia_vllm/configs/docker/profiles/medium-muse-glimmer-15.yml"
CONTAINER[muse]="myia_vllm-medium-muse-glimmer-15"
PROFILE[qwen4]="myia_vllm/configs/docker/profiles/medium-qwen4-35b-a3b.yml"
CONTAINER[qwen4]="myia_vllm-medium-qwen4-35b-a3b"
ORDER=(muse qwen4)

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
say() { echo "[$(ts)] $*"; }
die() { echo "[$(ts)] REFUSE $*" >&2; exit "${1:-2}"; }

TARGET="${1:-}"
MODE="${2:-}"
case "$TARGET" in muse|qwen4) ;; *) die 2 "usage: $0 <muse|qwen4> [--apply]  (got '${TARGET}')" ;; esac
case "$MODE" in ""|--apply) ;; *) die 2 "second argument must be --apply or absent (got '${MODE}')" ;; esac
[ -n "${PROFILE[$TARGET]}" ] || die 2 "unknown target '$TARGET'"

# Preflights (the dry run stops here on a refusal)
[ -f "$ROOT/${PROFILE[$TARGET]}" ] || die 3 "target profile absent: ${PROFILE[$TARGET]}"
[ -f "$ENV_FILE" ] || die 3 "env file absent (names only are read by compose, never printed)"
docker info >/dev/null 2>&1 || die 4 "docker daemon unreachable"
for k in "${ORDER[@]}"; do
  [ -f "$ROOT/${PROFILE[$k]}" ] || die 3 "profile absent: ${PROFILE[$k]} (needed to bring it down)"
done
running() {  # prints the known engines whose container exists
  local names; names="$(docker ps -a --format '{{.Names}}')"
  local k out=()
  for k in "${ORDER[@]}"; do grep -qx "${CONTAINER[$k]}" <<<"$names" && out+=("$k"); done
  echo "${out[*]:-none}"
}
RUNNING="$(running)"
say "target: $TARGET (${PROFILE[$TARGET]})"
say "known engine containers present now: $RUNNING"
[ "$RUNNING" = "$TARGET" ] && say "NOTE: the target engine container already exists -- 'up -d' will recreate it only if its configuration changed"

for k in "${ORDER[@]}"; do
  [ "$k" = "$TARGET" ] && continue
  grep -qw "$k" <<<"$RUNNING" || { say "step: $k engine not present, nothing to bring down"; continue; }
  say "step: docker compose -f ${PROFILE[$k]} --env-file myia_vllm/.env down   (stops ${CONTAINER[$k]} and its sidecars)"
done
say "step: docker compose -f ${PROFILE[$TARGET]} --env-file myia_vllm/.env up -d   (starts ${CONTAINER[$TARGET]} and its sidecars)"
say "after: docker logs --tail 60 ${CONTAINER[$TARGET]} ; curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5002/health"

if [ "$MODE" != --apply ]; then
  say "DRY RUN: nothing executed. A switch is a user GO + a window announced on global first; then: $0 $TARGET --apply"
  exit 0
fi

for k in "${ORDER[@]}"; do
  [ "$k" = "$TARGET" ] && continue
  grep -qw "$k" <<<"$RUNNING" || continue
  say "bringing $k down"
  docker compose -f "$ROOT/${PROFILE[$k]}" --env-file "$ENV_FILE" down || die 5 "compose down of $k failed"
done
say "starting $TARGET"
docker compose -f "$ROOT/${PROFILE[$TARGET]}" --env-file "$ENV_FILE" up -d || die 6 "compose up of $TARGET failed"
say "issued: $(docker inspect --format 'status={{.State.Status}} started={{.State.StartedAt}}' "${CONTAINER[$TARGET]}" 2>/dev/null)"
say "follow: docker logs --tail 60 ${CONTAINER[$TARGET]} ; health: curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5002/health"
say "rollback: $0 $( [ "$TARGET" = muse ] && echo qwen4 || echo muse ) --apply   (announce the window on global first)"
