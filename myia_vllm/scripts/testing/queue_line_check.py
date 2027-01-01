#!/usr/bin/env python
"""queue_line_check.py -- read the stage-0 refusals of nb_coder on queue lines BEFORE they are deposited.

The driver answers four refusals from the ref alone, before any worktree is cut and before any model is
called (`_launch_target_gap`, nb_coder_driver.py l.15760-15800): ``target-already-exists``,
``meta-from-not-found``, ``source-nb-absent``, and a correction whose target is absent. The scheduler's
``load_queue`` validates the SHAPE of a path, never its presence on the tree, so a wrong constant in a
feeding script is only learned at launch: on 2027-01-01 four lines deposited at 18:31:12Z with a kernel
donor that never existed on ``origin/main`` were refused one by one (31 s each, ``refused-target-unresolved``).

This script asks the same four questions on a clone that is read only (``git ls-tree``, no fetch), in the
driver's own order, and never refuses when git cannot answer -- as the driver does.

usage:
    python queue_line_check.py --queue <file.jsonl> [--repo D:/CoursIA] [--ref origin/main]
    python queue_line_check.py --line '<json object>' [--repo ...] [--ref ...]
    python queue_line_check.py --line '<json object>' --line '<json object>' ...

exit 0 : every line passes ; 1 : at least one refusal ; 2 : the instrument itself failed
         (unreadable file or line, harness loader unavailable when asked for).
The harness loader (shape of the line, as the scheduler reads it) runs when its directory is found and
``--no-loader`` is not given; it is imported by path and never edited.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")


def _norm(path) -> str:
    return str(path or "").replace("\\", "/")


def tree_has(repo, ref, path):
    """True / False when git answers on `<ref>` for the blob `path`, None when it cannot."""
    path = _norm(path)
    if not path:
        return None
    try:
        r = subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", ref, "--", path],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip() == path


def head(repo, ref):
    """The short sha of `ref`, or None."""
    try:
        r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=10", ref],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def line_refusals(item, has, ref="origin/main"):
    """The stage-0 refusals the driver would answer on `item`, in its order.

    `has(path)` is `tree_has` bound to a repository and a ref (True / False / None).
    """
    nb = _norm(item.get("notebook"))
    src = _norm(item.get("source_nb"))
    meta = _norm(item.get("meta_from"))
    creation = bool(src or item.get("from_spec"))
    out = []
    if not nb:
        return ["notebook-absent: the line names no target"]
    if creation and has(nb) is True:
        out.append(f"target-already-exists: {nb} is on {ref} and the line declares a creation "
                   "(a correction drops source_nb / from_spec, a creation names a target not yet there)")
    if creation and meta and has(meta) is False:
        out.append(f"meta-from-not-found: --meta-from {meta} is absent from {ref} "
                   "(the created notebook inherits its kernelspec and language_info)")
    if src and has(src) is False:
        out.append(f"source-nb-absent: --source-nb {src} is absent from {ref} "
                   "(a creation grain's twin must exist there)")
    if not creation and has(nb) is False:
        out.append(f"target-absent: {nb} is absent from {ref} and the line names no twin "
                   "(a correction names a notebook that exists there)")
    return out


def loader_items(lines, harness=DEFAULT_HARNESS):
    """The lines as the scheduler's `load_queue` reads them: (items, digest)."""
    path = Path(harness) / "nb_coder_scheduler.py"
    if not path.is_file():
        raise FileNotFoundError(f"harness loader not found: {path}")
    spec = importlib.util.spec_from_file_location("nb_coder_scheduler", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["nb_coder_scheduler"] = mod
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as tmp:
        q = Path(tmp) / "queue.jsonl"
        q.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
        return mod.load_queue(q)


def read_lines(args):
    lines = []
    for text in args.line or []:
        lines.append(text if text.endswith("\n") else text + "\n")
    for q in args.queue or []:
        lines.extend(l for l in Path(q).read_text(encoding="utf-8-sig").splitlines() if l.strip())
    return [l.strip() for l in lines if l.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--queue", nargs="*", help="queue file(s) (.jsonl), one JSON object per line")
    ap.add_argument("--line", action="append", help="one queue line as a JSON object (repeatable)")
    ap.add_argument("--repo", default="D:/CoursIA", help="a clone carrying the ref (read only, no fetch)")
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--no-loader", action="store_true", help="skip the scheduler's own reading of the line")
    args = ap.parse_args(argv)
    try:
        lines = read_lines(args)
        items = []
        for n, l in enumerate(lines, 1):
            try:
                items.append(json.loads(l))
            except json.JSONDecodeError as e:
                print(f"REFUS line {n}: not JSON ({e.msg})")
                return 2
        if not lines:
            print("no line to read")
            return 2
        if not args.no_loader:
            loaded, digest = loader_items([l if l.endswith("\n") else l + "\n" for l in lines])
            print(f"scheduler loader: {len(loaded)}/{len(lines)} line(s) accepted, sha256={digest[:12]}")
    except Exception as e:  # noqa: BLE001 -- the instrument failed, say it and stop
        print(f"INSTRUMENT: {type(e).__name__}: {e}")
        return 2
    sha = head(args.repo, args.ref)
    print(f"tree: {args.repo} {args.ref} = {sha or 'UNREADABLE (nothing will be refused)'}")

    def has(path):
        return tree_has(args.repo, args.ref, path)

    refused = 0
    for n, it in enumerate(items, 1):
        rs = line_refusals(it, has, args.ref)
        name = _norm(it.get("notebook")).rsplit("/", 1)[-1] or "?"
        if rs:
            refused += 1
            for r in rs:
                print(f"REFUS #{it.get('issue')} {name}: {r}")
        else:
            print(f"OK    #{it.get('issue')} {name}")
    print(f"{len(items) - refused}/{len(items)} line(s) pass, {refused} refusal(s)")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
