"""Turns the ledger into test files, one per module, ready for a pull request.

Only `ok` records of functions that are unchanged in the frozen copy are used; when
a function was treated several times, the best kill rate wins. Every file is then run again as a whole,
in the sandbox, on the frozen copy: a test that only passed alone is removed.

    python assemble.py --ledger L.jsonl --copy .tmp/mini_tests/REPO-SHA --repo . [--out-dir DIR]
"""

import argparse
import collections
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import blocks  # noqa: E402
import targets as target_list  # noqa: E402

IMAGE = "mini-tests-sandbox:v1"

HEADER = '''"""Unit tests of `{path}`, written by a local model, kept by execution.

A test is here because it passes on the code of commit {sha} and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

{imports}

SOURCE = (Path(__file__).resolve().parent / "{relative}").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("{module}", SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load()
'''


def unchanged(copy):
    """Tells whether the function of a record still reads the same in the frozen copy."""
    def check(row):
        try:
            source = target_list.read_source(copy, row["path"])
            return row.get("fingerprint") == target_list.fingerprint(source, row["function"])
        except (OSError, SyntaxError, IndexError):
            return False
    return check


def best_records(rows, keep=lambda row: True):
    """(path, function) -> the `ok` record with the best kill rate."""
    best = {}
    for row in rows:
        if row.get("status") != "ok" or not keep(row):
            continue
        key = row["path"], row["function"]
        if key not in best or row["kill_rate"] > best[key]["kill_rate"]:
            best[key] = row
    return best


def render(path, records, relative, dropped=(), sha=""):
    """The text of one test file; `dropped`: test names left out; `sha`: commit of the replay."""
    imports = {"import importlib.util", "import sys", "from pathlib import Path"}
    sections, used = [], {}

    def free(name, code):
        """`name`, or a variant when the file already uses it for something else."""
        fresh = name
        while used.get(fresh, code) != code or (fresh in used and name.startswith("test")):
            fresh += "_bis"
        used[fresh] = code
        return fresh

    for record in sorted(records, key=lambda r: r["function"]):
        kept = {n: c for n, c in record["tests"].items() if n not in dropped}
        helpers = record.get("helpers") or {}
        nodes = {n: blocks.ast.parse(c).body[0] for n, c in helpers.items()}
        wanted = set()
        for code in kept.values():
            wanted |= blocks.closure(blocks.ast.parse(code).body[0], nodes)
        wanted |= {n for n, c in helpers.items() if "autouse" in c}
        known = set(used)
        mapping = {n: free(n, helpers[n]) for n in helpers if n in wanted}
        fresh_helpers = {mapping[n]: blocks.rename(helpers[n], mapping) for n in mapping if mapping[n] not in known}
        parts = blocks.ordered(fresh_helpers) if kept else []
        for name, code in kept.items():
            names = {**mapping, name: free(name, code)}
            parts.append(blocks.rename(code, names).strip("\n"))
        if parts:
            imports.update(record["imports"])
            title = "# %s: %d of %d modified versions detected" % (
                record["function"], record["killed"], record["mutants"])
            sections.append(title + "\n" + "\n\n\n".join(parts))
    body = "\n\n\n".join(sections)
    # An import that no test uses would only be noise in the review.
    lines = []
    for item in sorted(imports, key=lambda i: (i.startswith("from"), i)):
        bound = [w.split(" as ")[-1].strip().split(".")[0] for w in item.split("import ", 1)[1].split(",")]
        if item in {"import importlib.util", "import sys", "from pathlib import Path"} or any(
            re.search(r"\b%s\b" % re.escape(b), body) for b in bound
        ):
            lines.append(item)
    header = HEADER.format(
        path=path, sha=(sha or records[0]["sha"])[:10], relative=relative, imports="\n".join(lines),
        module="gen_" + re.sub(r"\W", "_", Path(path).stem),
    )
    return header + "\n\n" + body + "\n" if sections else ""


def destination(path, out_dir):
    """Path of the test file, relative to the repository."""
    name = "test_gen_%s.py" % re.sub(r"\W", "_", Path(path).stem)
    if out_dir:
        return "%s/%s" % (out_dir.strip("/"), "test_gen_%s.py" % re.sub(r"\W+", "_", path[:-3]))
    return (Path(path).parent / name).as_posix()


def replay(copy, files):
    """Run the files over the frozen copy in the sandbox; set of (file, test) that fail."""
    with tempfile.TemporaryDirectory() as staging:
        mounts = []
        for i, (name, text) in enumerate(files.items()):
            local = Path(staging) / ("%d.py" % i)
            local.write_text(text, encoding="utf-8", newline="\n")
            mounts += ["%s:/overlay/%d.py:ro" % (local, i)]
        script = "cp -r /repo /tmp/w && cd /tmp/w && " + " && ".join(
            "mkdir -p '%s' && cp /overlay/%d.py '%s'" % (os.path.dirname(n) or ".", i, n)
            for i, n in enumerate(files)
        ) + " && python -m pytest -q -p no:cacheprovider --import-mode=importlib --rootdir=. -c /dev/null -rfE --tb=line " + " ".join(
            "'%s'" % n for n in files)
        command = ["docker", "run", "--rm", "--network", "none", "--tmpfs", "/tmp:rw,exec,size=1g",
                   "--memory", "2g", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                   "-e", "HOME=/tmp", "-v", "%s:/repo:ro" % Path(copy).resolve()]
        for mount in mounts:
            command += ["-v", mount]
        done = subprocess.run(command + [IMAGE, "sh", "-c", script], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=False)
    failed = {(f, t.split("[")[0]) for f, t in re.findall(r"^FAILED (\S+?)::(\S+)", done.stdout, flags=re.M)}
    errors = re.findall(r"^ERROR (\S+)", done.stdout, flags=re.M)
    summary = done.stdout.strip().splitlines()[-1] if done.stdout.strip() else done.stderr[-400:]
    return failed, errors, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ledger", required=True, nargs="+")
    parser.add_argument("--copy", required=True, help="frozen copy made by driver.py")
    parser.add_argument("--repo", required=True, help="checkout that receives the files")
    parser.add_argument("--out-dir", help="one directory for all the files (default: next to each module)")
    parser.add_argument("--only", help="regular expression on the module path")
    args = parser.parse_args(argv)

    sha = (Path(args.copy) / ".frozen").read_text("utf-8").strip()
    rows = [json.loads(line) for ledger in args.ledger
            for line in Path(ledger).read_text("utf-8").splitlines() if line.strip()]
    modules = collections.defaultdict(list)
    for (path, _), record in best_records(rows, unchanged(args.copy)).items():
        if not args.only or re.search(args.only, path):
            modules[path].append(record)

    def build(dropped):
        files = {}
        for path, records in sorted(modules.items()):
            target = destination(path, args.out_dir)
            relative = os.path.relpath(path, os.path.dirname(target) or ".").replace("\\", "/")
            text = render(path, records, relative, {t for f, t in dropped if f == target}, sha)
            if text:
                files[target] = text
        return files

    files = build(set())
    if not files:
        print("nothing to deliver")
        return 1
    failed, errors, summary = replay(args.copy, files)
    print("replay 1: %s" % summary)
    if failed:
        files = build(failed)
        again, errors, summary = replay(args.copy, files)
        print("dropped %d test(s) that fail in the assembled file: %s" % (len(failed), sorted(failed)))
        print("replay 2: %s" % summary)
        if again:
            print("still failing: %s" % sorted(again))
            return 1
    if errors:
        print("files that do not load (a package whose __init__ needs a library? use --out-dir): %s" % errors)
        return 1
    for target, text in files.items():
        out = Path(args.repo) / target
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
    mutants = sum(r["mutants"] for rs in modules.values() for r in rs)
    killed = sum(r["killed"] for rs in modules.values() for r in rs)
    print("%d files, %d functions, %d tests, %d of %d modified versions detected" % (
        len(files), sum(map(len, modules.values())),
        sum(len(re.findall(r"^def test_", t, flags=re.M)) for t in files.values()), killed, mutants))
    return 0


if __name__ == "__main__":
    sys.exit(main())
