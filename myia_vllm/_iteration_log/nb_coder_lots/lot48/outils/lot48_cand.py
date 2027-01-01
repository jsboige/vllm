"""Admissibilite d'une candidate : jumeau C# present, jumeau Rust absent a origin/main.

Usage : lot48_cand.py <grain> [<grain> ...]
Source : le clone read-only D:/Production/nbcoder/coursia-tapis (jamais checkout).
"""
import json
import subprocess
import sys
from pathlib import Path

TAPIS = "D:/Production/nbcoder/coursia-tapis"
sys.stdout.reconfigure(encoding="utf-8")


def git(*args):
    r = subprocess.run(["git", "-C", TAPIS, *args], capture_output=True, encoding="utf-8", errors="replace")
    return r.stdout.strip(), r.returncode


out, rc = git("rev-parse", "origin/main")
print("origin/main =", out, "rc", rc)
head = out

trees = {}
for grain in sys.argv[1:]:
    src = None
    for line in git("ls-tree", "-r", "--name-only", head)[0].splitlines():
        if line.endswith(f"/{grain}-Python.ipynb"):
            src = line
            break
    if not src:
        print(f"{grain}: SOURCE INTROUVABLE")
        continue
    base = src[: -len("-Python.ipynb")]
    cs = base + "-CSharp.ipynb"
    rs = base + "-Rust.ipynb"
    for label, p in (("CSharp", cs), ("Rust", rs)):
        rc = subprocess.run(["git", "-C", TAPIS, "cat-file", "-e", f"{head}:{p}"],
                            capture_output=True).returncode
        print(f"{grain:<45} {label:<7} {'PRESENT' if rc == 0 else 'absent '}  {p}")
    print(f"{grain:<45} source     {src}")
