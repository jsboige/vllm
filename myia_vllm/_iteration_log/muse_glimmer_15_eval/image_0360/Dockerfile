# Muse Glimmer 15 overlay -- vLLM 0.36.0 (ENGINE UPGRADE candidate), built 2026-12-28.
# ============================================================================
# Goal: the production image vllm-openai-muse15-test:tiers-v1 is built on
# vLLM 0.35.0rc1.dev928+g44d15cc43 (an upstream nightly of 14/12). vLLM 0.36.0
# was released on 25/12 (vllm/vllm-openai:v0.36.0, pulled locally). This overlay
# puts the SAME three layers on the 0.36.0 base, so the two engines differ only
# by the upstream release:
#
#   BASE      vllm/vllm-openai:v0.36.0 (upstream release, 25/12)
#   + 0001    the author's per-group offset for 4/8-bit compressed-tensors
#             weights and embedding (the INT4-vLLM layout is W = u*scale + corr)
#   + 0002    the author's Muse Glimmer support: quantized token embedding and
#             DFlash drafter over pipeline parallel
#   + 0003    the LANE's fs admission filter (vllm/v1/kv_offload/tiering/manager.py):
#             a chunk cascades to the fs/STORAGE tier only after it was found in
#             the RAM tier at least MYIA_FS_ADMIT_MIN_HITS times (default 2)
#             -- 0003 here is regenerated AGAINST the 0.36.0 file (not the 0.35
#             one) so the context lines are the 0.36.0 ones.
#   + files/lru_fs_tier.py  the TouchOnHitFsTier (fs tier whose mtime = last USE,
#             so the external pruner becomes an LRU over reads); installed at
#             /opt/kv_tier, PYTHONPATH=/opt/kv_tier.
#
# The .diff files are downloaded, untrusted TEXT: they are applied with `patch`,
# nothing in them is executed. Line endings are normalized at build time
# (this repository is checked out with core.autocrlf=true, so a Windows clone
# gives CRLF files; `patch` strips them but the sha256 assertions would not
# match). The build FAILS when a hunk does not apply, when a .rej/.orig file is
# left behind, when the reverse dry-run (proof that every hunk is present) does
# not succeed, when a patched file does not compile, or when a sha256 differs.
#
# Build:
#   docker build -t vllm-openai-muse15-test:v0360-tiers \
#     myia_vllm/_iteration_log/muse_glimmer_15_eval/image_0360
#
# This is a CANDIDATE image: it is not referenced by any profile until a boot on
# GPU 2 has measured it (model load, KV pool, parsers, tiers). The production
# image stays vllm-openai-muse15-test:tiers-v1 until then.
ARG BASE=vllm/vllm-openai:v0.36.0
FROM ${BASE}

LABEL org.opencontainers.image.title="vllm-openai-muse15-test-0360" \
      org.opencontainers.image.description="CANDIDATE overlay: upstream vLLM 0.36.0 + Muse Glimmer patches 0001+0002 + the lane's fs admission filter 0003 + TouchOnHitFsTier. Not a production image." \
      myia.vllm.overlay.version="muse15-test-0360-tiers" \
      myia.vllm.overlay.base.tag="vllm/vllm-openai:v0.36.0" \
      myia.vllm.overlay.patches="0001:sha256:e2a1773b273f,0002:sha256:514358b06f81,0003:sha256:307b5429003c" \
      myia.vllm.overlay.tier_files="lru_fs_tier.py:sha256:9838f15d03fa,manager.py:sha256:735cec302bae"

COPY 0001-wna16-per-group-offset.diff \
     0002-muse-glimmer-quantized-embedding-and-drafter-over-pp.diff \
     0003-fs-admission-tiering.diff \
     /opt/muse-overlay/
COPY files/lru_fs_tier.py /opt/muse-overlay/lru_fs_tier.py

# `patch` ships with dpkg-dev (build-essential) in this base; the apt branch is only a fallback.
RUN set -eux; \
    command -v patch >/dev/null 2>&1 || { apt-get update; apt-get install -y --no-install-recommends patch; rm -rf /var/lib/apt/lists/*; }; \
    pkg="$(python3 -c 'import importlib.util as u; print(u.find_spec("vllm").origin)')"; \
    sp="$(dirname "$(dirname "$pkg")")"; \
    echo "vllm package: $pkg"; \
    echo "site-packages: $sp"; \
    # CRLF -> LF (the checkout of this repository gives CRLF .py/.diff files).
    for f in /opt/muse-overlay/*.diff /opt/muse-overlay/lru_fs_tier.py; do \
        tr -d '\r' < "$f" > "$f.lf"; mv "$f.lf" "$f"; \
    done; \
    echo "lru_fs_tier sha: $(sha256sum /opt/muse-overlay/lru_fs_tier.py | cut -c1-12) (9838f15d03fa expected)"; \
    test "$(sha256sum /opt/muse-overlay/lru_fs_tier.py | cut -c1-12)" = "9838f15d03fa"; \
    files="vllm/model_executor/layers/quantization/compressed_tensors/compressed_tensors.py \
vllm/model_executor/layers/quantization/compressed_tensors/schemes/compressed_tensors_wNa16.py \
vllm/model_executor/layers/quantization/compressed_tensors/compressed_tensors_embedding.py \
vllm/model_executor/models/muse_glimmer.py"; \
    for f in $files; do \
        test -f "$sp/$f"; \
        rm -f "$sp/$(dirname "$f")/__pycache__/$(basename "$f" .py)."*.pyc; \
    done; \
    for p in 0001-wna16-per-group-offset.diff 0002-muse-glimmer-quantized-embedding-and-drafter-over-pp.diff 0003-fs-admission-tiering.diff; do \
        echo "== $p: forward dry-run"; \
        patch -d "$sp" -p1 --forward --dry-run --no-backup-if-mismatch -i "/opt/muse-overlay/$p"; \
        echo "== $p: apply"; \
        patch -d "$sp" -p1 --forward --no-backup-if-mismatch -i "/opt/muse-overlay/$p"; \
        echo "== $p: reverse dry-run (every hunk must now be present)"; \
        patch -d "$sp" -p1 -R --dry-run -i "/opt/muse-overlay/$p"; \
    done; \
    if find "$sp/vllm" -name '*.rej' -o -name '*.orig' | grep -q .; then echo "ERROR: .rej/.orig left behind"; exit 1; fi; \
    for f in $files vllm/v1/kv_offload/tiering/manager.py; do python3 -m py_compile "$sp/$f"; done; \
    echo "manager sha: $(sha256sum "$sp/vllm/v1/kv_offload/tiering/manager.py" | cut -c1-12) (735cec302bae expected)"; \
    test "$(sha256sum "$sp/vllm/v1/kv_offload/tiering/manager.py" | cut -c1-12)" = "735cec302bae"; \
    mkdir -p /opt/kv_tier /kv-tier-fs; \
    install -m 0644 /opt/muse-overlay/lru_fs_tier.py /opt/kv_tier/lru_fs_tier.py; \
    python3 -m py_compile /opt/kv_tier/lru_fs_tier.py; \
    test "$(sha256sum /opt/kv_tier/lru_fs_tier.py | cut -c1-12)" = "9838f15d03fa"; \
    ! grep -q 'dataclasses.replace' /opt/kv_tier/lru_fs_tier.py; \
    echo "tiers overlay OK"

ENV PYTHONPATH=/opt/kv_tier
ENV MYIA_FS_ADMIT_MIN_HITS=2
