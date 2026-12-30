"""Runs po-2025's frozen 91-item bench (mech_bench_v3b_20261203.py) unmodified.

The bench directory is given as argv[1] (isolated mode: its path is added by hand)
and the module's sha256 is checked against the frozen fingerprint before it runs.
Every other argument is passed to the bench. No profile is added: use one of the
bench's own profiles with --served-name.
"""
import hashlib
import importlib.util
import sys
from pathlib import Path

FROZEN = '5f165ea4f5f06df3e04d6403aac8a4d80c8bd86684047448791e4132de5bdc1c'

bench_dir = Path(sys.argv[1]).resolve()
bench_file = bench_dir / 'mech_bench_v3b_20261203.py'
digest = hashlib.sha256(bench_file.read_bytes()).hexdigest()
if digest != FROZEN:
    raise SystemExit('bench fingerprint mismatch: ' + digest)
sys.argv = [str(bench_file)] + sys.argv[2:]
sys.path.insert(0, str(bench_dir))
spec = importlib.util.spec_from_file_location('mech_bench', bench_file)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
sys.exit(module.main())
