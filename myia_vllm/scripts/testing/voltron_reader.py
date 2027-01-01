#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Voltron reader: a script narrows, the mini copies the field, a script checks.

A long text (an engine log, a REST artefact) is not handed to a big model. A
script keeps the few lines that can carry the wanted fields, the local mini of
the ``:5029`` service copies the values out of them (contract ``extract``:
verbatim, gated), and the caller re-checks every value against ITS OWN source
line. The chain's coordinator (the big model) is not asked: the task carries
``max_stage: "b"`` unless the caller lifts the cap.

Why the caller re-checks (measured on the seat po-2028, 2026-12-28, with
``bench_bigtokens.py``): the service gate verifies that a value FIGURES in the
data, not that it comes from the right line. Left to read a boot log chunk by
chunk, the mini filled absent fields with numbers copied from other lines and
the gate accepted them: 113 of 216 cells on that run (two big models reading
the same chunks: 5 and 1). With a source pattern per field, this script's
check refuses every one of them: re-scored offline on the records of that
run, 119 of 119 false cells set to null, 0 of 24 correct values lost.

What it costs, same run (536,620-char boot log, 8 fields):
  big model, whole log in 27 chunks      223,717 tokens (Muse), 230,566 (MiniMax)
  mini chain, 27 extract tasks           395,572 + 4,180 mini tokens, 1 coordinator call
  script keeps 6 lines + 1 extract task      654 + 115 mini tokens, 0 big-model token
  capture regexes alone                        0 model token (this is the reference)

So: when a capture regex can be written, write it. The reader is for fields
whose LINE is easy to recognise and whose value is not (unit to convert, one
of several spellings, free text to copy).

Limits, not covered: a field with several source lines in the text sent is
read from whichever line the mini picks (the check only asks that the value
be on A source line of its own field) -- narrow the text first; and the
service's gate being presence-based, this script's re-check is what refuses
a value copied from another line, so do not use the mini's answer without it.

Two fields can share one source line (``Model loading took 7.21 GiB memory
and 88.70 seconds`` carries the memory and the seconds): the source check
alone accepts them swapped (found in review of #1025). Where a capture regex
reads something on the field's source lines, the value must be the same as
what it read -- by the bench's rule (``same_as_reference``: the version as a
string, anything else by its number; ``3.85 GiB`` ~ ``3.85``; a capture that
holds no number at all, as a string -- the grains launcher reads such
fields, ``voltron_grains.py``). A line the regex does not know gives no
verdict here; the other checks decide.

``boot`` reads the LAST boot of the log (the last ``startup.py`` banner that
carries a version to the 'Application startup complete' that follows it; a
container's log keeps every boot since its creation), or the whole text when
no banner is found.

Usage:
    python -I voltron_reader.py narrow --log boot.log --pattern "KV cache size" --pattern version
    python -I voltron_reader.py boot --log boot.log                  # JSON on stdout
    python -I voltron_reader.py boot --log - --max-stage chain < boot.log

Exit codes (``boot``): 0 = read and checked ; 1 = the service was not reached
or answered an HTTP error ; 2 = refused by the service, or a value failed the
check (they are listed under ``problems`` and set to null) ; 3 = nothing to
read (no source line, or too many: narrow the text).

The inbound key is read from the environment variable NAMED by ``--key-env``
and never printed. Loopback calls need no key. Results carry the seat's
measurements: they belong outside the repository.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

MAX_DATA_CHARS = 20000          # the service's own limit for ``extract`` data
DEFAULT_BASE = "http://127.0.0.1:5029"
DEFAULT_METRICS = "http://127.0.0.1:5028/metrics"
CALLER_HEADER = "X-Voltron-Caller"
KEY_HEADER = "X-Voltron-Key"
PROBE_HEADER = "X-Voltron-Probe"
STAGE_CAPS = ("a", "b")         # max_stage of the service; "chain" = no cap
DEFAULT_CALLER = "voltron-reader"

# ---------------------------------------------------------------- boot log grain
BOOT_FIELDS = ["version", "kv_cache_tokens", "max_concurrency", "weights_load_seconds",
               "model_load_memory", "model_load_seconds", "graph_capture_memory",
               "init_engine_seconds"]
# Per field: the line that can carry it. Finding a line is easy to write;
# getting the value out of it is the mini's part. Two pairs share a line.
BOOT_SOURCES = {
    "version": r"\bversion\s+\d",
    "kv_cache_tokens": r"GPU KV cache size",
    "max_concurrency": r"Maximum concurrency for",
    "weights_load_seconds": r"Loading weights took",
    "model_load_memory": r"Model loading took",
    "model_load_seconds": r"Model loading took",
    "graph_capture_memory": r"Graph capturing finished",
    "init_engine_seconds": r"init engine \(profile",
}
# The same fields, captured by regex over the WHOLE text: the mechanical
# reference of the bench, and the zero-token answer where they apply.
BOOT_REFERENCE = {
    "version": r"version\s+(\d[0-9A-Za-z.+]+)",
    "kv_cache_tokens": r"GPU KV cache size:\s*([\d,]+)\s*tokens",
    "max_concurrency": r"Maximum concurrency for [\d,]+ tokens per request:\s*([\d.]+x)",
    "weights_load_seconds": r"Loading weights took ([\d.]+) seconds",
    "model_load_memory": r"Model loading took ([\d.]+ GiB)",
    "model_load_seconds": r"Model loading took [\d.]+ GiB memory and ([\d.]+) seconds",
    "graph_capture_memory": r"Graph capturing finished in [\d.]+ secs, took ([\d.]+ GiB)",
    "init_engine_seconds": r"init engine \(profile, create kv cache, warmup model\) took ([\d.]+) s",
}
# The instruction sent with the boot task (measured as is on 2026-12-28).
BOOT_INSTRUCTION = (
    "Extrais les champs suivants des Données : {fields}. "
    "version = la version de vLLM annoncée au démarrage ; "
    "kv_cache_tokens = la taille du cache KV du GPU en jetons, telle qu'elle est écrite ; "
    "max_concurrency = la concurrence maximum pour une requête, telle qu'elle est écrite ; "
    "weights_load_seconds = le temps de chargement des poids ; "
    "model_load_memory = la mémoire prise par le chargement du modèle, telle qu'elle est écrite ; "
    "model_load_seconds = la durée du chargement du modèle ; "
    "graph_capture_memory = la mémoire prise par la capture des graphes, telle qu'elle est écrite ; "
    "init_engine_seconds = la durée d'initialisation du moteur. "
    "Si un champ ne figure pas dans ces Données, mets null.")

EXIT_OK, EXIT_SERVICE, EXIT_UNTRUSTED, EXIT_NOTHING = 0, 1, 2, 3


# ---------------------------------------------------------------- text
def chunk_lines(text, max_chars=MAX_DATA_CHARS):
    """Chunks of at most ``max_chars`` chars, cut on line boundaries. A single
    line over the limit is hard-split."""
    chunks, cur = [], ""
    for line in text.split("\n"):
        while len(line) > max_chars:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(line[:max_chars])
            line = line[max_chars:]
        if not cur:
            cur = line
        elif len(cur) + 1 + len(line) <= max_chars:
            cur += "\n" + line
        else:
            chunks.append(cur)
            cur = line
    if cur:
        chunks.append(cur)
    return chunks


def prefilter(text, sources):
    """Lines of ``text`` matching at least one source pattern.

    ``sources`` maps a name to one regex or a list of regexes. Returns
    ``[{"line": 1-based number, "text": line, "fields": [names]}]`` in text
    order: the line number is the provenance of what will be read.
    """
    pats = [(name, [re.compile(p) for p in (pat if isinstance(pat, (list, tuple)) else [pat])])
            for name, pat in sources.items()]
    hits = []
    for number, line in enumerate(text.split("\n"), 1):
        names = [name for name, compiled in pats if any(p.search(line) for p in compiled)]
        if names:
            hits.append({"line": number, "text": line, "fields": names})
    return hits


def boot_reference(text):
    """The boot fields captured by regex over the whole text (None if absent)."""
    out = {}
    for field, pattern in BOOT_REFERENCE.items():
        match = re.search(pattern, text)
        out[field] = match.group(1) if match else None
    return out


# ---------------------------------------------------------------- checks
_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def numbers_in(text):
    """Every number written in ``text`` (thousands separators removed)."""
    out = set()
    for match in _NUMBER.finditer(text):
        try:
            out.add(float(match.group(0).replace(",", "")))
        except ValueError:
            pass
    return out


def as_number(value):
    """``value`` as a float when it is one (a number, or a string holding one)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = _NUMBER.search(value)
        if match:
            try:
                return float(match.group(0).replace(",", ""))
            except ValueError:
                return None
    return None


def extract_gate(values, data, fields):
    """Client-side re-check of an extract answer (simpler than the service's):
    exactly the keys asked; a string is copied from the data; a number exists
    in the data. Returns the list of problems (empty = clean)."""
    problems = []
    missing = [f for f in fields if f not in values]
    extra = [k for k in values if k not in fields]
    if missing:
        problems.append("missing keys %s" % missing)
    if extra:
        problems.append("extra keys %s" % extra)
    numbers = None
    for field in fields:
        value = values.get(field)
        if value is None:
            continue
        if isinstance(value, str):
            if value and value not in data:
                problems.append("%s: not copied from the data" % field)
        elif isinstance(value, bool):
            problems.append("%s: neither string, number nor null" % field)
        elif isinstance(value, (int, float)):
            if numbers is None:
                numbers = numbers_in(data)
            if float(value) not in numbers:
                problems.append("%s: number absent from the data" % field)
        else:
            problems.append("%s: neither string, number nor null" % field)
    return problems


def source_check(values, data, sources):
    """{field: problem} for every non-null value that does not come from a line
    carrying ITS OWN field. Empty dict = every value is on a source line."""
    hits = prefilter(data, sources)
    problems = {}
    for field in sources:
        value = values.get(field)
        if value is None:
            continue
        lines = [hit["text"] for hit in hits if field in hit["fields"]]
        if not lines:
            problems[field] = "no source line in the data"
            continue
        ok = isinstance(value, str) and bool(value) and any(value in line for line in lines)
        if not ok:
            number = as_number(value)                # None for a bool, a list...
            ok = number is not None and any(number in numbers_in(line) for line in lines)
        if not ok:
            problems[field] = "value not on a source line of its own"
    return problems


def same_as_reference(field, value, reference):
    """Same value as ``reference`` (what the capture regex read): the version
    as a string (a leading ``v`` tolerated), anything else by its number
    (``3.85 GiB`` ~ ``3.85``, ``111542`` ~ ``111,542``); a capture that holds
    no number at all (a name, a path) as a string. The bench scores with
    this rule: a value it refuses here is one the bench counts wrong."""
    if field == "version":
        return str(value).strip().lstrip("v") == str(reference).strip().lstrip("v")
    # Numeric comparison is appropriate for quantities, not identifiers that
    # happen to contain digits (paths, model names, commit IDs).
    numeric_reference = isinstance(reference, (int, float)) and not isinstance(reference, bool)
    if isinstance(reference, str):
        numeric_reference = bool(re.fullmatch(
            r"\s*[+-]?[\d,]+(?:\.\d+)?(?:\s*(?:x|GiB|MiB|GB|MB|seconds|second|s|tokens))?\s*",
            reference, re.IGNORECASE))
    if not numeric_reference:
        return isinstance(value, str) and value.strip() == str(reference).strip()
    number = as_number(value)
    return number is not None and number == as_number(reference)


def reference_check(values, data, sources, reference):
    """{field: problem} for every non-null value that differs from what the
    capture regex of ITS OWN field reads on a source line of that field.

    The source check asks that a value be on the line of its field; two fields
    can share that line and a swap then passes it. Where the capture regex
    reads something on the field's source lines, the value must be the same.
    Nothing captured (a format the regex does not know): no verdict here."""
    hits = prefilter(data, sources)
    problems = {}
    for field, pattern in reference.items():
        value = values.get(field)
        if value is None or value == "":
            continue
        lines = [hit["text"] for hit in hits if field in hit["fields"]]
        captures = [match.group(1) for line in lines for match in re.finditer(pattern, line)]
        if captures and not any(same_as_reference(field, value, c) for c in captures):
            problems[field] = "value differs from what its capture regex reads on its line"
    return problems


def checked_fields(values, data, fields, sources, reference):
    """``values`` with every field that fails a check set to null; the problems,
    at most one per field (the first one met). ``reference``: the capture
    regex per field (``{}`` when none is known), see ``reference_check``.

    An empty string counts as null: the service gate lets it through (it is in
    any data), it means "not found"."""
    for name in list(values):
        if values[name] == "":
            values[name] = None
    problems = extract_gate(values, data, fields)
    refused = {p.split(":", 1)[0] for p in problems if ":" in p}
    found = source_check(values, data, sources)
    if reference:
        for field, why in reference_check(values, data, sources, reference).items():
            found.setdefault(field, why)
    for field, why in found.items():
        if field not in refused:
            problems.append("%s: %s" % (field, why))
        refused.add(field)
    for field in refused:
        if field in values:
            values[field] = None
    return values, problems


def boot_segment(text):
    """``{"text": the last boot of an engine log, "first_line": its 1-based
    line number in ``text``}``, or None when no banner line is found.

    A container's log keeps every boot since its creation (26 on the seat's).
    A boot runs from its banner (a ``startup.py`` line that carries a
    version) to the 'Application startup complete' that follows it, or to
    the end of the text when the boot is not finished."""
    lines = text.splitlines()
    banners = [i for i, line in enumerate(lines) if re.search(r"\[startup\.py:\d+\].*version\s+\d", line)]
    if not banners:
        return None
    start = banners[-1]
    ends = [i for i in range(start + 1, len(lines)) if "Application startup complete" in lines[i]]
    return {"text": "\n".join(lines[start:(ends[-1] + 1 if ends else len(lines))]) + "\n",
            "first_line": start + 1}


# ---------------------------------------------------------------- service
class FacadeClient:
    """One door to the ``:5029`` service: ``POST /v1/task``."""

    def __init__(self, base=DEFAULT_BASE, key="", caller=DEFAULT_CALLER, probe=False,
                 timeout=900, metrics_url=DEFAULT_METRICS, opener=None):
        self.base = base.rstrip("/")
        self.key = key
        self.caller = caller
        self.probe = probe
        self.timeout = timeout
        self.metrics_url = metrics_url
        # opener(request, timeout) -> context manager with .status and .read()
        self._open = opener or urllib.request.urlopen

    def headers(self):
        out = {"Content-Type": "application/json", CALLER_HEADER: self.caller}
        if self.probe:
            out[PROBE_HEADER] = "1"
        if self.key:
            out[KEY_HEADER] = self.key
        return out

    def task(self, task):
        """-> {status, latency_s, ok, stage, answer, detail, turns, dt_s}."""
        body = json.dumps(task, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(self.base + "/v1/task", data=body,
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
        out = {"status": status, "latency_s": latency}
        for name in ("ok", "stage", "answer", "detail", "turns", "dt_s"):
            out[name] = payload.get(name) if isinstance(payload, dict) else None
        return out


def engine_counters(url=DEFAULT_METRICS):
    """The engine's token counters (``/metrics``): prompt, generated, cached,
    requests. Raises when the engine is not reachable: the caller decides."""
    with urllib.request.urlopen(url, timeout=30) as resp:
        body = resp.read().decode("utf-8", "replace")
    out = {}
    for line in body.splitlines():
        match = re.match(r"^vllm:(\w+)\{[^}]*\}\s+([\d.eE+]+)$", line)
        if not match:
            continue
        name, value = match.group(1), float(match.group(2))
        if name in ("prompt_tokens_total", "generation_tokens_total", "prompt_tokens_cached_total"):
            out[name] = value
        elif name == "request_success_total":
            out["requests_ok"] = out.get("requests_ok", 0.0) + value
    return out


def counter_delta(before, after):
    return {name: after.get(name, 0.0) - before.get(name, 0.0) for name in after}


# ---------------------------------------------------------------- boot grain
def boot_task(data, max_stage="b"):
    """The ``extract`` task for a text of source lines."""
    task = {"type": "extract", "data": data, "fields": list(BOOT_FIELDS),
            "instruction": BOOT_INSTRUCTION.replace("{fields}", str(BOOT_FIELDS))}
    if max_stage in STAGE_CAPS:
        task["max_stage"] = max_stage
    return task


def parse_extract(answer, fields):
    """The service's (gated) answer as {field: value or None}; None if unreadable."""
    try:
        obj = json.loads(answer or "")
    except ValueError:
        return None
    if not isinstance(obj, dict):
        return None
    return {field: obj.get(field) for field in fields}


def read_boot_fields(client, log_text, max_stage="b"):
    """Read the boot fields of ``log_text``: keep the last boot, narrow by
    script, one ``extract`` task on the kept lines, re-check every value
    against its source line. ``lines`` are numbered in ``log_text``."""
    segment = boot_segment(log_text)
    text, offset = (segment["text"], segment["first_line"] - 1) if segment else (log_text, 0)
    hits = prefilter(text, BOOT_SOURCES)
    data = "\n".join(hit["text"] for hit in hits)
    out = {"source_lines": len(hits), "data_chars": len(data),
           "lines": [hit["line"] + offset for hit in hits], "fields": {f: None for f in BOOT_FIELDS},
           "problems": [], "stage": None, "mini_tokens": None, "exit": EXIT_NOTHING}
    if not hits or len(data) > MAX_DATA_CHARS:
        out["problems"].append("no source line in the text" if not hits else
                               "source lines exceed %d chars: narrow the text" % MAX_DATA_CHARS)
        return out
    before = None
    if client.metrics_url:
        try:
            before = engine_counters(client.metrics_url)
        except OSError as exc:
            out["metrics_error"] = repr(exc)[:200]
    res = client.task(boot_task(data, max_stage))
    out.update(status=res["status"], latency_s=res["latency_s"], stage=res["stage"],
               detail=res["detail"])
    if before is not None:
        try:
            out["mini_tokens"] = counter_delta(before, engine_counters(client.metrics_url))
        except OSError as exc:
            out["metrics_error"] = repr(exc)[:200]
    if res["status"] != 200:
        out["problems"].append("service answered HTTP %s" % res["status"])
        out["exit"] = EXIT_SERVICE
        return out
    if not res["ok"]:
        out["problems"].append("refused by the service: %s" % (res["detail"] or "")[:300])
        out["exit"] = EXIT_UNTRUSTED
        return out
    values = parse_extract(res["answer"], BOOT_FIELDS)
    if values is None:
        out["problems"].append("answer is not a JSON object")
        out["exit"] = EXIT_UNTRUSTED
        return out
    out["fields"], out["problems"] = checked_fields(values, data, BOOT_FIELDS, BOOT_SOURCES,
                                                    BOOT_REFERENCE)
    out["exit"] = EXIT_OK if not out["problems"] else EXIT_UNTRUSTED
    return out


# ---------------------------------------------------------------- CLI
def _read_text(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    narrow = sub.add_parser("narrow", help="script only: the lines that can carry the fields")
    narrow.add_argument("--log", required=True, help="text file, or - for stdin")
    narrow.add_argument("--pattern", action="append", default=[],
                        help="regex a line must match (repeatable; default: the boot sources)")
    boot = sub.add_parser("boot", help="read the boot fields through :5029")
    boot.add_argument("--log", required=True, help="text file, or - for stdin")
    boot.add_argument("--base", default=DEFAULT_BASE)
    boot.add_argument("--max-stage", default="b", choices=list(STAGE_CAPS) + ["chain"],
                      help="a = local mini only (default b = + second reader, never the coordinator)")
    boot.add_argument("--caller", default=os.environ.get("VOLTRON_CALLER") or DEFAULT_CALLER,
                      help="name the call is counted under (X-Voltron-Caller)")
    boot.add_argument("--key-env", default="", help="NAME of the environment variable holding "
                                                   "the inbound key (needed off loopback)")
    boot.add_argument("--probe", action="store_true", help="run outside the adoption counter")
    boot.add_argument("--metrics", default=DEFAULT_METRICS, help="engine /metrics URL, or none")
    boot.add_argument("--timeout", type=int, default=900, help="seconds before one call is given up")
    args = parser.parse_args(argv)
    text = _read_text(args.log)
    if args.cmd == "narrow":
        sources = BOOT_SOURCES if not args.pattern else {"line": args.pattern}
        hits = prefilter(text, sources)
        for hit in hits:
            print("%d\t%s" % (hit["line"], hit["text"]))
        return 0 if hits else EXIT_NOTHING
    key = os.environ.get(args.key_env, "") if args.key_env else ""
    client = FacadeClient(base=args.base, key=key, caller=args.caller, probe=args.probe,
                          timeout=args.timeout,
                          metrics_url=None if args.metrics.lower() == "none" else args.metrics)
    try:
        out = read_boot_fields(client, text, max_stage=args.max_stage)
    except OSError as exc:
        out = {"fields": {f: None for f in BOOT_FIELDS}, "problems": [repr(exc)[:300]],
               "exit": EXIT_SERVICE}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out["exit"]


if __name__ == "__main__":
    sys.exit(main())
