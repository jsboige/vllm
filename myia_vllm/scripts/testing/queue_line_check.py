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

A second gate stands before them, in the feeder: with ``--lot-body <file>`` (the body of the LOT issue as the
feeder will read it) the script also plays ``nb_coder_leaf_check.py`` of the pinned harness, imported by path,
on that body -- see ``feeder_refusals``.

usage:
    python queue_line_check.py --queue <file.jsonl> [--repo D:/CoursIA] [--ref origin/main]
    python queue_line_check.py --line '<json object>' [--repo ...] [--ref ...]
    python queue_line_check.py --line '<json object>' --line '<json object>' ...
    python queue_line_check.py --queue <file.jsonl> --lot-body <lot issue body.md>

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


def feeder_refusals(body, has, item, harness=DEFAULT_HARNESS):
    """The feeder's pre-feed DROP reasons, read on the BODY of the line's lot issue.

    Measured 2027-01-02 06:30:49Z: a line the scheduler's loader accepts is still dropped by the
    feeder when the body of its lot issue names no port path (``no-target``). The feeder reads
    the target in the body -- its first « Cible » line that carries one, else its first port
    path -- and the source beside it; never in the spec comments, never in the line. So a lot
    whose grains live in comments only cannot be fed from, whatever the line says.

    The verdict is the harness's own (``nb_coder_leaf_check.py``, imported by path, never
    edited). Three of its six reasons are read here, from the ref: ``no-target``,
    ``target-on-main``, ``source-absent``. The other three (``closed``, ``delivered``,
    ``held-by-another-lane``) are live facts of the thread: not read offline, and the feeder
    still answers them. Nothing is refused when git cannot answer.

    The feeder judges a LOT by the first target of its body: when that is not this line's
    notebook, the line passes or drops on that other one. Said as a ``NOTE``, not refused.
    """
    path = Path(harness) / "nb_coder_leaf_check.py"
    if not path.is_file():
        raise FileNotFoundError(f"harness leaf check not found: {path}")
    spec = importlib.util.spec_from_file_location("nb_coder_leaf_check", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["nb_coder_leaf_check"] = mod
    spec.loader.exec_module(mod)
    target = mod.target_path(body)
    source = mod.source_path(body, target)
    twin = mod.csharp_twin(target)
    v = {"issue": item.get("issue"), "state": "open", "delivered_marker": False, "held_by": None,
         "target": target,
         "rust_on_main": has(target) if target else None,
         "source_on_main": has(source) if source else None,
         "csharp_on_main": has(twin) if twin else None}
    v["target_on_main"] = mod.target_on_main(v)
    reason = mod.reject_reason(v, item)
    out = []
    if reason == "no-target":
        out.append("feeder-no-target: the lot issue body names no port path -- the feeder reads the target "
                   "in the BODY (a « Cible : `…-Rust.ipynb` » line, else the first port path), not in the "
                   "spec comments nor in the line: the line is dropped, whatever the loader says. Republish "
                   "the spec in an open lot whose body declares this notebook")
    elif reason == "target-on-main":
        out.append(f"feeder-target-on-main: the lot body declares {target}, which is on the ref")
    elif reason == "source-absent":
        out.append(f"feeder-source-absent: the lot body declares the source {source}, absent from the ref")
    elif reason:
        out.append(f"feeder-{reason}: {reason}")
    if target and _norm(target) != _norm(item.get("notebook")):
        out.append(f"NOTE feeder-gate-on-another-target: the lot body's first target is {target}, not this "
                   "line's notebook -- the feeder passes or drops this line on that one")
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
    ap.add_argument("--lot-body", help="a file holding the LOT issue body as the feeder will read it: "
                    "adds the feeder's own admission reading (offline reasons)")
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
        lot_body = None
        if args.lot_body:
            lot_body = Path(args.lot_body).read_text(encoding="utf-8-sig")
            if not (DEFAULT_HARNESS / "nb_coder_leaf_check.py").is_file():
                raise FileNotFoundError(f"harness leaf check not found under {DEFAULT_HARNESS}")
            print(f"feeder: lot body {args.lot_body} read with the harness's own leaf check -- read here: "
                  "no-target, target-on-main, source-absent ; live only, not read: closed, delivered, "
                  "held-by-another-lane")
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
        if lot_body is not None:
            rs += feeder_refusals(lot_body, has, it)
        name = _norm(it.get("notebook")).rsplit("/", 1)[-1] or "?"
        notes = [r for r in rs if r.startswith("NOTE ")]
        rs = [r for r in rs if not r.startswith("NOTE ")]
        if rs:
            refused += 1
            for r in rs:
                print(f"REFUS #{it.get('issue')} {name}: {r}")
        else:
            print(f"OK    #{it.get('issue')} {name}")
        for r in notes:
            print(f"      #{it.get('issue')} {name}: {r[5:]}")
    print(f"{len(items) - refused}/{len(items)} line(s) pass, {refused} refusal(s)")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
