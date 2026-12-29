#!/usr/bin/env bash
# Muse from GPUs 0 and 2 (fallback of 29 Dec 2026) back to GPUs 0 and 1 (prod profile), and the way back.
#
#   bash muse_back_on_01.sh            # dry: checks and plan, changes nothing
#   bash muse_back_on_01.sh --apply    # does it; when prod does not answer in 12 min, goes back by itself
#   bash muse_back_on_01.sh --back     # GPUs 0 and 2 again (GPU 1 lost, or errors on its link)
#
# Run it from Git Bash on ai-01. Announce the cut on the `global` dashboard first: about 5 min of 5xx.
# GPU 2 belongs to CoursIA: --back needs their loan to be still running, see GPU1_LOSS_20261228.md.
# --apply ends the study of GPU 1 (its load would share the card with prod) but keeps the recorder on the
# three cards: a loss under the real load is then written second by second.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERE_WIN="$(cygpath -m "$HERE")"
ROOT="$(cd "$HERE/../../../.." && pwd)"
PROFILE="$ROOT/myia_vllm/configs/docker/profiles/medium-muse-glimmer-15.yml"
ENV_FILE="$ROOT/myia_vllm/.env"
PROD=myia_vllm-medium-muse-glimmer-15
STUDY=D:/vllm/.tmp/gpu1
PY=C:/Users/MYIA/miniconda3/envs/llmcompressor/python.exe
PAIR=/mnt/d/vllm/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/serve_muse_pair_wsl.sh
NEED_GB=26   # RAM tier 16 GB + the engine's own host memory (about 8 GB) + a little
MODE="${1:-}"

say() { echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*"; }
die() { say "REFUSE $*"; exit 2; }
health() { curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:5002/health; }
compose() { docker compose -f "$PROFILE" --env-file "$ENV_FILE" "$@"; }
ps1() { powershell.exe -NoProfile -Command "$1" | tr -d '\r'; }
campaign_pids() { ps1 "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -match 'gpu1_campaign.py.* (run|load)' }).ProcessId"; }

back() {
  say "back to GPUs 0 and 2"
  compose stop
  MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu --exec env MUSE_GQA_ATTN=1 bash "$PAIR"
  say "health $(health)"
}

case "$MODE" in ""|--apply|--back) ;; *) die "usage: $0 [--apply|--back]" ;; esac
[ "$MODE" = --back ] && { back; [ "$(health)" = 200 ]; exit $?; }

# Checks, the same in the dry run
SMI="$(nvidia-smi --query-gpu=index,pci.bus_id,uuid,pcie.link.gen.current,pcie.link.width.current,memory.used --format=csv,noheader 2>&1 | tr -d '\r')"
echo "$SMI"
[ "$(grep -cE '^[0-9]+, ' <<<"$SMI")" = 3 ] || die "the three cards do not all answer"
[ -f "$ENV_FILE" ] || die "env file absent"
docker info >/dev/null 2>&1 || die "Docker does not answer"
ERR="$(nvidia-smi pci -i 1 -gErrCnt | tr -d '\r' | grep -vE 'L0_TO_RECOVERY|lane|LANE_ERROR|^GPU' | grep -vE ':[[:space:]]+0$' | grep -E ':')"
[ -z "$ERR" ] || die "GPU 1 has PCIe errors since the boot: $ERR"
FREE="$(ps1 "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)")"
say "host memory free: ${FREE} GB, wanted ${NEED_GB} once the fallback (about 8 GB) is stopped"
[ $((FREE + 8)) -ge "$NEED_GB" ] || die "not enough host memory for the RAM tier: hold the nb_coder launches first"
say "study of GPU 1, processes: $(campaign_pids | tr '\n' ' ')"
say "plan: STOP file, wait for the study to leave GPU 1; stop the fallback; compose up with MUSE_GQA_ATTN=1; nine gates; recorder again"
if [ "$MODE" != --apply ]; then say "DRY: nothing changed"; exit 0; fi

touch "$STUDY/STOP"
for _ in $(seq 60); do [ -z "$(campaign_pids)" ] && break; sleep 5; done
[ -z "$(campaign_pids)" ] || die "the study still holds GPU 1 after 5 min; prod untouched"
# The next logon must not put Muse on GPUs 0 and 2 again: the prod containers restart alone.
ps1 "Remove-ItemProperty -Path HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\RunOnce -Name vllm-gpu1-boot -ErrorAction SilentlyContinue" || true
say "study stopped, RunOnce entry removed; the cut starts"
MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu --exec bash "$PAIR" --stop
sleep 10
MUSE_GQA_ATTN=1 compose up -d || { back; die "compose up failed"; }
for _ in $(seq 144); do [ "$(health)" = 200 ] && break; sleep 5; done
if [ "$(health)" != 200 ]; then
  docker logs --tail 60 "$PROD" > "$STUDY/prod_failed_$(date -u +%Y%m%dT%H%M).log" 2>&1
  back; die "prod did not answer in 12 min, log in $STUDY"
fi
say "health 200 on GPUs 0 and 1"
mv "$STUDY/STOP" "$STUDY/STOP.$(date -u +%Y%m%dT%H%M)"
ps1 "Start-Process -FilePath '$PY' -ArgumentList '-W ignore -X utf8 $HERE_WIN/gpu1_campaign.py record' -WindowStyle Hidden" || true
python -I "$HERE/prod_gates_muse.py"
RC=$?
say "gates exit $RC. Way back: bash $0 --back"
exit $RC
