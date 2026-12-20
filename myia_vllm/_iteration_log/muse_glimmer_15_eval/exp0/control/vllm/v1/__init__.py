# exp0 PYTHONPATH shim (NOT part of the in-house patch). The real
# vllm/v1/__init__.py is empty; this one only extends __path__ so that
# vllm.v1.kv_offload (present next to this file) is the shadow copy while
# every other vllm.v1.* module still resolves in site-packages.
import os as _os

_REAL = "/usr/local/lib/python3.14/dist-packages/vllm/v1"
_HERE = _os.path.dirname(_os.path.abspath(__file__))
__path__ = [_HERE, _REAL]