#!/bin/sh
# Fail-closed guard of the Muse Glimmer 1.5 30B downloads. Runs INSIDE the download container.
#
# It refuses (exit 3) BEFORE the first write unless the HF cache is a bind mount of the
# Ubuntu distribution's ext4 disk: /proc/mounts must show "/dev/sd* ext4" at
# /root/.cache/huggingface. Any other form (overlay, tmpfs) means the writes go to the RAM of
# the docker-desktop VM (2026-12-12 incident: 35.2 GiB written that way through a
# //wsl.localhost mount).
# Same contract as the proven D:/vllm/.tmp/qwen4_w5/dl_guard2.sh (validated 2026-12-13).
#
# Environment
#   DL_JOBS           space-separated "<repo id>@<full revision sha>" list, downloaded in this
#                     order; the run stops at the first failure (`hf download` resumes on re-run)
#   MUSE_PREFLIGHT    =1 -> read-only check, exits 0 right after the reports
#   MUSE_MIN_FREE_GIB  refuse (exit 5) when the guest disk has less free space (default 60 =
#                      the 34.2 GiB to download + at least 25 GiB of margin)
# No HF token is passed on purpose: the three repositories are public, requests are anonymous.
set -eu
DST=/root/.cache/huggingface
MIN_FREE_GIB="${MUSE_MIN_FREE_GIB:-60}"
: "${DL_JOBS:?DL_JOBS missing}"
ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }

cache_dir() { printf '%s/hub/models--%s' "$DST" "$(printf '%s' "$1" | tr '/' '-')"; }

state_of() {  # $1 = repo id, $2 = revision -> one line
  d="$(cache_dir "$1")"
  if [ -d "$d/snapshots/$2" ]; then
    n=$(find "$d/snapshots/$2" \( -type f -o -type l \) 2>/dev/null | wc -l | tr -d ' ')
    echo "cached   $1@$2 ($n entries in the snapshot)"
  elif [ -d "$d" ]; then
    echo "partial  $1 (other revisions present: $(ls "$d/snapshots" 2>/dev/null | cut -c1-10 | tr '\n' ' '))"
  else
    echo "absent   $1"
  fi
}

m=$(awk -v d="$DST" '$2==d{print $1,$3}' /proc/mounts)
echo "[$(ts)] guard: mount of $DST = ${m:-ABSENT}"
case "$m" in
  /dev/sd*\ ext4) ;;
  *) echo "[$(ts)] REFUSE (exit 3): $DST is not an ext4 disk of the Ubuntu distribution -> ${m:-ABSENT}"; exit 3 ;;
esac
free_kib=$(df -k "$DST" | tail -1 | awk '{print $4}')
free_gib=$(awk -v k="$free_kib" 'BEGIN{printf "%.1f", k/1048576}')
echo "disk: free=${free_gib} GiB (minimum ${MIN_FREE_GIB} GiB)"
echo "[$(ts)] jobs, in order:"
for spec in $DL_JOBS; do state_of "${spec%@*}" "${spec#*@}"; done

if [ "${MUSE_PREFLIGHT:-0}" = 1 ]; then
  echo "[$(ts)] preflight OK (no write performed)"
  exit 0
fi
[ -w "$DST" ] || { echo "[$(ts)] REFUSE (exit 3): the cache is mounted read-only"; exit 3; }
[ "$free_kib" -ge $((MIN_FREE_GIB * 1048576)) ] || { echo "[$(ts)] REFUSE (exit 5): less than ${MIN_FREE_GIB} GiB free on the guest disk"; exit 5; }

rc=0
for spec in $DL_JOBS; do
  repo="${spec%@*}"
  rev="${spec#*@}"
  echo "[$(ts)] downloading $repo@$rev"
  if ! hf download "$repo" --revision "$rev" --max-workers 3; then
    echo "[$(ts)] FAILED: $repo@$rev -- re-run the launcher, hf download resumes"
    rc=6
    break
  fi
  echo "[$(ts)] done: $repo@$rev"
done
echo "[$(ts)] end of the downloads, rc=$rc"
exit "$rc"
