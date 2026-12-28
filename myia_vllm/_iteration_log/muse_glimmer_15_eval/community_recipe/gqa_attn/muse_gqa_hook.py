"""[gqa_attn] Hooks patches/gqa_attn/muse_gqa_attn.py into vLLM's FlashAttention backend. Loaded at interpreter
start by muse_gqa.pth (site-packages); stdlib only and a no-op unless MUSE_GQA_ATTN=1. When
vllm.v1.attention.backends.flash_attn is imported, the module is executed unchanged and then
muse_gqa_attn.install(module) wraps FlashAttentionImpl.forward."""
import os
import sys

if os.environ.get("MUSE_GQA_ATTN", "0") == "1":
    import importlib.abc
    import importlib.util

    _TARGET = "vllm.v1.attention.backends.flash_attn"

    class _MuseGqaFinder(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path, target=None):
            if name != _TARGET:
                return None
            sys.meta_path.remove(self)  # one-shot; the regular finders locate the module
            spec = importlib.util.find_spec(name)
            if spec is None or spec.loader is None:
                return spec
            exec_orig = spec.loader.exec_module

            def exec_module(module):
                exec_orig(module)
                import muse_gqa_attn

                muse_gqa_attn.install(module)

            spec.loader.exec_module = exec_module
            return spec

    sys.meta_path.insert(0, _MuseGqaFinder())
