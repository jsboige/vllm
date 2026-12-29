#!/usr/bin/env bash
# Enchaine des variantes de mesure sur GPU 2, sans supervision :
#   pour chaque variante : lancement -> attente de sante -> banc -> arret du conteneur.
#
# usage: bash run_muse_variants.sh
# MUSE_VARIANTS="v0 v0360 ..." choisit les variantes et leur ordre (defaut : toutes).
#
# Tout est ecrit dans $MUSE_OUT (defaut D:/vllm/.tmp/muse_variants_20261229/) (resultats + journaux).
set -uo pipefail

SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
OUT="${MUSE_OUT:-D:/vllm/.tmp/muse_variants_20261229}"
mkdir -p "$OUT"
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

# --- overlay d'attention GQA-packed (recette communautaire) ------------------
# L'overlay n'ajoute que des fichiers : un .pth dans site-packages execute
# l'accroche a l'import du backend FA2. On monte les trois fichiers dans
# /usr/local/lib/python3.14/dist-packages (Python 3.14 comme leur image).
GQA_MOUNTS="$GQA_DIR\\muse_gqa_attn.py:/usr/local/lib/python3.14/dist-packages/muse_gqa_attn.py:ro $GQA_DIR\\muse_gqa_hook.py:/usr/local/lib/python3.14/dist-packages/muse_gqa_hook.py:ro $GQA_DIR\\muse_gqa.pth:/usr/local/lib/python3.14/dist-packages/muse_gqa.pth:ro"
GQA_ENV="MUSE_GQA_ATTN=1 MUSE_GQA_QMAX=128"
OLD_IMG="$IMG"
IMG_0360="${MUSE_IMG_0360:-vllm-openai-muse15-test:v0360-tiers}"

for v in ${MUSE_VARIANTS:-v0 v1 v2 v3 v0360 v0360img}; do
  IMG="$OLD_IMG"
  case "$v" in
    v0) run_variant v0 "" "" "" ;;                                  # etat de la prod, une carte
    v1) run_variant v1 "--block-size 32" "" "" ;;                   # blocs de 128 tokens
    v2) run_variant v2 "" "$GQA_ENV" "$GQA_MOUNTS" ;;               # noyau d'attention GQA
    v3) run_variant v3 "--block-size 32" "$GQA_ENV" "$GQA_MOUNTS" ;; # les deux
    v0360) IMG="$IMG_0360"; run_variant v0360 "" "" "" ;;           # moteur 0.36.0
    v0360b) IMG="$IMG_0360"; run_variant v0360b "--block-size 32" "" "" ;;
    v0360g) IMG="$IMG_0360"; run_variant v0360g "" "$GQA_ENV" "$GQA_MOUNTS" ;;
    # 0.36.0 avec les images acceptees (la prod les refuse : limite a 0).
    # Le dernier drapeau l'emporte sur celui de serve_muse_variant.sh.
    v0360img) IMG="$IMG_0360"; run_variant v0360img '--limit-mm-per-prompt {"image":4,"video":0}' "" "" ;;
    *) echo "[$(ts)] variante inconnue : $v" ;;
  esac
done

echo "[$(ts)] sequence terminee"
