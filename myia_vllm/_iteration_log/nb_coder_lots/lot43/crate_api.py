"""lot43_crate.py -- inspect the myia_nb crate: modules, nprandom API, any MT19937 / PyRandom."""
import io, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
CLONE = "D:/Production/nbcoder/coursia-tapis"


def git(*args):
    return subprocess.run(["git", "-C", CLONE] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


files = git("ls-tree", "-r", "--name-only", "origin/main", "MyIA.AI.Notebooks/Config/rust/myia_nb").splitlines()
print("files in myia_nb:", len(files))
for f in files:
    print("  ", f)
print("=" * 70)
for f in files:
    if f.endswith(".rs"):
        body = git("cat-file", "blob", "origin/main:" + f)
        if any(k in body for k in ("nprandom", "PyRandom", "mt19937", "MT19937", "default_rng", "SeedSequence", "pcg64", "PCG64")):
            print("---- %s (%d chars)" % (f, len(body)))
            for i, l in enumerate(body.splitlines(), 1):
                if any(k in l for k in ("pub fn", "pub struct", "pub mod", "pub use", "pub enum", "mt19937", "MT19937", "PyRandom", "default_rng", "SeedSequence")):
                    print("  %4d %s" % (i, l[:160]))
