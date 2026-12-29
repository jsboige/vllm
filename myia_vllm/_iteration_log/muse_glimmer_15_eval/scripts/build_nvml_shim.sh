#!/bin/sh
# Builds nvml_shim.c into $1/libnvidia-ml.so.1 with the engine image's gcc.
#
# The shim must depend on the real library BY PATH: both carry the soname libnvidia-ml.so.1, and a
# normal link would record that name, so the shim would depend on itself. An empty library without a
# soname, placed at the real path inside the build container, makes ld record the path.
# Usage (Ubuntu WSL): sh build_nvml_shim.sh /home/user/vllm/nvml_shim [image]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${1:-/home/user/vllm/nvml_shim}
IMAGE=${2:-vllm-openai-muse15-test:tiers-v1}
docker run --rm --entrypoint sh -v "$HERE":/s:ro -v "$OUT":/o "$IMAGE" -ec '
  R=/usr/lib/wsl/lib/libnvidia-ml.so.1
  mkdir -p /usr/lib/wsl/lib
  echo "" | gcc -shared -fPIC -x c - -o "$R"
  gcc -shared -fPIC -O2 -Wall -Wl,-soname,libnvidia-ml.so.1 -o /o/libnvidia-ml.so.1 /s/nvml_shim.c -Wl,--no-as-needed "$R" -ldl
  readelf -d /o/libnvidia-ml.so.1 | grep -E "NEEDED|SONAME"
'
