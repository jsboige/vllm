#!/bin/bash
# exp0 test runner -- runs INSIDE the throwaway CPU-only container (no --gpus),
# never against a production container:
#
#   MSYS_NO_PATHCONV=1 docker run --rm --name muse15-exp0 --memory 4g \
#     --memory-swap 4g --entrypoint bash \
#     -v 'D:/vllm/.tmp/muse_eval_20261220:/work' vllm-openai-muse15-test:v1 \
#     -lc 'bash /work/exp0/run_tests.sh [suite ...]'
#
#   run_tests.sh                  # the four suites, in order
#   run_tests.sh admission        # one or more of: admission contract deploy tier
#   MYIA_FS_ADMIT_MIN_HITS=0 EXP0_LOG_SUFFIX=.minhits0 run_tests.sh admission
#                                 # control run in a separate log
#
# Code under test: the PATCHED copy of vllm/v1/kv_offload in /work/exp0/work
# (PYTHONPATH shadow, see work/vllm/__init__.py) and the fixed tier module in
# /work/exp0/lru_fs_tier. The plugin tests/exp0_where.py prints the identity
# of every module loaded and aborts the session if the shadow is not active.
#
# Log: /work/exp0/logs/<suite><suffix>.log (overwritten per run), holding the
# pytest output and a final "=== pytest exit=N" line. Exit status: 0 iff every
# requested suite has pytest exit 0.
set -u
EXP0=/work/exp0
EXP0_WORK="${EXP0_WORK:-$EXP0/work}"
export EXP0_WORK
export CUDA_VISIBLE_DEVICES=""
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$EXP0_WORK:$EXP0/lru_fs_tier:$EXP0/tests${PYTHONPATH:+:$PYTHONPATH}"

declare -A FILES=(
  [admission]="$EXP0/tests/admission/test_fs_admission.py"
  [contract]="$EXP0/tests/contract/test_step_commit_protection.py"
  [deploy]="$EXP0/tests/deploy/test_profile_tier_config.py"
  [tier]="$EXP0/tests/tier/test_lru_fs_tier.py"
)
ORDER=(admission contract deploy tier)
if [ "$#" -gt 0 ]; then SUITES=("$@"); else SUITES=("${ORDER[@]}"); fi
SUFFIX="${EXP0_LOG_SUFFIX:-}"
mkdir -p "$EXP0/logs" || exit 2

overall=0
for suite in "${SUITES[@]}"; do
  f="${FILES[$suite]:-}"
  if [ -z "$f" ]; then echo "unknown suite: $suite (admission|contract|deploy|tier)" >&2; exit 2; fi
  log="$EXP0/logs/$suite$SUFFIX.log"
  {
    echo "=== exp0 suite=$suite file=$f image=vllm-openai-muse15-test:v1 EXP0_WORK=$EXP0_WORK"
    echo "=== env MYIA_FS_ADMIT_MIN_HITS=${MYIA_FS_ADMIT_MIN_HITS:-<unset: default 2>} MYIA_FS_ADMIT_GDN_LATEST=${MYIA_FS_ADMIT_GDN_LATEST:-<unset: off>} MYIA_FS_SKIP_REWRITE=${MYIA_FS_SKIP_REWRITE:-<unset: default 1>} MYIA_FS_TOUCH=${MYIA_FS_TOUCH:-<unset: default 1>} CUDA_VISIBLE_DEVICES='${CUDA_VISIBLE_DEVICES}'"
    date -u +"=== start %Y-%m-%dT%H:%M:%SZ"
    python3 -m pytest -q -p no:cacheprovider -p exp0_where -rfE "$f"
    echo "=== pytest exit=$?"
    date -u +"=== end %Y-%m-%dT%H:%M:%SZ"
  } > "$log" 2>&1
  rc="$(grep -o 'pytest exit=[0-9]*' "$log" | tail -1 | cut -d= -f2)"
  summary="$(grep -E '(passed|failed|error|no tests ran)' "$log" | grep -v '^===' | tail -1)"
  echo "[$suite] pytest exit=${rc:-none} :: ${summary:-<no summary line>} :: $log"
  [ "${rc:-1}" = "0" ] || overall=1
done
exit "$overall"