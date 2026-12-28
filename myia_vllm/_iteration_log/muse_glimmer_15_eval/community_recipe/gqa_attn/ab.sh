#!/usr/bin/env bash
# A/B driver for the attention work (notes/attention.md). Run under ONE flock hold, e.g.
#   flock /tmp/qwen4-gpu.lock patches/gqa_attn/ab.sh results/attn/r1 "base|" "gqa|ATTN=fa OVERLAYS=...,gqa_attn" ...
# Each spec "label|ENV=.. ENV=..|benches" boots launch/${PROFILE:-general}.sh with the env, runs the benches
# (default "dab,as,gref"; dab = decode_ab step ms, as = agent_stream short/16k/64k, gref = greedy_ref
# record (first spec) / compare (others), nll, needle, lp = logprob vs lp_bf16) and removes the container.
set -u
cd "$(dirname "$0")/../.."
out=$1; shift
mkdir -p "$out"
PROFILE=${PROFILE:-general}
NAME=muse-glimmer; PORT=8030
[ "$PROFILE" = onegpu ] && { NAME=muse-glimmer-1gpu; PORT=8031; }
export BASE=http://127.0.0.1:$PORT
ref=""
for spec in "$@"; do
  IFS='|' read -r label envs benches <<<"$spec"
  benches=${benches:-dab,as,gref}
  echo "=== $label [$envs] ($benches) $(date +%T)" | tee -a "$out/log.txt"
  docker rm -f "$NAME" >/dev/null 2>&1
  env FORCE=1 $envs launch/$PROFILE.sh > "$out/$label.boot.txt" 2>&1 || { echo "boot failed"; cat "$out/$label.boot.txt"; continue; }
  ok=0
  for i in $(seq 1 180); do
    sleep 5
    curl -sf "$BASE/v1/models" >/dev/null && { ok=1; break; }
    docker ps -q -f name="^$NAME\$" | grep -q . || break
  done
  docker logs "$NAME" > "$out/$label.server.log" 2>&1
  if [ $ok != 1 ]; then echo "$label: server DIED" | tee -a "$out/log.txt"; tail -30 "$out/$label.server.log"; continue; fi
  grep -E "gqa_attn|Maximum concurrency|KV cache size|block_size" "$out/$label.server.log" | head -8 | tee -a "$out/log.txt"
  for b in ${benches//,/ }; do
    case $b in
      dab)
        python3 bench/decode_ab.py --label "$label" --tokens 512 --reps 2 --c4-reps 0 --warmup 1 \
          --out "$out/${label}_dab.json" > "$out/${label}_dab.log" 2>&1
        python3 - "$out/${label}_dab.json" <<'PY' | tee -a "$out/log.txt"
import json,sys; d=json.load(open(sys.argv[1])); s=d.get("sections", d)
for k,v in s.items():
    if not isinstance(v,dict) or not isinstance(v.get("decode_tok_s"),dict): continue
    t=v["decode_tok_s"]["median"]; al=v["accept_len"]["median"]
    print(f"  dab {k:18s} {t:6.1f} tok/s  AL {al:4.2f}  step {1000*al/t:5.2f} ms")
PY
        ;;
      as)
        python3 bench/agent_stream.py --contexts "${AS_CTX:-short,16k,64k}" --reps 1 --warmup 1 --max-tokens 256 \
          --label "$label" --out "$out/${label}_as.json" > "$out/${label}_as.log" 2>&1
        python3 - "$out/${label}_as.json" <<'PY' | tee -a "$out/log.txt"
import json,sys,statistics as st; d=json.load(open(sys.argv[1]))
for ctx, c in d["contexts"].items():
    def agg(kind):
        runs = c.get(kind, {}).get("runs", [])
        if not runs: return "-"
        f = lambda key: st.median([r[key] for r in runs if r.get(key) is not None])
        ic = st.median([r["chunk"]["inter_chunk_ms"]["p50"] for r in runs if r.get("chunk")])
        al = st.median([r["spec"]["mean_acceptance_length"] for r in runs if r.get("spec")])
        return f"ttft {f('ttft_s'):6.2f}s dec {f('decode_tok_s'):6.1f} tok/s AL {al:4.2f} ic50 {ic:5.2f}ms"
    print(f"  as {ctx:6s} prompt {c['cold']['runs'][0]['prompt_tokens'] if c.get('cold',{}).get('runs') else '-':>7}  cold[{agg('cold')}]  warm[{agg('warm')}]")
PY
        ;;
      gref)  # record every config; compare against the first spec's record (offline: gref_cmp.py A B)
        python3 bench/greedy_ref.py record --out "$out/${label}_gref.json" > "$out/${label}_gref.log" 2>&1
        if [ -z "$ref" ]; then ref="$out/${label}_gref.json"; echo "  gref ref = $label" | tee -a "$out/log.txt"
        else python3 patches/gqa_attn/gref_cmp.py "$ref" "$out/${label}_gref.json" | sed 's/^/  gref /' | tee -a "$out/log.txt"; fi
        ;;
      nll)
        python3 bench/nll.py --out "$out/${label}_nll.json" > "$out/${label}_nll.log" 2>&1
        tail -3 "$out/${label}_nll.log" | sed 's/^/  nll /' | tee -a "$out/log.txt" ;;
      lp)
        python3 bench/logprob_ref.py compare --ref results/ab_dtype/lp_bf16.json --out "$out/${label}_lp.json" \
          > "$out/${label}_lp.log" 2>&1
        tail -6 "$out/${label}_lp.log" | sed 's/^/  lp /' | tee -a "$out/log.txt" ;;
      needle)
        python3 bench/needle.py --lengths "${NEEDLE_LENS:-16000,64000,128000}" --out "$out/${label}_needle.json" \
          > "$out/${label}_needle.log" 2>&1
        tail -6 "$out/${label}_needle.log" | sed 's/^/  needle /' | tee -a "$out/log.txt" ;;
      tool)
        python3 bench/toolcall_parity.py > "$out/${label}_tool.log" 2>&1
        tail -3 "$out/${label}_tool.log" | sed 's/^/  tool /' | tee -a "$out/log.txt" ;;
    esac
  done
  docker logs "$NAME" > "$out/$label.server.log" 2>&1
  grep -cE "Traceback|ERROR" "$out/$label.server.log" | sed "s/^/  server errors: /" | tee -a "$out/log.txt"
  docker rm -f "$NAME" >/dev/null 2>&1
done
echo "=== done $(date +%T)" | tee -a "$out/log.txt"
