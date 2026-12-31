#!/bin/sh
# Point d'entree du conteneur de secours (GPU unique, incident du 28/12).
# Le lanceur (serve_muse_single_card_wsl.sh) monte ce fichier et passe les
# variables par -e ; tout ce qui contient des guillemets (le JSON du
# connecteur KV) vit ici, pas dans la ligne de commande du lanceur.
set -e

# Une carte perdue fait echouer NVML : vLLM demande le nom de TOUTES les cartes
# au demarrage et l'exception tue le moteur. Le patch rend un nom fictif pour
# la carte morte (scripts/patch_nvml_lost_gpu.py).
python3 /opt/patch_nvml_lost_gpu.py || true

MODEL=${MODEL:-/root/.cache/huggingface/hub/models--GuilhermeCBR--Muse-Glimmer-1.5-30B-INT4-vLLM/snapshots/27363bc1cb8edc7c5d9714588c00487a20b4c7c3}
PORT=${PORT:-8000}
GPU_UTIL=${GPU_UTIL:-0.90}
MAX_LEN=${MAX_LEN:-262144}
MAX_SEQS=${MAX_SEQS:-32}
KV_GB=${KV_GB:-0}
# Une carte par defaut ; serve_muse_pair_wsl.sh passe les drapeaux PP=2 de la prod.
PARALLEL=${PARALLEL:---tensor-parallel-size 1}

# Le tier de KV n'est configure que si KV_GB > 0 : avec --kv-offloading-size 0
# le connecteur exige quand meme cpu_bytes_to_use et le moteur refuse de
# demarrer ("cpu_bytes_to_use must be specified in kv_connector_extra_config",
# mesure le 28/12 22:18Z).
TIER=""
if [ "$KV_GB" -gt 0 ]; then
  TIER="--kv-offloading-size $KV_GB --kv-offloading-backend native --kv-transfer-config {\"kv_connector\":\"OffloadingConnector\",\"kv_role\":\"kv_both\",\"kv_load_failure_policy\":\"recompute\",\"kv_connector_extra_config\":{\"spec_name\":\"TieringOffloadingSpec\",\"secondary_tiers\":[{\"type\":\"TouchOnHitFsTier\",\"module_path\":\"lru_fs_tier\",\"root_dir\":\"/kv-tier-fs\",\"n_read_threads\":16,\"n_write_threads\":16}]}}"
else
  echo "SECOURS: pas de tier de KV (KV_GB=0) -- tout le KV reste sur la carte"
fi

# Garde de cle (key_guard.py, 31/12) : sans elle /invocations et /tokenize
# repondent sans cle (mesure du 31/12 sur la prod). Le drapeau est REPETE, une
# valeur chacun : avec un seul --middleware, la seconde valeur est lue comme le
# tag du modele et perdue (mesure dans l'image servi, 31/12). KEY_GUARD_MUSE15=0
# = le repli (pas de second --middleware).
GUARD="--middleware key_guard.KeyGuard"
if [ "${KEY_GUARD_MUSE15:-1}" = "0" ]; then GUARD=""; fi

exec vllm serve \
  --host 0.0.0.0 \
  --port "$PORT" \
  --model "$MODEL" \
  --served-model-name qwen4-35b-a3b qwen3.6-35b-a3b swift-1.5-27b muse-glimmer-15-30b \
  $PARALLEL \
  --dtype bfloat16 \
  --limit-mm-per-prompt '{"image":0,"video":0}' \
  --gpu-memory-utilization "$GPU_UTIL" \
  --max-model-len "$MAX_LEN" \
  --max-num-seqs "$MAX_SEQS" \
  --kv-cache-dtype fp8 \
  --kv-cache-dtype-skip-layers sliding_window \
  --enable-chunked-prefill \
  --enable-prefix-caching \
  --enable-prompt-tokens-details \
  --enable-auto-tool-choice \
  --tool-call-parser muse \
  --reasoning-parser muse_answer \
  --reasoning-parser-plugin /middleware/muse_answer_constraint.py \
  --default-chat-template-kwargs '{"reasoning_effort":"medium"}' \
  --middleware error_source_capture.ErrorSourceCapture \
  $GUARD \
  $TIER ${EXTRA_FLAGS:-}
