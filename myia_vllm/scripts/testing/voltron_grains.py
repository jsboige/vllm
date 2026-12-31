#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Voltron grains launcher: read the grains of a folder, one at a time.

A grain (issue #1026) is a short, stateless read with a closed result (fields,
a class, counts) of a text that a session or a watch reads today with a big
model. Three pieces, and the two script pieces are not optional: a script
narrows the text, the mini copies the value, a script checks. This file is
the launcher the issue leaves to build: it reads a folder of grains, prepares
the tasks, calls ``/v1/tasks``, checks, keeps the fingerprint and the lock of
a pass, and writes one JSONL line per pass OUTSIDE the repository.

A grain file is JSON, with a closed set of keys (an unknown key is refused):

    name        "boot"
    caller      X-Voltron-Caller; default <lane>:<name> (--lane, $VOLTRON_LANE)
    source      {"kind": "file", "path": ...} or {"kind": "file", "path_env": "NAME"}
                {"kind": "docker_logs", "container": ..., "tail": 6000}
                {"kind": "gh_api", "endpoint": "repos/<owner>/<repo>/issues?state=open"}
    narrow      [ {"segment": {"start": re, "end": re, "last": true, "all": false}},
                  {"lines": {"keep": [re], "keep_fields": true, "context": 0, "tail": n}},
                  {"digest": {"pattern": re with named groups, "count": [groups], "title": t}} ]
    contract    extract:   {"type", "fields": [names], "verbatim", "instruction", "spec"}
                classify:  {"type", "classes", "class_definitions", "evidence_prefixes"}
                numbers:   {"type", "report_prompt"}
    fields      extract only: {name: {"source": regex, "capture": regex (one group)}}
    max_stage   "a" or "b" (default "b"); "chain" is refused
    budget      {"max_tasks": 32, "min_tasks": 1}
    admission   {"verdict": "PROMOTE" | "MEASURE" | "REJECT", "why", "measured_on"}

What the seat measured, and what the launcher does with it (#1026):
  - a capture regex that can be written is the reference (8/8, 0 token): for
    ``extract``, every field declares the LINE that carries it (``source``)
    and may declare a ``capture``; the mini is asked only the fields the
    regexes did not read (``--ask missing``, the default), or every field
    (``--ask all``, to measure it against the regexes);
  - no sweep by chunks: the narrowing yields items, a text too long is
    refused (113 false values out of 216 on 2026-12-28);
  - the script checks: no mini value is delivered before ``source_check``
    and the capture check of #1037 (197 false "ok" out of 480, #705);
  - one grain at a time, nothing in parallel, the coordinator never asked
    (a result that climbed to stage "c" is counted, never wanted).

Dry-run by default: the plan is printed, nothing is called, nothing is
written. Three flags open what costs or leaves the seat: ``--fetch`` reads a
source that is not a file (``docker logs``, ``gh api``), ``--send`` calls the
service and writes the trace (it needs ``--state DIR``, outside the
repository), ``--measure`` (or ``--probe``) runs outside the adoption counter
and admits the grains whose verdict is MEASURE.

Usage:
    python -I voltron_grains.py run                                   # the plan
    python -I voltron_grains.py run --only boot --fetch --show-data
    python -I voltron_grains.py run --only boot --fetch --send --measure --force \\
        --ask all --state <dir outside the repo> --lane myia-po-2028:vllm

Exit codes: 0 = ok, or nothing to run ; 1 = read, not everything delivered,
or nothing to read ; 2 = the grain, its source or its budget is at fault ;
3 = the service was not reached or answered an HTTP error.

Limits, not covered: the ``diff`` contract (the service takes it one task at
a time; no grain asks for one yet); the token counters are read on the LOCAL
engine only, so a pass shares them with whatever else the engine serves
meanwhile; a ``numbers`` grain recites the counts of a digest, it never adds
one up.

The inbound key is read from the environment variable NAMED by ``--key-env``
and never printed. The trace carries the seat's measurements: it belongs
outside the repository.
"""
import argparse
import ctypes
import hashlib
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
DEFAULT_GRAINS = HERE.parents[1] / "configs" / "voltron_grains"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


vr = _load("voltron_reader", HERE / "voltron_reader.py")     # the checks live there

MAX_TASKS = 32                    # the service's /v1/tasks ceiling
MAX_DATA_CHARS = vr.MAX_DATA_CHARS
STAGE_CAPS = vr.STAGE_CAPS        # ("a", "b"): this launcher never lifts the cap
CONTRACTS = ("extract", "classify", "numbers")
SOURCE_KINDS = ("file", "docker_logs", "gh_api")
GRAIN_KEYS = ("name", "caller", "about", "repo", "source", "narrow", "contract", "fields",
              "max_stage", "budget", "admission")
CONTRACT_KEYS = {
    "extract": ("type", "fields", "verbatim", "instruction", "spec"),
    "classify": ("type", "classes", "class_definitions", "evidence_prefixes"),
    "numbers": ("type", "report_prompt"),
}
STATUS_EXIT = {"ok": 0, "dry-run": 0, "no-run": 0, "weak": 1, "too-few-mutants": 1,
               "unloadable": 2, "crash": 3}
EXIT_OK, EXIT_UNLOADABLE = STATUS_EXIT["ok"], STATUS_EXIT["unloadable"]
# The ledger columns of po-2025's mini_tests (14 common, 10 when the function
# ran), in their order; a column without a meaning here is null.
LEDGER_COLUMNS = (
    "at", "repo", "sha", "path", "function", "model", "arm", "fingerprint", "rounds",
    "suspects", "tokens_in", "tokens_out", "mutants", "status",
    "seconds", "divergences", "killed", "kill_rate", "survivors", "accepted", "delivered",
    "imports", "tests", "helpers")
NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
FIELD_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,40}$")
CALLER = re.compile(r"^[A-Za-z0-9._:-]{1,80}$")
CONTAINER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
ENDPOINT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/{}?=&%-]*$")
# The service's number readers (voltron_harness_server.py): copied here so
# that the client-side check of a ``numbers`` report reads like its gate.
# A drift test pins the copy.
_CHAINE_NOMBRES = (r"(?<![A-Za-z0-9_])(?<!\d[.,])\d+(?:[.,]\d+)*"
                   r"(?![0-9_])(?![.,]\d)")
_NOMBRE = re.compile(_CHAINE_NOMBRES)
_NOMBRE_HORS_ORDINAL = re.compile(
    _CHAINE_NOMBRES + r"(?!(?:er|re|ère|e|ème|eme|nd|rd|st|th)(?![A-Za-zÀ-ÿ]))")
# The service's classify gate, copied the same way: a ``ligne_cle`` of at
# least MIN_LIGNE_CLE chars, found word for word in the data (in one of the
# evidence lines under ``evidence_prefixes``), where the unified-diff headers
# that start with the prefix are no evidence.
MIN_LIGNE_CLE = 8
_DIFF_HEADER = re.compile(r'^(--- |\+\+\+ )(?:"(?:[^"\\]|\\.)*"|\S+)(?:\t.*)?$')


class GrainError(ValueError):
    """The grain file (or what it asks) is at fault: nothing is called."""


def utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ---------------------------------------------------------------- the grain file
def _keys(obj, allowed, where):
    if not isinstance(obj, dict):
        raise GrainError("%s: an object is expected" % where)
    unknown = sorted(set(obj) - set(allowed))
    if unknown:
        raise GrainError("%s: unknown key(s) %s -- allowed: %s"
                         % (where, unknown, ", ".join(allowed)))
    return obj


def _regex(value, where):
    if not isinstance(value, str) or not value:
        raise GrainError("%s: a regex is expected" % where)
    try:
        return re.compile(value)
    except re.error as exc:
        raise GrainError("%s: bad regex %r (%s)" % (where, value, exc))


def _int(value, low, high, where):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise GrainError("%s: an integer in [%d, %d] is expected" % (where, low, high))
    return value


def _text(value, where, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise GrainError("%s: a text of 1 to %d chars is expected" % (where, limit))
    return value


def _string_list(value, where, limit=80):
    if (not isinstance(value, list) or not value
            or not all(isinstance(v, str) and v and len(v) <= limit for v in value)
            or len(set(value)) != len(value)):
        raise GrainError("%s: a non-empty list of distinct strings (1 to %d chars)" % (where, limit))
    return list(value)


def _validate_source(src, where):
    kind = src.get("kind")
    if kind not in SOURCE_KINDS:
        raise GrainError("%s.kind: one of %s" % (where, ", ".join(SOURCE_KINDS)))
    own = {"file": ("path", "path_env"), "docker_logs": ("container", "tail"),
           "gh_api": ("endpoint",)}[kind]
    _keys(src, ("kind",) + own, where)
    if kind == "file":
        if ("path" in src) == ("path_env" in src):
            raise GrainError("%s: give exactly one of path, path_env" % where)
        _text(src.get("path") or src.get("path_env"), where, 300)
    elif kind == "docker_logs":
        if not CONTAINER.match(str(src.get("container", ""))):
            raise GrainError("%s.container: a container name (letters, digits, _ . -)" % where)
        _int(src.get("tail", 6000), 1, 200000, where + ".tail")
    elif not ENDPOINT.match(str(src.get("endpoint", ""))):
        raise GrainError("%s.endpoint: a REST endpoint (repos/...), no option" % where)
    return dict(src)


def _validate_narrow(steps, ctype, where):
    if not isinstance(steps, list) or not steps:
        raise GrainError("%s: a non-empty list of steps is expected" % where)
    for rank, step in enumerate(steps):
        at = "%s[%d]" % (where, rank)
        if not isinstance(step, dict) or len(step) != 1 or list(step)[0] not in ("segment", "lines", "digest"):
            raise GrainError("%s: one step, among segment, lines, digest" % at)
        kind, body = list(step.items())[0]
        at += "." + kind
        if not isinstance(body, dict):
            raise GrainError("%s: an object is expected" % at)
        if kind == "segment":
            _keys(body, ("start", "end", "last", "all"), at)
            _regex(body.get("start"), at + ".start")
            if body.get("end") is not None:
                _regex(body["end"], at + ".end")
            for flag in ("last", "all"):
                if flag in body and not isinstance(body[flag], bool):
                    raise GrainError("%s.%s: true or false" % (at, flag))
        elif kind == "lines":
            _keys(body, ("keep", "keep_fields", "context", "tail"), at)
            keep = body.get("keep", [])
            if not isinstance(keep, list):
                raise GrainError("%s.keep: a list of regexes" % at)
            for pattern in keep:
                _regex(pattern, at + ".keep")
            if "keep_fields" in body and not isinstance(body["keep_fields"], bool):
                raise GrainError("%s.keep_fields: true or false" % at)
            if not keep and body.get("keep_fields") is not True:
                raise GrainError("%s: give keep, or keep_fields: true" % at)
            if body.get("keep_fields") and ctype != "extract":
                raise GrainError("%s.keep_fields: an extract grain only (it keeps the lines of its fields)"
                                 % at)
            _int(body.get("context", 0), 0, 5, at + ".context")
            if body.get("tail") is not None:
                _int(body["tail"], 1, 1000000, at + ".tail")
        else:
            if ctype != "numbers":
                raise GrainError("%s: a numbers grain only (the counts are the numbers recited)" % at)
            if rank != len(steps) - 1:
                raise GrainError("%s: the last step only" % at)
            _keys(body, ("pattern", "count", "title"), at)
            groups = set(_regex(body.get("pattern"), at + ".pattern").groupindex)
            for name in _string_list(body.get("count"), at + ".count", 120):
                parts = name.split(".")
                if not set(parts) <= groups:
                    raise GrainError("%s.count: %r is not a named group of the pattern (groups: %s)"
                                     % (at, name, ", ".join(sorted(groups)) or "none"))
            if body.get("title") is not None:
                _text(body["title"], at + ".title", 120)
    return [dict(step) for step in steps]


def _validate_fields(defs, names, where):
    if not isinstance(defs, dict):
        raise GrainError("%s: an object {field: {'source': ..., 'capture': ...}} is expected" % where)
    if list(defs) != list(names):
        raise GrainError("%s: the contract's fields, in the same order (%s)" % (where, names))
    out = {}
    for field, rule in defs.items():
        at = "%s.%s" % (where, field)
        _keys(rule, ("source", "capture"), at)
        source = _regex(rule.get("source"), at + ".source").pattern
        capture = None
        if rule.get("capture") is not None:
            capture = _regex(rule["capture"], at + ".capture")
            if capture.groups != 1:
                raise GrainError("%s.capture: exactly one capturing group (the value)" % at)
            capture = capture.pattern
        out[field] = {"source": source, "capture": capture}
    return out


def validate_grain(obj, where):
    """The grain, checked and normalised; GrainError names what is at fault."""
    _keys(obj, GRAIN_KEYS, where)
    name = obj.get("name")
    if not isinstance(name, str) or not NAME.match(name):
        raise GrainError("%s.name: 1 to 40 chars among a-z 0-9 _ -" % where)
    if obj.get("caller") is not None and not (isinstance(obj["caller"], str)
                                               and CALLER.match(obj["caller"])):
        raise GrainError("%s.caller: the name the call is counted under (letters, digits, . _ : -)"
                         % where)
    for key, limit in (("about", 2000), ("repo", 80)):
        if obj.get(key) is not None and (not isinstance(obj[key], str) or len(obj[key]) > limit):
            raise GrainError("%s.%s: a text of at most %d chars" % (where, key, limit))
    raw = _keys(obj.get("contract"), ("type",) + CONTRACT_KEYS["extract"]
                + CONTRACT_KEYS["classify"] + CONTRACT_KEYS["numbers"], where + ".contract")
    ctype = raw.get("type")
    if ctype == "diff":
        raise GrainError("%s.type: diff is not read by this launcher -- the service takes it one "
                         "task at a time (/v1/task)" % (where + ".contract"))
    if ctype not in CONTRACTS:
        raise GrainError("%s.type: one of %s" % (where + ".contract", ", ".join(CONTRACTS)))
    _keys(raw, CONTRACT_KEYS[ctype], where + ".contract")
    contract = {"type": ctype}
    fields = None
    at = where + ".contract"
    if ctype == "extract":
        names = raw.get("fields")
        if (not isinstance(names, list) or not names
                or not all(isinstance(n, str) and FIELD_NAME.match(n) for n in names)
                or len(set(names)) != len(names)):
            raise GrainError("%s.fields: a non-empty list of distinct field names" % at)
        contract.update(fields=list(names), verbatim=bool(raw.get("verbatim", True)),
                        instruction=raw.get("instruction"),
                        spec=_keys(raw.get("spec") or {}, names, at + ".spec") or None)
        if contract["instruction"] is not None:
            _text(contract["instruction"], at + ".instruction", 4000)
        if obj.get("fields") is None:
            raise GrainError("%s.fields: an extract grain declares its fields (source, capture)"
                             % where)
        fields = _validate_fields(obj["fields"], names, where + ".fields")
    elif obj.get("fields") is not None:
        raise GrainError("%s.fields: an extract grain only" % where)
    if ctype == "classify":
        classes = _string_list(raw.get("classes"), at + ".classes")
        definitions = _keys(raw.get("class_definitions") or {}, classes, at + ".class_definitions")
        contract.update(classes=classes,
                        class_definitions=dict(definitions) or None,
                        evidence_prefixes=(list(raw["evidence_prefixes"])
                                           if raw.get("evidence_prefixes") is not None else None))
        if contract["evidence_prefixes"] is not None:
            _string_list(contract["evidence_prefixes"], at + ".evidence_prefixes", 64)
        if contract["class_definitions"]:
            for value in contract["class_definitions"].values():
                _text(value, at + ".class_definitions", 600)
    elif ctype == "numbers":
        contract["report_prompt"] = _text(raw.get("report_prompt"), at + ".report_prompt", 2000)
    max_stage = obj.get("max_stage", "b")
    if max_stage not in STAGE_CAPS:
        raise GrainError("%s.max_stage: 'a' or 'b' -- this launcher never asks the coordinator (got %r)"
                         % (where, max_stage))
    budget = _keys(obj.get("budget") or {}, ("max_tasks", "min_tasks"), where + ".budget")
    max_tasks = _int(budget.get("max_tasks", MAX_TASKS), 1, MAX_TASKS, where + ".budget.max_tasks")
    budget = {"max_tasks": max_tasks, "min_tasks": _int(budget.get("min_tasks", 1), 1, max_tasks,
                                                        where + ".budget.min_tasks")}
    admission = _keys(obj.get("admission"), ("verdict", "why", "measured_on"), where + ".admission")
    if admission.get("verdict") not in ("PROMOTE", "MEASURE", "REJECT"):
        raise GrainError("%s.admission.verdict: PROMOTE, MEASURE or REJECT" % where)
    admission = {"verdict": admission["verdict"], "why": admission.get("why") or ""}
    if not isinstance(admission["why"], str) or len(admission["why"]) > 600:
        raise GrainError("%s.admission.why: a text of at most 600 chars" % where)
    return {"name": name, "caller": obj.get("caller"), "about": obj.get("about") or "",
            "repo": obj.get("repo"), "source": _validate_source(obj.get("source"), where + ".source"),
            "narrow": _validate_narrow(obj.get("narrow"), ctype, where + ".narrow"),
            "contract": contract, "fields": fields, "max_stage": max_stage,
            "budget": budget, "admission": admission}


def load_grain_file(path):
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise GrainError("cannot read %s: %s" % (path, exc))
    except ValueError as exc:
        raise GrainError("%s: not JSON (%s)" % (path, exc))
    return validate_grain(obj, str(path))


def load_grains(folder, only=()):
    """[(path, grain)] of a folder, by file name; ``only`` picks grains by name."""
    folder = Path(folder)
    if not folder.is_dir():
        raise GrainError("grains folder not found: %s" % folder)
    grains, by_name = [], {}
    for path in sorted(folder.glob("*.json")):
        grain = load_grain_file(path)
        if grain["name"] in by_name:
            raise GrainError("grain %r is declared twice: %s and %s"
                             % (grain["name"], by_name[grain["name"]][0], path))
        by_name[grain["name"]] = (path, grain)
        grains.append((path, grain))
    if only:
        missing = [name for name in only if name not in by_name]
        if missing:
            raise GrainError("--only: no grain named %s in %s" % (", ".join(map(repr, missing)), folder))
        return [by_name[name] for name in only]
    if not grains:
        raise GrainError("no grain file (*.json) in %s" % folder)
    return grains


# ---------------------------------------------------------------- source
def default_runner(argv):
    """Reads a source that is not a file: a command's output (stdout, then stderr)."""
    try:
        proc = subprocess.run(argv, capture_output=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as exc:
        raise GrainError("%s could not be run: %s" % (argv[0], exc))
    if proc.returncode != 0:
        raise GrainError("%s exited with code %d: %s"
                         % (argv[0], proc.returncode, proc.stderr.decode("utf-8", "replace")[-300:].strip()))
    out = proc.stdout.decode("utf-8", "replace")
    err = proc.stderr.decode("utf-8", "replace")
    return out + ("\n" + err if err.strip() and err.strip() not in out else "")


def read_source(grain, args, runner, env=os.environ):
    """(text, what the source is) -- (None, ...) when a source that is not a
    file is not read: ``--fetch`` is absent."""
    if args.source:
        try:
            text = Path(args.source).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise GrainError("cannot read --source %s: %s" % (args.source, exc))
        return text, {"kind": "file", "path": args.source, "override": True}
    src = grain["source"]
    if src["kind"] == "file":
        path = src.get("path") or env.get(src["path_env"], "")
        if not path:
            raise GrainError("source: environment variable %s is not set (or pass --source PATH)"
                             % src["path_env"])
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise GrainError("source: cannot read %s: %s" % (path, exc))
        return text, {"kind": "file", "path": path}
    if not args.fetch:
        return None, {"kind": src["kind"]}
    if src["kind"] == "docker_logs":
        tail = src.get("tail", 6000)
        return runner(["docker", "logs", "--tail", str(tail), src["container"]]), {
            "kind": "docker_logs", "container": src["container"], "tail": tail}
    endpoint = src["endpoint"]
    for key, value in (args.params or {}).items():
        endpoint = endpoint.replace("{" + key + "}", value)
    if re.search(r"\{[A-Za-z_]+\}", endpoint):
        raise GrainError("source: no value for %s in the endpoint (pass --param name=value)"
                         % re.search(r"\{[A-Za-z_]+\}", endpoint).group(0))
    return runner(["gh", "api", endpoint]), {"kind": "gh_api", "endpoint": endpoint}


# ---------------------------------------------------------------- narrowing
def _segment(texts, step):
    """The parts of the texts between a ``start`` and the first ``end`` that
    follows it. Without ``end`` a segment runs to the end of the text, or,
    under ``all``, to the next start (every match, never a growing tail)."""
    start, end = re.compile(step["start"]), re.compile(step["end"]) if step.get("end") else None
    out = []
    for text in texts:
        found = list(start.finditer(text))
        if not found:
            continue
        chosen = found if step.get("all") else [found[-1] if step.get("last", True) else found[0]]
        for match in chosen:
            if end:
                closing = end.search(text, match.end())
                stop = closing.end() if closing else len(text)
            elif step.get("all") and match is not found[-1]:
                following = found[found.index(match) + 1]
                stop = following.start()
            else:
                stop = len(text)
            out.append(text[match.start():stop])
    return out


def _lines(texts, step, sources):
    patterns = [re.compile(pattern) for pattern in step.get("keep", [])]
    patterns += [re.compile(pattern) for pattern in sources.values()] if step.get("keep_fields") else []
    context, tail = int(step.get("context", 0)), step.get("tail")
    out = []
    for text in texts:
        lines = text.splitlines()
        kept = set()
        for number, line in enumerate(lines):
            if any(pattern.search(line) for pattern in patterns):
                kept.update(range(max(0, number - context), min(len(lines), number + context + 1)))
        kept_lines = [lines[number] for number in sorted(kept)]
        if tail:
            kept_lines = kept_lines[-int(tail):]
        out.append("\n".join(kept_lines))
    return [text for text in out if text.strip()]


def _digest(texts, step):
    pattern, names = re.compile(step["pattern"]), step["count"]
    title = step.get("title", "Décompte")
    out, numbers, totals = [], [], []
    for text in texts:
        total, counts = 0, {name: {} for name in names}
        for match in pattern.finditer(text):
            groups = match.groupdict()
            total += 1
            for name in names:
                key = ".".join(str(groups.get(part)) for part in name.split("."))
                counts[name][key] = counts[name].get(key, 0) + 1
        lines, counted = ["%s : %d au total." % (title, total)], [str(total)]
        for name in names:
            best = sorted(counts[name].items(), key=lambda kv: (-kv[1], kv[0]))
            lines.append("%s : %s" % (name, " ; ".join("%s %d" % (k, v) for k, v in best) if best
                                      else "aucun"))
            counted += [str(v) for _, v in best]
        out.append("\n".join(lines))
        numbers.append(counted)
        totals.append(total)
    return out, numbers, totals


def narrow(grain, text):
    """The items the script keeps, and for a ``digest`` the numbers counted.
    The steps run in order on a list of texts; no step splits a text into
    chunks."""
    texts, numbers, totals = [text], None, None
    sources = {field: rule["source"] for field, rule in (grain["fields"] or {}).items()}
    for step in grain["narrow"]:
        if "segment" in step:
            texts = _segment(texts, step["segment"])
        elif "lines" in step:
            texts = _lines(texts, step["lines"], sources)
        else:
            texts, numbers, totals = _digest(texts, step["digest"])
    if totals is not None and not any(totals):      # nothing counted: nothing to read
        texts = []
    return {"items": texts, "numbers": numbers}


def regex_read(text, rules):
    """What the capture regexes read in ``text``: {field: value or None}. A
    capture is searched on the source lines of ITS OWN field, first match."""
    hits = vr.prefilter(text, {field: rule["source"] for field, rule in rules.items()})
    out = {}
    for field, rule in rules.items():
        out[field] = None
        if not rule["capture"]:
            continue
        for hit in hits:
            if field not in hit["fields"]:
                continue
            match = re.search(rule["capture"], hit["text"])
            if match:
                out[field] = match.group(1)
                break
    return out


def fingerprint(items):
    return hashlib.sha256("\n\x1e\n".join(items).encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- checks
def _nombres(text, pattern=_NOMBRE):
    out = []
    for chaine in pattern.findall(text):
        parts = re.split(r"[.,]", chaine)
        out += [".".join(parts)] if len(parts) == 2 else parts
    return out


def numbers_check(report, data, wanted):
    """The service gate of ``numbers``, read again here: every wanted number
    is recited, and the report holds no number absent from the data (the
    ordinals excepted). Returns the problems (empty = clean)."""
    problems = []
    recited = set(_nombres(report))
    missing = [str(n) for n in wanted
               if not (str(n).replace(",", ".") in recited
                       if re.fullmatch(r"\d+(?:[.,]\d+)?", str(n))
                       else re.search(rf"(?<!\d){re.escape(str(n))}(?!\d)", report))]
    if missing:
        problems.append("report: nombres non récités %s" % missing)
    known = set(_nombres(data))
    outside = sorted(set(_nombres(report, _NOMBRE_HORS_ORDINAL)) - known)
    if outside:
        problems.append("report: nombres absents des Données %s" % outside[:10])
    return problems


def classify_check(answer, data, classes, prefixes=None):
    """The service gate of ``classify``, read again here: the class is one of
    the taxonomy, and ``ligne_cle`` has MIN_LIGNE_CLE chars at least and is
    found word for word in the data (equal to one of the evidence lines when
    prefixes are given). Returns the problems (empty = clean)."""
    problems = []
    if answer.get("classe") not in classes:
        problems.append("classe: hors taxonomie (%r)" % (answer.get("classe"),))
    evidence = str(answer.get("ligne_cle", ""))
    if len(evidence) < MIN_LIGNE_CLE:
        problems.append("ligne_cle: shorter than %d chars, or not a text" % MIN_LIGNE_CLE)
    elif prefixes:
        lines = [line for line in data.splitlines()
                 if line.startswith(tuple(prefixes)) and not _DIFF_HEADER.match(line)]
        if evidence not in lines:
            problems.append("ligne_cle: not one of the evidence lines")
    elif evidence not in data:
        problems.append("ligne_cle: not found word for word in the data")
    return problems


# ---------------------------------------------------------------- service
class Door(vr.FacadeClient):
    """The reader's door (``POST /v1/task``), plus the lot: ``POST /v1/tasks``."""

    def tasks(self, shared, items):
        """-> {status, latency_s, payload}. The body carries the contract shared
        by the lot -- ``max_stage`` included -- and the items."""
        body = json.dumps(dict(shared, items=list(items)), ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(self.base + "/v1/tasks", data=body,
                                         headers=self.headers(), method="POST")
        start = time.time()
        try:
            with self._open(request, timeout=self.timeout) as resp:
                status, raw = resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            status, raw = exc.code, exc.read().decode("utf-8", "replace")
        latency = round(time.time() - start, 3)
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {}
        return {"status": status, "latency_s": latency,
                "payload": payload if isinstance(payload, dict) else {}}


def _counters(client, info):
    """The local engine's token counters, or None (the reason under ``tokens_error``)."""
    if not client.metrics_url:
        return None
    try:
        return vr.engine_counters(client.metrics_url)
    except OSError as exc:
        info["tokens_error"] = repr(exc)[:200]
        return None


class Calls:
    """What one pass asked the service, and what it answered."""

    def __init__(self, client, info):
        self.client, self.info, self.error = client, info, None
        self.before = None            # the engine's counters, read before the first call

    def batch(self, shared, items):
        """One ``POST /v1/tasks`` -> {item: result}, or None (``error`` says why)."""
        if self.error:
            return None
        if self.before is None and not self.info["calls"]:
            self.before = _counters(self.client, self.info)
        self.client.caller = self.info["caller"]
        try:
            answer = self.client.tasks(shared, items)
        except OSError as exc:
            self.error = "service not reached: %s" % repr(exc)[:200]
            return None
        self.info["calls"] += 1
        self.info["tasks"] += len(items)
        self.info["http"].append(answer.get("status"))
        status, payload = answer.get("status"), answer.get("payload") or {}
        if status != 200:
            self.error = "service answered HTTP %s: %s" % (
                status, str(payload.get("error", ""))[:200] or "no reason given")
            return None
        results = payload.get("results")
        if not isinstance(results, list):
            self.error = "service answered without results"
            return None
        return {res["item"]: res for res in results
                if isinstance(res, dict) and isinstance(res.get("item"), int)}

    def round(self, index, result):
        """The ledger's entry for one task, and the count by stage."""
        result = result or {}
        stage = result.get("stage")
        if stage is not None:
            self.info["by_stage"][stage] = self.info["by_stage"].get(stage, 0) + 1
            if stage == "c":
                self.info["coordinator_calls"] += 1
        entry = {"item": index, "stage": stage, "turns": result.get("turns"),
                 "ok": bool(result.get("ok")), "dt_s": result.get("dt_s")}
        if not entry["ok"]:
            entry["detail"] = str(result.get("detail") or "no result for this item")[:200]
        return entry

    def tokens(self):
        """The engine's token counters over the calls (local engine only)."""
        if not self.info["calls"] or self.before is None:
            return None
        after = _counters(self.client, self.info)
        if after is None:
            return None
        delta = vr.counter_delta(self.before, after)
        return {"in": int(round(delta.get("prompt_tokens_total", 0.0))),
                "out": int(round(delta.get("generation_tokens_total", 0.0))),
                "scope": "engine-local"}


# ---------------------------------------------------------------- lock
def pid_alive(pid):
    """True when a process of this pid runs. On Windows ``os.kill(pid, 0)``
    TERMINATES the process: the question goes to the kernel32 API."""
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel32.OpenProcess(0x1000, 0, pid)          # QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def acquire_lock(path, stale_min, pid=None, clock=None):
    """Acquire exclusively; existing or unreadable locks fail closed.

    Never remove an existing lock automatically: an empty file may belong to a
    process between creation and writing its metadata. Recovery is manual.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    mine = os.getpid() if pid is None else pid
    clock = clock or time.time
    stamp = lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(clock()))
    try:
        fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        try:
            holder = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            holder = {}
        return False, holder if isinstance(holder, dict) else {}
    holder = {"pid": mine, "at": stamp(), "token": secrets.token_hex(16)}
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(holder, stream)
    except OSError:
        # Preserve an incomplete lock for manual recovery; never assume ownership.
        raise
    return True, holder


def release_lock(path, holder):
    try:
        current = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(current, dict) and current.get("token") == holder["token"]:
            Path(path).unlink()
    except (OSError, ValueError, KeyError):
        pass


# ---------------------------------------------------------------- the pass
def caller_of(grain, args):
    return grain["caller"] or "%s:%s" % (args.lane, grain["name"])


def arm_label(arm, args):
    return ("measure:" if args.measure else "") + arm


def grain_path_label(path):
    path = Path(path).resolve()
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def blank_line(grain, grain_path, sha):
    line = {name: None for name in LEDGER_COLUMNS}
    line.update(at=utcnow(), repo=grain["repo"], sha=sha, path=grain_path_label(grain_path),
                function=grain["name"], rounds=[], suspects=[], mutants=0, status="no-run",
                divergences=[], killed=0, survivors=[], accepted=0, delivered=0)
    line["pass"] = {"grain": grain["name"], "contract": grain["contract"]["type"],
                    "max_stage": grain["max_stage"], "mode": None, "probe": None, "caller": None,
                    "ask": None, "asked": None, "reason": None, "error": None, "calls": 0,
                    "tasks": 0, "http": [], "by_stage": {}, "coordinator_calls": 0, "wake": None,
                    "source": None, "narrowed": None, "agreement": None, "tokens": None,
                    "values": None, "code_dirty": None}
    return line


def _clip(value, limit=300):
    return str(value)[:limit]


def _shared(grain, **contract):
    """The contract shared by a lot: every task of it gets it, the cap included."""
    out = {"type": grain["contract"]["type"]}
    out.update(contract)
    out["max_stage"] = grain["max_stage"]
    return out


def _refusals(line, problems, index, value_of, asked):
    """One ledger divergence per value the checks refused."""
    for problem in problems:
        field = problem.split(":", 1)[0]
        if field in asked and value_of(field) is not None:
            line["divergences"].append({"item": index, "field": field,
                                        "value": _clip(value_of(field)), "problem": problem[:200]})


def _extract_pass(grain, items, args, calls, line, info):
    """Deterministic first: the capture regexes read what they can, the mini is
    asked what they could not (or everything, under ``--ask all``)."""
    contract = grain["contract"]
    names = contract["fields"]
    sources = {field: rule["source"] for field, rule in grain["fields"].items()}
    captures = {field: rule["capture"] for field, rule in grain["fields"].items() if rule["capture"]}
    read = [regex_read(text, grain["fields"]) for text in items]
    asked_all = args.ask == "all"
    asked = list(names) if asked_all else [f for f in names if any(r.get(f) is None for r in read)]
    info.update(ask=args.ask, asked=asked)
    line["arm"] = arm_label("mini-all" if asked_all else ("mini" if asked else "regex"), args)
    values = [dict(value) for value in read]
    if not asked:                                   # the regexes read everything: no call
        for index, value in enumerate(values):
            for field in names:
                if value.get(field) is not None:
                    line["survivors"].append({"item": index, "field": field,
                                              "value": value[field], "by": "regex"})
        info["values"] = values
        return "ok" if all(all(value.get(f) is not None for f in names) for value in values) else "weak"
    if not args.send:
        info["plan"] = {"calls": 1, "tasks": len(items)}
        return "dry-run"
    shared = _shared(grain, fields=asked, verbatim=contract["verbatim"])
    if contract["instruction"]:
        shared["instruction"] = contract["instruction"].replace("{fields}", str(asked))
    if contract["spec"]:
        shared["spec"] = {field: rule for field, rule in contract["spec"].items() if field in asked}
    results = calls.batch(shared, items) or {}
    if calls.error:
        return "crash"
    agree = {"compared": 0, "same": 0, "differs": 0}
    missed = 0                                       # --ask all: a field the mini left empty
    for index, text in enumerate(items):
        result = results.get(index)
        entry = calls.round(index, result)
        line["rounds"].append(entry)
        if not result or not result.get("ok"):
            missed += len(asked)
            continue
        raw = vr.parse_extract(result.get("answer"), asked)
        if raw is None:
            entry.update(ok=False, detail="answer is not a JSON object")
            missed += len(asked)
            continue
        for field in asked:
            if raw.get(field) not in (None, ""):
                line["suspects"].append({"item": index, "field": field, "value": _clip(raw[field])})
        # the check nulls a refused value in place: what was answered is kept apart
        answered = {field: raw.get(field) or None for field in asked}
        checked, problems = vr.checked_fields(raw, text, asked, sources, captures)
        _refusals(line, problems, index, answered.get, asked)
        for field in asked:
            if checked.get(field) is None:
                if asked_all:
                    missed += 1
                continue
            line["survivors"].append({"item": index, "field": field,
                                      "value": _clip(checked[field]), "by": "mini"})
            values[index][field] = checked[field]
            if read[index].get(field) is not None:
                agree["compared"] += 1
                agree["same" if vr.same_as_reference(field, checked[field], read[index][field]) else "differs"] += 1
    info["agreement"] = {k: agree[k] for k in ("same", "differs")} if agree["compared"] else None
    info["values"] = values
    complete = all(all(value.get(f) is not None for f in names) for value in values)
    # under --ask all the pass measures the mini: a value it did not deliver is said,
    # even where the regex had read it (the value delivered is then the regex's)
    if asked_all and (missed or line["divergences"]):
        return "weak"
    return "ok" if complete else "weak"


def _classify_pass(grain, items, args, calls, line, info):
    contract = grain["contract"]
    line["arm"] = arm_label("mini", args)
    values = [{"classe": None, "ligne_cle": None} for _ in items]
    if not args.send:
        info["plan"] = {"calls": 1, "tasks": len(items)}
        return "dry-run"
    shared = _shared(grain, classes=contract["classes"])
    for key in ("class_definitions", "evidence_prefixes"):
        if contract[key]:
            shared[key] = contract[key]
    results = calls.batch(shared, items) or {}
    if calls.error:
        return "crash"
    for index, text in enumerate(items):
        result = results.get(index)
        entry = calls.round(index, result)
        line["rounds"].append(entry)
        if not result or not result.get("ok"):
            continue
        try:
            answer = json.loads(result.get("answer") or "")
        except ValueError:
            answer = None
        if not isinstance(answer, dict):
            entry.update(ok=False, detail="answer is not a JSON object")
            continue
        for field in ("classe", "ligne_cle"):
            if isinstance(answer.get(field), str) and answer[field]:
                line["suspects"].append({"item": index, "field": field, "value": _clip(answer[field])})
        problems = classify_check(answer, text, contract["classes"], contract["evidence_prefixes"])
        _refusals(line, problems, index, answer.get, ("classe", "ligne_cle"))
        if not problems:
            values[index] = {"classe": answer["classe"], "ligne_cle": answer["ligne_cle"]}
            for field in ("classe", "ligne_cle"):
                line["survivors"].append({"item": index, "field": field,
                                          "value": _clip(answer[field]), "by": "mini"})
    info["values"] = values
    return "ok" if all(value["classe"] is not None for value in values) else "weak"


def _numbers_pass(grain, items, numbers, args, calls, line, info):
    """One call per item: a lot shares its ``numbers`` list, and each item
    carries its own."""
    contract = grain["contract"]
    line["arm"] = arm_label("mini", args)
    values = [{"report": None} for _ in items]
    wanted_all = numbers if numbers is not None else [
        list(dict.fromkeys(_nombres(text))) for text in items]
    if any(not wanted for wanted in wanted_all):
        info["reason"] = "no number to recite in an item (add a digest step, or check the source)"
        return "unloadable"
    if not args.send:
        info["plan"] = {"calls": len(items), "tasks": len(items), "numbers": wanted_all}
        return "dry-run"
    for index, text in enumerate(items):
        wanted = [str(n) for n in wanted_all[index]]
        got = calls.batch(_shared(grain, report_prompt=contract["report_prompt"], numbers=wanted), [text])
        if calls.error:
            return "crash"
        result = (got or {}).get(0)
        entry = calls.round(index, result)
        line["rounds"].append(entry)
        if not result or not result.get("ok"):
            continue
        report = result.get("answer")
        if not isinstance(report, str) or not report.strip():
            entry.update(ok=False, detail="the report is empty")
            continue
        line["suspects"].append({"item": index, "field": "report", "value": _clip(report)})
        problems = numbers_check(report, text, wanted)
        _refusals(line, problems, index, lambda field: report, ("report",))
        if not problems:
            values[index] = {"report": report}
            line["survivors"].append({"item": index, "field": "report", "value": _clip(report),
                                      "by": "mini"})
    info["values"] = values
    return "ok" if all(value["report"] is not None for value in values) else "weak"


def run_pass(grain, grain_path, args, ctx):
    """One pass of one grain -> its trace line (printed in every mode).

    ``ctx``: ``client`` (the door to the service, or None), ``state_dir``
    (Path, or None), ``fingerprints`` ({grain: {fingerprint, at}}), ``runner``
    (reads a source that is not a file), ``sha``, ``dirty``."""
    start = time.monotonic()
    line = blank_line(grain, grain_path, ctx.get("sha"))
    info = line["pass"]
    info.update(mode="send" if args.send else "dry-run", probe=bool(args.probe or args.measure),
                caller=caller_of(grain, args), code_dirty=ctx.get("dirty"))

    def finish(status, reason=None, error=None):
        line["status"] = status
        if reason is not None:                       # a reason set by the contract pass is kept
            info["reason"] = reason
        if error is not None:
            info["error"] = error
        line["at"] = utcnow()
        line["seconds"] = round(time.monotonic() - start, 3)
        line["mutants"] = len(line["suspects"])
        line["killed"] = len({(d["item"], d["field"]) for d in line["divergences"]})
        line["kill_rate"] = round(line["killed"] / line["mutants"], 3) if line["mutants"] else None
        stages = sorted({str(r["stage"]) for r in line["rounds"] if r["stage"] is not None})
        line["model"] = ",".join(stages) or None
        if info["values"] is not None:
            line["accepted"] = sum(1 for value in info["values"] for v in value.values() if v is not None)
            line["delivered"] = sum(1 for value in info["values"] if all(v is not None for v in value.values()))
        return line

    admission = grain["admission"]
    if admission["verdict"] == "REJECT":
        return finish("no-run", "admission REJECT: %s" % (admission["why"] or "no reason given"))
    if admission["verdict"] == "MEASURE" and not args.measure:
        return finish("no-run", "admission MEASURE: the pass must be a measurement (--measure). %s"
                      % admission["why"])
    lock = None
    try:
        if args.send:
            lock_path = Path(ctx["state_dir"]) / "locks" / (grain["name"] + ".lock")
            acquired, holder = acquire_lock(lock_path, args.stale_lock_min)
            if not acquired:
                return finish("no-run", "locked: a pass of pid %s holds the grain since %s"
                              % (holder.get("pid"), holder.get("at")))
            lock = lock_path
            info["lock"] = holder["at"]
        return _pass_body(grain, args, ctx, line, info, finish)
    except GrainError as exc:
        return finish("unloadable", error=str(exc))
    except Exception as exc:                        # a bug of the launcher: said, not hidden
        return finish("crash", error="%s: %s" % (type(exc).__name__, exc))
    finally:
        if lock is not None:
            release_lock(lock, holder)


def _pass_body(grain, args, ctx, line, info, finish):
    try:
        text, source = read_source(grain, args, ctx["runner"])
    except GrainError as exc:
        return finish("unloadable", error=str(exc))
    if text is None:
        info["source"] = source
        return finish("no-run", "source not read: a %s source needs --fetch" % source["kind"])
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    info["source"] = dict(source, chars=len(text), lines=len(text.splitlines()))
    narrowed = narrow(grain, text)
    items = narrowed["items"]
    info["narrowed"] = {"items": len(items), "chars": sum(len(t) for t in items),
                        "lines": sum(len(t.splitlines()) for t in items)}
    if args.show_data:
        info["data"] = [t[:2000] for t in items]
    budget = grain["budget"]
    if len(items) < budget["min_tasks"]:
        return finish("too-few-mutants", "%d item(s) after the narrowing, %d asked at least"
                      % (len(items), budget["min_tasks"]))
    if len(items) > budget["max_tasks"]:
        return finish("unloadable", error="%d items after the narrowing, more than max_tasks %d: narrow more"
                      % (len(items), budget["max_tasks"]))
    for index, item in enumerate(items):
        if len(item) > MAX_DATA_CHARS:
            return finish("unloadable", error="item %d is %d chars, more than %d: narrow more"
                          % (index, len(item), MAX_DATA_CHARS))
    # The task definition is part of the wake condition, not just its input.
    definition = json.dumps({"grain": grain, "ask": args.ask,
                             "measure": bool(args.measure), "probe": bool(args.probe)},
                            ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    line["fingerprint"] = fingerprint([definition] + items)
    known = (ctx.get("fingerprints") or {}).get(grain["name"]) or {}
    state = "unchanged" if known.get("fingerprint") == line["fingerprint"] else "new"
    if state == "unchanged" and args.force:
        state = "forced"
    info["wake"] = {"state": state, "since": known.get("at")}
    if state == "unchanged" and args.send:
        return finish("no-run", "unchanged since the last ok pass (%s): nothing called" % known.get("at"))
    if args.send and ctx.get("client") is None:
        return finish("crash", error="no door to the service: --send needs one")
    calls = Calls(ctx["client"], info)
    ctype = grain["contract"]["type"]
    if ctype == "extract":
        status = _extract_pass(grain, items, args, calls, line, info)
    elif ctype == "classify":
        status = _classify_pass(grain, items, args, calls, line, info)
    else:
        status = _numbers_pass(grain, items, narrowed["numbers"], args, calls, line, info)
    info["tokens"] = calls.tokens()
    if info["tokens"]:
        line["tokens_in"], line["tokens_out"] = info["tokens"]["in"], info["tokens"]["out"]
    if calls.error:
        return finish("crash", error=calls.error)
    return finish(status)


# ---------------------------------------------------------------- state and trace
def check_state_dir(path):
    """``--state`` resolved, and refused inside the repository: the trace
    carries the seat's measurements."""
    state, root = Path(path).resolve(), REPO_ROOT.resolve()
    if state == root or root in state.parents:
        raise GrainError("--state must be outside the repository (%s is inside %s)" % (state, root))
    return state


def load_fingerprints(path):
    path = Path(path)
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise GrainError("cannot read fingerprints: %s" % exc) from exc
    if not isinstance(state, dict) or any(not isinstance(value, dict) for value in state.values()):
        raise GrainError("invalid fingerprints: expected an object of objects")
    return state


def save_json(path, obj):
    """Written whole (a temporary file, then renamed): a stop leaves no half."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def ledger_append(path, line):
    """One JSONL line per pass, in the columns of the mini_tests ledger."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")


def git_sha(where=HERE):
    """The commit of the code that runs (40 hex), and whether its tree is dirty."""
    try:
        head = subprocess.run(["git", "-C", str(where), "rev-parse", "HEAD"],
                              capture_output=True, timeout=60)
        status = subprocess.run(["git", "-C", str(where), "status", "--porcelain",
                                 "--untracked-files=all", "--", ":(top)myia_vllm/scripts/testing",
                                 ":(top)myia_vllm/configs/voltron_grains"],
                                capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None, None
    sha = head.stdout.decode("ascii", "replace").strip()
    if head.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}", sha):
        return None, None
    return sha, bool(status.stdout.strip()) if status.returncode == 0 else None


# ---------------------------------------------------------------- CLI
def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="cmd", required=True)
    run = commands.add_parser("run", help="the grains of a folder, one at a time")
    run.add_argument("--grains", default=str(DEFAULT_GRAINS), help="folder of grain files (*.json)")
    run.add_argument("--only", action="append", default=[], help="one grain, by name (repeatable)")
    run.add_argument("--fetch", action="store_true",
                     help="read a source that is not a file: docker logs, gh api (REST)")
    run.add_argument("--send", action="store_true",
                     help="really call the service and write the trace (default: dry-run)")
    run.add_argument("--state", help="ledger, fingerprints and locks live there; "
                                     "required with --send, outside the repository")
    run.add_argument("--measure", action="store_true",
                     help="a measurement pass: outside the adoption counter, admits a grain "
                          "whose verdict is MEASURE")
    run.add_argument("--probe", action="store_true", help="outside the adoption counter")
    run.add_argument("--ask", choices=("missing", "all"), default="missing",
                     help="extract: the fields the regexes did not read (default), or all of them")
    run.add_argument("--force", action="store_true", help="call even if nothing changed")
    run.add_argument("--lane", default=os.environ.get("VOLTRON_LANE") or "grains",
                     help="prefix of the caller: <lane>:<grain> (default $VOLTRON_LANE)")
    run.add_argument("--source", help="read this file instead of the grain's own source")
    run.add_argument("--param", action="append", default=[],
                     help="name=value for a {name} of a gh_api endpoint (repeatable)")
    run.add_argument("--base", default=vr.DEFAULT_BASE)
    run.add_argument("--key-env", default="", help="NAME of the environment variable holding "
                                                  "the inbound key (needed off loopback)")
    run.add_argument("--timeout", type=int, default=900, help="seconds before one call is given up")
    run.add_argument("--metrics", default=vr.DEFAULT_METRICS, help="engine /metrics URL, or none")
    run.add_argument("--stale-lock-min", type=float, default=30.0,
                     help="deprecated; locks are never automatically taken over")
    run.add_argument("--show-data", action="store_true", help="print the items kept (2,000 chars each)")
    args = parser.parse_args(argv)
    args.params = {}
    return args


def _main(argv=None):
    args = parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        grains = load_grains(args.grains, args.only)
        state_dir = check_state_dir(args.state) if args.state else None
        if args.send and state_dir is None:
            raise GrainError("--send writes a trace and holds a lock: pass --state <dir outside the repo>")
        for pair in args.param:
            if "=" not in pair:
                raise GrainError("--param: name=value (got %r)" % pair)
            name, value = pair.split("=", 1)
            args.params[name] = value
    except GrainError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return EXIT_UNLOADABLE
    try:
        fingerprints = load_fingerprints(state_dir / "fingerprints.json") if state_dir else {}
    except GrainError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return EXIT_UNLOADABLE
    sha, dirty = git_sha()
    client = None
    if args.send:
        key = os.environ.get(args.key_env, "") if args.key_env else ""
        client = Door(base=args.base, key=key, probe=bool(args.probe or args.measure),
                      timeout=args.timeout, metrics_url=None if args.metrics.lower() == "none" else args.metrics)
    ctx = {"client": client, "state_dir": state_dir, "fingerprints": fingerprints,
           "runner": default_runner, "sha": sha, "dirty": dirty}
    code = 0
    for path, grain in grains:
        line = run_pass(grain, path, args, ctx)
        print(json.dumps(line, ensure_ascii=False))
        code = max(code, STATUS_EXIT[line["status"]])
        if args.send:
            ledger_append(state_dir / "grains.jsonl", line)
            if line["status"] == "ok":
                fingerprints[grain["name"]] = {"fingerprint": line["fingerprint"], "at": line["at"]}
    if args.send:
        save_json(state_dir / "fingerprints.json", fingerprints)
    return code


def main(argv=None):
    args = parse_args(argv)
    if not args.send or not args.state:
        return _main(argv)
    try:
        state = check_state_dir(args.state)
        lock = state / "locks" / ".state.lock"
        acquired, holder = acquire_lock(lock, args.stale_lock_min)
        if not acquired:
            print(json.dumps({"error": "state locked", "holder": holder}, ensure_ascii=False), file=sys.stderr)
            return EXIT_UNLOADABLE
    except (OSError, GrainError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return EXIT_UNLOADABLE
    try:
        return _main(argv)
    finally:
        release_lock(lock, holder)


if __name__ == "__main__":
    sys.exit(main())
