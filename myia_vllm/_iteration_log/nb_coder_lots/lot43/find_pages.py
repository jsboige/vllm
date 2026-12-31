"""lot43_find.py -- locate the GameTheory-15g / 16e pages on origin/main (read-only clone) and measure them."""
import io, json, subprocess, sys, re
sys.stdout.reconfigure(encoding="utf-8")
CLONE = "D:/Production/nbcoder/coursia-tapis"


def git(*args):
    return subprocess.run(["git", "-C", CLONE] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


out = git("ls-tree", "-r", "--name-only", "origin/main")
names = [n for n in out.splitlines() if "GameTheory-15g" in n or "GameTheory-16e" in n]
for n in names:
    print(n)
print("---- neighbours (same folder) ----")
folders = sorted({n.rsplit("/", 1)[0] for n in names})
for f in folders:
    print("##", f)
    for n in out.splitlines():
        if n.startswith(f + "/"):
            print("   ", n.rsplit("/", 1)[1])
