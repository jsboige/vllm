#!/usr/bin/env bash
# Enchaine des variantes de mesure sur GPU 2, sans supervision :
#   pour chaque variante : lancement -> attente de sante -> banc -> arret du conteneur.
#
# usage: bash run_muse_variants.sh
# Variantes : voir le tableau VARIANTS ci-dessous (nom -> args supplementaires).
#
# Tout est ecrit dans D:/vllm/.tmp/cyc20261228e/ (resultats + journaux).
set -uo pipefail

SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
OUT=D:/vllm/.tmp/cyc20261228e
NAME=vllm-muse15-var
PORT=5012
IMG="${MUSE_IMG:-vllm-openai-muse15-test:tiers-v1}"
GQA_DIR="D:\\vllm\\myia_vllm\\_iteration_log\\muse_glimmer_15_eval\\community_recipe\\gqa_attn"

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }

run_variant() {  # $1 = tag, $2 = args vLLM supplementaires, $3 = env conteneur, $4 = volumes
  local tag="$1" args="$2" envs="$3" mounts="$4"
  echo "[$(ts)] === $tag : lancement (args=« $args » env=« $envs »)"
  docker rm -f "$NAME" >/dev/null 2>&1
  MUSE_DRY=0 MUSE_NAME="$NAME" MUSE_PORT="$PORT" MUSE_IMG="$IMG" \
    MUSE_EXTRA_ARGS="$args" MUSE_ENV="$envs" MUSE_MOUNTS="$mounts" \
    bash "$SCRIPTS/serve_muse_variant.sh" > "$OUT/var_${tag}_launch.txt" 2>&1
  local rc=$?
  if [ $rc -ne 0 ]; then
    echo "[$(ts)] $tag : LANCEMENT REFUSE (rc=$rc) ; voir $OUT/var_${tag}_launch.txt"
    docker logs --tail 30 "$NAME" > "$OUT/var_${tag}_container.log" 2>&1
    return 1
  fi
  python "$SCRIPTS/run_muse_variant.py" --tag "$tag" --container "$NAME" --port "$PORT" \
    --outdir "$OUT/bench_${tag}.json" --stop > "$OUT/var_${tag}.txt" 2>&1
  echo "[$(ts)] === $tag : resultat"
  tail -c 1500 "$OUT/bench_${tag}.json" 2>/dev/null
  echo
  docker rm -f "$NAME" >/dev/null 2>&1
}

# --- variante de reference (etat actuel de la prod, une carte) ---------------
run_variant v0 "" "" ""

# --- granularite de bloc 32 (recette communautaire) ---------------------------
run_variant v1 "--block-size 32" "" ""

# --- overlay d'attention GQA-packed (recette communautaire) ------------------
# L'overlay n'ajoute que des fichiers : un .pth dans site-packages execute
# l'accroche a l'import du backend FA2. On monte les trois fichiers dans
# /usr/local/lib/python3.14/dist-packages (Python 3.14 comme leur image).
GQA_MOUNTS="$GQA_DIR\\muse_gqa_attn.py:/usr/local/lib/python3.14/dist-packages/muse_gqa_attn.py:ro $GQA_DIR\\muse_gqa_hook.py:/usr/local/lib/python3.14/dist-packages/muse_gqa_hook.py:ro $GQA_DIR\\muse_gqa.pth:/usr/local/lib/python3.14/dist-packages/muse_gqa.pth:ro"
run_variant v2 "" "MUSE_GQA_ATTN=1 MUSE_GQA_QMAX=128" "$GQA_MOUNTS"

# --- overlay GQA + bloc 32 ---------------------------------------------------
run_variant v3 "--block-size 32" "MUSE_GQA_ATTN=1 MUSE_GQA_QMAX=128" "$GQA_MOUNTS"

# --- moteur 0.36.0 (image candidate, meme plan de mesure que v0) -------------
OLD_IMG="$IMG"
IMG="${MUSE_IMG_0360:-vllm-openai-muse15-test:v0360-tiers}"
run_variant v0360 "" "" ""
IMG="$OLD_IMG"

echo "[$(ts)] sequence terminee"
