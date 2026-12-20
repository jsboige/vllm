# Muse Glimmer 1.5 30B evaluation overlay, v1 -- TEST IMAGE, never a production image.
# (No `# syntax=` directive on purpose: the built-in BuildKit frontend is enough, so the build
#  pulls nothing from the network once the base image is local.)
#
# Base: the upstream vLLM nightly built at vllm-project/vllm commit
#   44d15cc43dd72c1ef9eca8e37ff08704897eb7b8 (committed 2026-12-14T05:55:19Z, image pushed 07:08:50Z),
# the first nightly AFTER the commit the author's patches are written against:
#   ebf0f0c00ceaff5d77d097b8aedd73dfe8d06c71 (2026-12-13T15:31:43Z; no Docker Hub tag exists for it).
# REST compare base...head on 2026-12-20: 19 commits ahead, 0 behind, 116 files changed, none of
# them a file patched below.
#
# Overlay = the author's two REQUIRED patches only:
#   0001  per-group offset for 4/8-bit compressed-tensors weights and embedding
#         (sha256 be332d3d94481c8f...) -- the INT4-vLLM layout is W = u * scale + corr
#   0002  Muse Glimmer: quantized token embedding + DFlash drafter over pipeline parallel
#         (sha256 9790696df8693f06...)
# NOT applied: 0003 (host-memory all-reduce; tensor parallel > 1 only) and 0004 (optional vision
# port of vLLM PR #75696).
#
# The two .diff files are downloaded, untrusted TEXT: applied with `patch`, nothing in them is
# executed. The build FAILS when a hunk does not apply, when a .rej/.orig file is left behind,
# when the reverse dry-run (the proof that every hunk is now present) does not succeed, or when
# a patched file no longer compiles.
#
# Build:  docker build -t vllm-openai-muse15-test:v1 D:/vllm/.tmp/muse_eval_20261220/image
ARG BASE=vllm/vllm-openai:nightly-44d15cc43dd72c1ef9eca8e37ff08704897eb7b8
FROM ${BASE}

LABEL org.opencontainers.image.title="vllm-openai-muse15-test" \
      org.opencontainers.image.description="TEST overlay: upstream nightly 44d15cc4 + Muse Glimmer patches 0001+0002. Not a production image." \
      myia.vllm.overlay.version="muse15-test-v1" \
      myia.vllm.overlay.base.tag="nightly-44d15cc43dd72c1ef9eca8e37ff08704897eb7b8" \
      myia.vllm.overlay.base.commit="44d15cc43dd72c1ef9eca8e37ff08704897eb7b8" \
      myia.vllm.overlay.patches.target.commit="ebf0f0c00ceaff5d77d097b8aedd73dfe8d06c71" \
      myia.vllm.overlay.patches="0001-wna16-per-group-offset.diff:sha256:be332d3d9448,0002-muse-glimmer-quantized-embedding-and-drafter-over-pp.diff:sha256:9790696df869"

COPY 0001-wna16-per-group-offset.diff \
     0002-muse-glimmer-quantized-embedding-and-drafter-over-pp.diff \
     /opt/muse-overlay/

# `patch` ships with dpkg-dev (build-essential) in this base; the apt branch is only a fallback.
# The diffs carry "a/vllm/..." / "b/vllm/..." headers: -p1 strips the prefix, so the parent
# directory is the site-packages directory that holds the vllm package.
RUN set -eux; \
    command -v patch >/dev/null 2>&1 || { apt-get update; apt-get install -y --no-install-recommends patch; rm -rf /var/lib/apt/lists/*; }; \
    pkg="$(python3 -c 'import importlib.util as u; print(u.find_spec("vllm").origin)')"; \
    sp="$(dirname "$(dirname "$pkg")")"; \
    echo "vllm package: $pkg"; \
    echo "site-packages: $sp"; \
    files="vllm/model_executor/layers/quantization/compressed_tensors/compressed_tensors.py \
vllm/model_executor/layers/quantization/compressed_tensors/schemes/compressed_tensors_wNa16.py \
vllm/model_executor/layers/quantization/compressed_tensors/compressed_tensors_embedding.py \
vllm/model_executor/models/muse_glimmer.py"; \
    for f in $files; do \
        test -f "$sp/$f"; \
        rm -f "$sp/$(dirname "$f")/__pycache__/$(basename "$f" .py)."*.pyc; \
    done; \
    for p in 0001-wna16-per-group-offset.diff 0002-muse-glimmer-quantized-embedding-and-drafter-over-pp.diff; do \
        echo "== $p: forward dry-run"; \
        patch -d "$sp" -p1 --forward --dry-run --no-backup-if-mismatch -i "/opt/muse-overlay/$p"; \
        echo "== $p: apply"; \
        patch -d "$sp" -p1 --forward --no-backup-if-mismatch -i "/opt/muse-overlay/$p"; \
        echo "== $p: reverse dry-run (every hunk must now be present)"; \
        patch -d "$sp" -p1 -R --dry-run -i "/opt/muse-overlay/$p"; \
    done; \
    if find "$sp/vllm" -name '*.rej' -o -name '*.orig' | grep -q .; then echo "ERROR: .rej/.orig left behind"; exit 1; fi; \
    for f in $files; do python3 -m py_compile "$sp/$f"; done; \
    echo "OVERLAY OK"
