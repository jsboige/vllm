#!/bin/sh
# READ-ONLY verification of the three Muse checkpoints in the HF cache of the Ubuntu disk.
# Repo dir = models--<owner>--<name> (huggingface_hub layout; the content lives in the cache-wide
# sharded store <cache>/blobs/<xx>/<sha256>, reached through the snapshot symlinks).
R=/home/user/vllm/.cache/huggingface/hub/hub
date -u +%Y-%m-%dT%H:%M:%SZ
for spec in \
  "GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-vLLM 27363bc1cb8edc7c5d9714588c00487a20b4c7c3 277 16681521881" \
  "GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-assistant-vLLM a1902fe681e3a827df540a378397a084a41fa1aa 6 1790356656" \
  "GuilhermeCBR--Muse-Glimmer-1.5-30B-W4 70514800364374750f7533dbc0edfa242c216f29 130 18269601281"; do
  set -- $spec; d="$R/models--$1"; rev=$2; e=$3; eb=$4
  if [ ! -d "$d/snapshots/$rev" ]; then echo "-- $1: snapshot $rev ABSENT (dir present: $([ -d "$d" ] && echo yes || echo no))"; continue; fi
  n=0; b=0; dg=0
  for l in "$d/snapshots/$rev"/*; do
    [ -L "$l" ] || [ -e "$l" ] || continue
    n=$((n + 1))
    if [ -L "$l" ] && [ ! -e "$l" ]; then dg=$((dg + 1)); continue; fi
    b=$((b + $(stat -Lc %s "$l" 2>/dev/null || echo 0)))
  done
  awk -v n="$n" -v e="$e" -v b="$b" -v eb="$eb" -v dg="$dg" -v nm="$1" 'BEGIN{
    printf "-- %s: files=%d/%d  bytes=%.2f/%.2f GiB  dangling=%d  %s\n", nm, n, e, b/1073741824, eb/1073741824, dg, (n >= e && b == eb && dg == 0) ? "COMPLETE" : "CHECK"}'
done
find "$R" -maxdepth 4 -name '*.incomplete' 2>/dev/null | wc -l | sed 's/^/incomplete files left: /'
df -k "$R" | tail -1 | awk '{printf "guest disk: free=%.2f GiB of %.1f\n",$4/1048576,$2/1048576}'
