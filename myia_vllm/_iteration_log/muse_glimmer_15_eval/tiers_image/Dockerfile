# Muse Glimmer 15 overlay T -- recipe of the PRODUCTION image since 2026-12-21 (medium-muse-glimmer-15.yml).
# Built 2026-12-21 00:57:59Z as vllm-openai-muse15-test:tiers-v1 (id a16a47c56a41, local, never
# pulled) while the model was still a candidate; the tag keeps "test" in its name for that reason.
# Rebuild from THIS directory: docker build -t vllm-openai-muse15-test:tiers-v1 myia_vllm/_iteration_log/muse_glimmer_15_eval/tiers_image
# The base image is built from ../image (author patches 0001 + 0002 on the upstream nightly).
# Base: vllm-openai-muse15-test:v1 (upstream nightly 44d15cc4 + author patches 0001+0002).
# Adds the lane's myia KV tier patches (Experiment 0, CPU suites green 20/12):
#   manager.py      = vllm/v1/kv_offload/tiering/manager.py + 0001-admission-filter-newbase.patch
#                     (+286/-2, 9 anchor hunks; sha256[:12] b589a848bdf6) -- fs admission filter
#                     (MYIA_FS_ADMIT_MIN_HITS, default 2: a chunk cascades to STORAGE tiers only
#                     after >= N primary-tier (RAM) lookup hits; 0 restores upstream write-through)
#   lru_fs_tier.py  = TouchOnHitFsTier with the new-base fix (partial store job rebuilt through
#                     type(job_metadata)(...), no dataclasses.replace; sha256[:12] 9838f15d03fa)
#                     installed at /opt/kv_tier, PYTHONPATH=/opt/kv_tier, fs root /kv-tier-fs
# (built 2026-12-21 from the scratch copy .tmp/muse_eval_20261220/tiers_image, identical files)
ARG BASE=vllm-openai-muse15-test:v1
FROM ${BASE}

COPY files/manager.py /opt/muse-tiers/manager.py
COPY files/lru_fs_tier.py /opt/muse-tiers/lru_fs_tier.py

RUN set -eux; \
    pkg="$(python3 -c 'import importlib.util as u; print(u.find_spec("vllm").origin)')"; \
    sp="$(dirname "$(dirname "$pkg")")"; \
    dst="$sp/vllm/v1/kv_offload/tiering/manager.py"; \
    test -f "$dst"; \
    cp "$dst" /opt/muse-tiers/manager.pristine.py; \
    sha256sum /opt/muse-tiers/manager.pristine.py /opt/muse-tiers/manager.py; \
    rm -f "$sp/vllm/v1/kv_offload/tiering/__pycache__/manager."*.pyc; \
    install -m 0644 /opt/muse-tiers/manager.py "$dst"; \
    mkdir -p /opt/kv_tier /kv-tier-fs; \
    install -m 0644 /opt/muse-tiers/lru_fs_tier.py /opt/kv_tier/lru_fs_tier.py; \
    python3 -m py_compile "$dst" /opt/kv_tier/lru_fs_tier.py; \
    test "$(sha256sum "$dst" | cut -c1-12)" = "b589a848bdf6"; \
    test "$(sha256sum /opt/kv_tier/lru_fs_tier.py | cut -c1-12)" = "9838f15d03fa"; \
    ! grep -q 'dataclasses.replace' /opt/kv_tier/lru_fs_tier.py; \
    echo "tiers overlay OK"

ENV PYTHONPATH=/opt/kv_tier
ENV MYIA_FS_ADMIT_MIN_HITS=2
LABEL myia.vllm.overlay.version="muse15-test-tiers-v1" \
      myia.vllm.overlay.base="vllm-openai-muse15-test:v1" \
      myia.vllm.overlay.tier_patches="manager.py:sha256:b589a848bdf6,lru_fs_tier.py:sha256:9838f15d03fa"