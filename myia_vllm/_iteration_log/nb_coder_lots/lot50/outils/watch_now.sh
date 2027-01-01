#!/usr/bin/env bash
# Upstream watch of the cycle, both closed lists, outputs to dated files.
# usage: bash watch_now.sh <stamp> [--write-baseline|--qualify]
set -u
STAMP="$1"; shift
W=D:/vllm/myia_vllm/scripts/testing/qwen4_upstream_watch.py
OUT=D:/vllm/.tmp/cyc0730
# Le script lit lui-même le jeton du compte actif (`gh auth token`, capturé, jamais affiché) :
# `gh-as` refuse à juste titre `gh auth token`, et GITHUB_TOKEN vide n'est pas « non défini ».
date -u +"start %Y-%m-%dT%H:%M:%SZ"
python -I "$W" "$@" > "$OUT/watch_qwen4_${STAMP}.txt" 2>&1; echo "qwen4 rc=$?"
python -I "$W" --manifest "$OUT/../../myia_vllm/configs/muse_glimmer_upstream_watch.json" "$@" > "$OUT/watch_muse_${STAMP}.txt" 2>&1; echo "muse rc=$?"
date -u +"end %Y-%m-%dT%H:%M:%SZ"
