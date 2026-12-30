"""Runs the versioned bench v3c (mech_bench_v3c_20261203.py) unmodified.

v3c is the frozen v3b plus one line (1323: the per-item print reads
`rec.get('seconds')`), as versioned by its owner in myia_vllm/scripts/testing/bench.
The bench directory is given as argv[1] (isolated mode: its path is added by hand)
and the module's sha256 is checked against the versioned fingerprint before it runs.
Every other argument is passed to the bench. No profile is added: use one of the
bench's own profiles with --served-name.
"""
import hashlib
import importlib.util
import sys
from pathlib import Path

FROZEN = '21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162'

bench_dir = Path(sys.argv[1]).resolve()
bench_file = bench_dir / 'mech_bench_v3c_20261203.py'
digest = hashlib.sha256(bench_file.read_bytes()).hexdigest()
if digest != FROZEN:
    raise SystemExit('bench fingerprint mismatch: ' + digest)
sys.argv = [str(bench_file)] + sys.argv[2:]
sys.path.insert(0, str(bench_dir))
spec = importlib.util.spec_from_file_location('mech_bench', bench_file)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
sys.exit(module.main())
