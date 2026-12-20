#!/usr/bin/env bash
# Waits for the drafter-enabled Muse test server (GPU 2 slot, 20/12), benches it, captures the engine counters,
# then STOPS and REMOVES the lane's test container vllm-muse15-test (never a myia_vllm-* container).
set -u
M=/d/vllm/.tmp/cyc1917/muse
BASE=http://127.0.0.1:5012
MODEL=muse-glimmer-15-test
ts() { date -u +%H:%M:%SZ; }
healthy=0
for i in $(seq 1 110); do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$BASE/health" 2>/dev/null)
  st=$(docker inspect -f '{{.State.Status}}' vllm-muse15-test 2>/dev/null)
  if [ "$code" = "200" ]; then echo "[$(ts)] HEALTH 200 after ${i}x5s"; healthy=1; break; fi
  if [ "$st" != "running" ]; then echo "[$(ts)] CONTAINER state=$st after ${i}x5s (boot failed)"; break; fi
  sleep 5
done
docker logs --tail 600 vllm-muse15-test > "$M/drafter_boot_full.log" 2>&1
grep -E 'Available KV cache memory|GPU KV cache size|Maximum concurrency|CUDAGraph memory|padding layers|Application startup|Free memory on device|Capturing.*took|ERROR' "$M/drafter_boot_full.log" | cut -c1-420 > "$M/drafter_boot_lines.txt"
echo "--- boot lines"; cat "$M/drafter_boot_lines.txt"
if [ "$healthy" = 1 ]; then
  echo "--- models"; curl -s "$BASE/v1/models" | cut -c1-300; echo
  echo "--- content"; python "$M/content_check.py" "$BASE" "$MODEL"; echo "content rc=$?"
  echo "--- serving bench start $(ts)"
  python /d/vllm/myia_vllm/scripts/testing/bench_qwen4_serving.py --base "$BASE" --model "$MODEL" --out "$M/bench_serving_muse_drafter.json" > "$M/bench_serving_muse_drafter.log" 2>&1
  echo "serving rc=$? end $(ts)"; tail -4 "$M/bench_serving_muse_drafter.log" | cut -c1-300
  curl -s "$BASE/metrics" | grep -E '^vllm:(spec_decode|num_preemptions_total|request_success_total|prompt_tokens_total|generation_tokens_total)' | head -30 > "$M/drafter_metrics_serving.txt"
  echo "--- capabilities start $(ts)"
  timeout 420 python "$M/bench_capabilities_muse_effort.py" --base "$BASE" --model "$MODEL" --out "$M/bench_capabilities_muse_drafter.json" > "$M/bench_capabilities_muse_drafter.log" 2>&1
  echo "capabilities rc=$? end $(ts)"; grep -E '^(suite|SUMMARY|[0-9]+/)' "$M/bench_capabilities_muse_drafter.log" | cut -c1-200 | tail -12
  grep -c '^PASS' "$M/bench_capabilities_muse_drafter.log" | sed 's/^/PASS lines: /'
  grep '^FAIL' "$M/bench_capabilities_muse_drafter.log" | cut -c1-200
  curl -s "$BASE/metrics" | grep -E '^vllm:(spec_decode|num_preemptions_total|request_success_total|prompt_tokens_total|generation_tokens_total)' | head -30 > "$M/drafter_metrics.txt"
  echo "--- metrics (after capabilities)"; cut -c1-240 "$M/drafter_metrics.txt"
fi
echo "--- stop $(ts)"
docker stop vllm-muse15-test; echo "stop rc=$?"
docker rm vllm-muse15-test; echo "rm rc=$?"
sleep 3
echo "--- gpu after"; nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader
echo "--- containers"; docker ps --format '{{.Names}}\t{{.Status}}'
echo "[$(ts)] done"
