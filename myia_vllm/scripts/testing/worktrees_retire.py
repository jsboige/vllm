#!/usr/bin/env python
"""Proof and removal of stale worktrees (measured 2027-01-02: 54 retired, 37.70 GiB freed, disk gate green again).

usage:
  worktrees_retire.py audit  <repo> <out.jsonl> [--keep-prefix P]... [--skip-regex RE] [--pr-heads <json>]
  worktrees_retire.py remove <candidates.json> <repo> <journal.out> [--keep-prefix P]... [--pr-heads <json>]
                             [--allow-dirty "<p1;p2>" --preserve-dir <dir>] [--allow-ignored "<p1;p2>"]
                             [--bundle-dir <dir>] [--allow-kept "<p1;p2>"] [--dry]

Proof per worktree, written to the journal BEFORE the gesture:
  - directory exists;
  - `git status --porcelain --ignored=matching` -> no modified/untracked entry (dirty),
    ignored entries limited to regenerable caches (ALLOWED_IGNORED below);
  - no junction / reparse point inside (scandir, no file opened);
  - HEAD contained in at least one remote branch;
  - no open PR on its branch (when --pr-heads <branch -> {"number": N}> is given).
Gesture: `git -C <repo> worktree remove <path>` (no --force), then `git worktree prune`.
Nothing is deleted outside the worktree directory; the branch and its commits stay on origin.

Never: `--force`; a dirty tree (unless copied under --preserve-dir and named in --allow-dirty); a tree
holding a junction; a tree whose head is on no remote branch (unless a verified bundle of its commits is
written under --bundle-dir first: measured 2027-01-02, cycle 21); a tree with an open PR; a worktree of the
harness (--harness-root) or under a --keep-prefix (unless named in --allow-kept: the operator then proves
by the belt's own state that no grain uses it). Free space is measured on the drive of <repo>, before and after.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
REPARSE = 0x400
ALLOWED_IGNORED = ("__pycache__", ".ipynb_checkpoints", ".pytest_cache", ".mypy_cache",
                   ".ruff_cache", ".cache", "node_modules", ".DS_Store")
DEFAULT_HARNESS_ROOT = "D:/vllm/.tmp/nbcoder/"


def norm(path: str) -> str:
    return path.replace("\\", "/")


def git(repo: str, *args: str, timeout: int = 900) -> tuple[int, str]:
    proc = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)
    return proc.returncode, proc.stdout + proc.stderr


def junctions(path: str, limit: int = 40) -> list[str]:
    """Reparse points (junctions, symlinks) under path -- no file is opened."""
    found: list[str] = []
    stack = [path]
    while stack and len(found) < limit:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError as exc:
            found.append(f"{current} (unreadable: {exc.strerror})")
            continue
        for entry in entries:
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            if getattr(st, "st_file_attributes", 0) & REPARSE:
                found.append(os.path.join(current, entry.name))
                continue
            if entry.is_dir(follow_symlinks=False):
                stack.append(entry.path)
    return found


def harmless(ignored: list[str]) -> tuple[bool, list[str]]:
    """True when every ignored entry is a regenerable cache."""
    bad = []
    for entry in ignored:
        parts = entry.replace("\\", "/").split("/")
        if any(p in ALLOWED_IGNORED or p.endswith(".pyc") or p.endswith(".ipynb_checkpoints") for p in parts):
            continue
        bad.append(entry)
    return (not bad), bad


def make_bundle(repo: str, head: str, bundle_dir: str, name: str, basis: str = "origin/main") -> dict:
    """Verified bundle of the commits of <head> absent from <basis>, with its sha256 -- the preservation
    proof of a head that is on no remote branch. Written before any gesture.
    A bundle takes named refs only (a raw sha gives "Refusing to create empty bundle", git 2.50):
    the head gets a private ref for the time of the write, removed afterwards."""
    os.makedirs(bundle_dir, exist_ok=True)
    path = os.path.join(bundle_dir, f"{name}-{head[:12]}-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.bundle")
    ref = f"refs/vllm-lane/bundle/{name}-{head[:12]}"
    rc, out = git(repo, "update-ref", ref, head)
    if rc != 0:
        return {"path": norm(path), "error": "update-ref: " + out.strip()[:300]}
    try:
        rc, out = git(repo, "bundle", "create", path, f"{basis}..{ref}")
        if rc != 0:
            return {"path": norm(path), "error": "create: " + out.strip()[:300]}
        rc, out = git(repo, "bundle", "verify", path)
        if rc != 0:
            return {"path": norm(path), "error": "verify: " + out.strip()[:300]}
        rc, out = git(repo, "bundle", "list-heads", path)
        if rc != 0 or head not in out:
            return {"path": norm(path), "error": "list-heads: head absent"}
    finally:
        git(repo, "update-ref", "-d", ref)
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"path": norm(path), "bytes": os.path.getsize(path), "sha256": digest.hexdigest(),
            "range": f"{basis}..{head}"}


def read_worktrees(repo: str) -> list[dict]:
    rc, out = git(repo, "worktree", "list", "--porcelain")
    rows, cur = [], {}
    for line in out.splitlines():
        if line.startswith("worktree "):
            if cur:
                rows.append(cur)
            cur = {"path": line[9:].strip()}
        elif line.startswith("HEAD "):
            cur["head"] = line[5:].strip()
        elif line.startswith("branch "):
            cur["branch"] = line[7:].strip().replace("refs/heads/", "")
        elif line.startswith("detached"):
            cur["branch"] = "(detached)"
        elif line.strip() == "prunable":
            cur["prunable"] = True
    if cur:
        rows.append(cur)
    return rows


def read_state(path: str) -> tuple[list[str], list[str], tuple[bool, list[str]], list[str]]:
    """(dirty lines, ignored entries, ignored harmless?, junctions) of one worktree."""
    rc, st = git(path, "status", "--porcelain", "--ignored=matching", "--untracked-files=normal")
    lines = [l for l in st.splitlines() if l.strip()]
    dirty = [l for l in lines if not l.startswith("!!")]
    ignored = [l[3:] for l in lines if l.startswith("!!")]
    return dirty, ignored, harmless(ignored), junctions(path)


def audit(repo: str, out_path: str, skip_re: str | None, pr_heads: dict | None, keep_prefixes: tuple[str, ...]) -> int:
    rows = read_worktrees(repo)
    main = os.path.normcase(os.path.abspath(repo))
    contains: dict[str, list[str]] = {}
    t0 = time.time()
    with open(out_path, "w", encoding="utf-8") as fh:
        for row in rows:
            path = row.get("path", "")
            if os.path.normcase(os.path.abspath(path)) == main:
                continue
            row["exists"] = os.path.isdir(path)
            if not row["exists"]:
                row["verdict"] = "ABSENT"
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                print(f"ABSENT                {path}")
                continue
            if skip_re and skip_re in norm(path):
                row["verdict"] = "IGNORE"
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                continue
            dirty, ignored, (ok_ign, bad_ign), jl = read_state(path)
            row["dirty"] = len(dirty)
            row["ignored_count"] = len(ignored)
            row["ignored_unexpected"] = bad_ign[:20]
            row["dirty_lines"] = dirty[:10]
            head = row.get("head", "")
            if head and head not in contains:
                _, br = git(repo, "branch", "-r", "--contains", head)
                contains[head] = [b.strip() for b in br.splitlines() if b.strip()]
            row["remote_contains"] = contains.get(head, [])
            row["on_origin_main"] = "origin/main" in row["remote_contains"]
            row["junctions"] = jl[:20]
            row["junction_count"] = len(jl)
            rc, cnt = git(path, "ls-files", "-t")
            present = sum(1 for l in cnt.splitlines() if not l.startswith("S "))
            row["files_present"] = present
            row["full_checkout"] = present > 20000
            pr = (pr_heads or {}).get(row.get("branch") or "")
            row["open_pr"] = pr["number"] if pr else None
            if row["dirty"] or jl or not row["remote_contains"]:
                row["verdict"] = "REFUSER"
            elif row["open_pr"] is not None:
                row["verdict"] = "PR-OUVERTE"
            elif not ok_ign:
                row["verdict"] = "IGNORE-INTERNE"
            elif norm(path).startswith(keep_prefixes):
                row["verdict"] = "GARDER"
            elif row["on_origin_main"]:
                row["verdict"] = "CANDIDAT-SUR-MAIN"
            else:
                row["verdict"] = "CANDIDAT-HORS-MAIN"
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{row['verdict']:20s} {row['files_present']:6d} f  dirty={row['dirty']:<3d} "
                  f"ign={row['ignored_count']:<3d} jonct={row['junction_count']:<2d} "
                  f"{(row.get('branch') or '')[:40]:40s} {path}")
        print(f"audit done in {time.time() - t0:.0f} s -> {out_path}")
    return 0


def remove(candidates_path: str, repo: str, journal_path: str, pr_heads: dict | None, a) -> int:
    cands = json.load(open(candidates_path, encoding="utf-8"))
    keep_prefixes = tuple(norm(p) for p in a.keep_prefix) + (norm(a.harness_root),)
    allow_dirty = set(filter(None, (a.allow_dirty or "").replace("\\", "/").split(";")))
    allow_ignored = set(filter(None, (a.allow_ignored or "").replace("\\", "/").split(";")))
    allow_kept = set(filter(None, (a.allow_kept or "").replace("\\", "/").split(";")))
    if (allow_dirty or allow_ignored) and not a.preserve_dir:
        print("REFUSED: --allow-dirty / --allow-ignored need --preserve-dir (copies made beforehand)")
        return 2
    journal = open(journal_path, "a", encoding="utf-8")
    drive = os.path.splitdrive(os.path.abspath(repo))[0] or os.sep
    before = shutil.disk_usage(drive + os.sep if drive.endswith(":") else drive).free
    removed = 0
    refused = 0
    for c in cands:
        path = c["path"]
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        entry = {"stamp": stamp, "path": path, "branch": c.get("branch"), "head": c.get("head")}
        if not os.path.isdir(path):
            entry["verdict"] = "ABSENT"
            journal.write(json.dumps(entry, ensure_ascii=False) + "\n")
            journal.flush()
            continue
        dirty, ignored, (ok_ign, bad_ign), jl = read_state(path)
        head = c.get("head") or ""
        _, br = git(repo, "branch", "-r", "--contains", head)
        remotes = [b.strip() for b in br.splitlines() if b.strip()]
        pr = (pr_heads or {}).get(c.get("branch") or "")
        entry.update({"dirty": dirty[:10], "ignored": ignored[:10], "ignored_unexpected": bad_ign,
                      "junctions": jl, "remotes": remotes, "open_pr": pr["number"] if pr else None})
        if c.get("note"):
            entry["note"] = c["note"]
        n = norm(path)
        if n in allow_dirty or n in allow_ignored:
            entry["preserved"] = norm(a.preserve_dir) + "/" + n.rstrip("/").split("/")[-1]
        if n in allow_kept:
            entry["operator_allowed"] = "keep-prefix ou harnais"
        blocked = []
        if dirty and n not in allow_dirty:
            blocked.append("modifications ou fichiers non suivis")
        if not ok_ign and n not in allow_ignored:
            blocked.append(f"fichiers ignores non regenerables : {bad_ign[:5]}")
        if jl:
            blocked.append("jonctions ou liens a l'interieur")
        if not remotes:
            if a.bundle_dir:
                entry["bundle"] = make_bundle(repo, head, a.bundle_dir, n.rstrip("/").split("/")[-1])
                if "error" in entry["bundle"]:
                    blocked.append("tete absente des branches distantes ; paquet echoue : " + entry["bundle"]["error"])
            else:
                blocked.append("tete absente des branches distantes")
        if pr is not None:
            blocked.append(f"PR ouverte #{pr['number']}")
        if n.startswith(keep_prefixes) and n not in allow_kept:
            blocked.append("worktree garde (keep-prefix ou harnais)")
        if blocked:
            refused += 1
            entry["verdict"] = "REFUSE : " + " ; ".join(blocked)
            journal.write(json.dumps(entry, ensure_ascii=False) + "\n")
            journal.flush()
            print(f"REFUSED {path} : {entry['verdict']}")
            continue
        entry["verdict"] = "preuve ecrite ; retrait"
        journal.write(json.dumps(entry, ensure_ascii=False) + "\n")
        journal.flush()
        if a.dry:
            entry["verdict"] = "dry : preuve ecrite, retrait non execute"
            journal.write(json.dumps(entry, ensure_ascii=False) + "\n")
            journal.flush()
            print(f"DRY {path} (proof written)")
            continue
        rc, msg = git(repo, "worktree", "remove", path)
        if rc != 0:
            refused += 1
            entry["verdict"] = "git worktree remove a refuse : " + msg.strip()[:200]
            journal.write(json.dumps(entry, ensure_ascii=False) + "\n")
            journal.flush()
            print(f"REFUSED BY GIT {path} : {msg.strip()[:160]}")
            continue
        gone = not os.path.exists(path)
        removed += 1
        entry["verdict"] = f"retire (disparition mesuree : {gone})"
        entry["gone"] = gone
        entry["files_present_before"] = c.get("files_present")
        journal.write(json.dumps(entry, ensure_ascii=False) + "\n")
        journal.flush()
        print(f"REMOVED {path} (gone={gone})")
    git(repo, "worktree", "prune")
    after = shutil.disk_usage(drive + os.sep if drive.endswith(":") else drive).free
    g = 1073741824
    print(f"removed : {removed} ; refused : {refused} ; free on {drive} before {before / g:.2f} GiB, "
          f"after {after / g:.2f} GiB ; freed {(after - before) / g:.2f} GiB")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description="Proof and removal of stale worktrees (never --force).")
    ap.add_argument("mode", choices=("audit", "remove"))
    ap.add_argument("args", nargs="+", help="audit: <repo> <out.jsonl> ; remove: <candidates.json> <repo> <journal.out>")
    ap.add_argument("--keep-prefix", action="append", default=[], help="worktree path prefix to keep (repeatable)")
    ap.add_argument("--harness-root", default=DEFAULT_HARNESS_ROOT, help="worktrees of the harness are never removed")
    ap.add_argument("--skip-regex", help="audit: substring of paths to skip")
    ap.add_argument("--pr-heads", help='JSON {branch: {"number": N}} of open PR heads')
    ap.add_argument("--allow-dirty", help='remove: ";"-separated worktrees whose dirty files were preserved')
    ap.add_argument("--allow-ignored", help='remove: ";"-separated worktrees whose ignored files were preserved')
    ap.add_argument("--preserve-dir", help="remove: directory holding the copies made beforehand")
    ap.add_argument("--bundle-dir", help="remove: a head on no remote branch gets a verified bundle of its commits here first")
    ap.add_argument("--allow-kept", help='remove: ";"-separated guarded worktrees (keep-prefix, harness root) the operator declares stale')
    ap.add_argument("--dry", action="store_true", help="remove: write the proof, do not remove")
    a = ap.parse_args(argv)
    pr_heads = None
    if a.pr_heads:
        pr_heads = json.load(open(a.pr_heads, encoding="utf-8"))
    if a.mode == "audit":
        if len(a.args) != 2:
            ap.error("audit takes <repo> <out.jsonl>")
        return audit(a.args[0], a.args[1], a.skip_regex, pr_heads, tuple(norm(p) for p in a.keep_prefix))
    if len(a.args) != 3:
        ap.error("remove takes <candidates.json> <repo> <journal.out>")
    return remove(a.args[0], a.args[1], a.args[2], pr_heads, a)


if __name__ == "__main__":
    raise SystemExit(main())
