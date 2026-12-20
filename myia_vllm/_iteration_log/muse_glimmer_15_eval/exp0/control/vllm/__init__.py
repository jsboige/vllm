# exp0 PYTHONPATH shim (NOT part of the in-house patch): lets a copy of
# vllm/v1/kv_offload under /work/exp0/work win over the installed package,
# while every other vllm module still comes from site-packages.
#
# `import vllm` resolves to this file (PYTHONPATH first). We extend __path__
# with the real package directory (so vllm.env_override, vllm.v1, ... resolve
# there) and then execute the real __init__.py in this module's namespace.
import os as _os

_REAL = "/usr/local/lib/python3.14/dist-packages/vllm"
_HERE = _os.path.dirname(_os.path.abspath(__file__))
__path__ = [_HERE, _REAL]

_REAL_INIT = _os.path.join(_REAL, "__init__.py")
with open(_REAL_INIT, encoding="utf-8") as _fh:
    _SRC = _fh.read()
exec(compile(_SRC, _REAL_INIT, "exec"), globals())

# The real __init__.py must not have narrowed __path__.
if _HERE not in __path__:
    __path__.insert(0, _HERE)
if _REAL not in __path__:
    __path__.append(_REAL)