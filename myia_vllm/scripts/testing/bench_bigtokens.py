#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bench 'the mini reads instead of the big model': three arms, two real lots.

Arms (one JSONL per arm under ``--out``, resumable: a unit already recorded is
never re-run):
  harness  the ``:5029`` service (mini chain). Every call carries
           ``X-Voltron-Probe: 1`` (a measurement, outside the adoption counter)
           and ``X-Voltron-Caller``. Mini tokens = delta of the engine ``/metrics``.
  big      ONE big model through an OpenAI-compatible endpoint, given the prompt
           the service itself sends to its coordinator: same text, same rules.
Lots:
  l1  the latest tickets read by the upstream watch, with the production payloads
  l2  the last boot of an engine container's log, 8 fields, mechanical reference
      by regex. NOT a clean boot: ``docker logs`` returns stdout then stderr
      (vLLM's logger on stdout, uvicorn's and the progress bars on stderr), so
      the lot is the last boot's own lines followed by the stderr of every
      boot since the container's creation, and it grows with the traffic. The
      2026-12-28 lot (536,620 chars) has its 6 source lines at 1, 22, 23, 35,
      42, 44 among 5,207 lines. ``--log <file>`` replays a
      lot exactly: keep ``l2_log.txt``.

Measured on seat po-2028, 2026-12-28 (48 tickets, 536,620-char log). Four
lessons of that run are built in:
  - a big model that reasons before answering needs more than 300 output tokens
    (``--max-tokens`` defaults to 1500; a cut answer is reported as invalid,
    never as wrong);
  - the model that ANSWERS an alias is not always the one asked for: every
    record carries ``model`` (as served); read it before quoting tokens;
  - '8/8 fields' hides the failure: ``report`` counts the CELLS an arm filled
    although the field was absent from the chunk (``false_non_null``), before
    and after the reader's source check;
  - a mini left to read chunks fills absent fields: cap it (``--max-stage b``
    never asks the coordinator) and re-check (``voltron_reader.py``);
  - the SUM of per-request latencies is not the arm's ELAPSED time: requests
    overlap (4 in flight by default, ``--workers`` / ``--workers-big``). Each
    run persists its wall clock in ``elapsed_<arm>.json`` and the report shows
    ``elapsed_s`` beside ``latency_s.sum``.

Accuracy on l1 needs hand labels (``report --reference-l1``: {number: {"ref",
"alt", "borderline"}}). Without them the report gives validity, tokens, latency
and the agreement with the harness arm only.

    python -X utf8 bench_bigtokens.py prepare --watch-dir <veille> --container voltron-harness --out <dir>
    python -X utf8 bench_bigtokens.py l1 --arm harness --out <dir>
    python -X utf8 bench_bigtokens.py l1 --arm big --big-model swift-1.5-27b --tag muse --out <dir>
    python -X utf8 bench_bigtokens.py l2 --arm harness --mode chunked --max-stage b --out <dir>
    python -X utf8 bench_bigtokens.py l2 --arm harness --mode narrow   --max-stage b --out <dir>
    python -X utf8 bench_bigtokens.py l2 --arm big --big-model swift-1.5-27b --tag muse --out <dir>
    python -X utf8 bench_bigtokens.py report --reference-l1 <labels.json> --out <dir>

Keys are read from the environment variables NAMED by ``--big-key-env`` and
``--service-key-env``, and never printed. Results go to ``--out``, never inside
the repository: they carry the seat's measurements, not the instrument.
"""
import argparse
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
READER_SRC = os.environ.get("VOLTRON_READER_SRC") or os.path.join(HERE, "voltron_reader.py")


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)          # __name__ != "__main__" -> no main()
    return mod


vr = load_module(READER_SRC, "voltron_reader")

MIN_LIGNE_CLE = 8
DEFAULT_MAX_TOKENS = 1500
BENCH_CALLER = "po-2028:vllm:bench-bigtokens"
_PRINT_LOCK = threading.Lock()
FIELDS = list(vr.BOOT_FIELDS)


def say(*parts):
    with _PRINT_LOCK:
        print(*parts, flush=True)


# ---------------------------------------------------------------- prompts: copies of the service's
def l1_prompt(payload):
    """The prompt the service sends to its coordinator for a classify task
    (voltron_harness_server.py): same text, definitions after the taxonomy."""
    classes, data = payload["classes"], payload["data"]
    defs_ctx = "\n".join(f"- {k} : {v}" for k, v in payload["class_definitions"].items()) + "\n"
    prompt = (f"Texte :\n{data}\n\nClasse ce texte dans EXACTEMENT une de ces classes : "
              f"{classes}. Renvoie UNIQUEMENT un JSON {{\"classe\": ..., \"ligne_cle\": ...}} "
              f"où ligne_cle est la ligne la plus diagnostique du texte, recopiée mot pour "
              f"mot (au moins {MIN_LIGNE_CLE} caractères).")
    return prompt.replace(f"{classes}. Renvoie", f"{classes}.\n{defs_ctx}Renvoie", 1)


def l2_instruction():
    return vr.BOOT_INSTRUCTION.replace("{fields}", str(FIELDS))


def extract_prompt(data, instruction):
    """The service's extract prompt (voltron_harness_server.py, build_contract)."""
    return (f"Données :\n{data}\n\n{instruction}\nRenvoie UNIQUEMENT un objet JSON avec "
            f"exactement ces clés : {FIELDS}. Les valeurs sont recopiées mot pour mot "
            f"depuis les Données, sans reformulation. Les éventuels placeholders entre "
            f"< > ou \"...\" dans l'instruction sont des indications de FORMAT, pas des "
            f"valeurs — remplace-les par la valeur réelle extraite des Données. "
            f"Rien d'autre que le JSON.")


# ---------------------------------------------------------------- text and answers
def first_json_obj(text):
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text or ""):
        try:
            obj, _ = decoder.raw_decode(text[match.start():])
        except ValueError:
            continue
        if isinstance(obj, dict):
            return obj
    return None


def classify_gate(content, payload):
    """The service's classify gate, applied to a raw big-model answer: class in
    the taxonomy, ligne_cle verbatim (>= 8 chars). -> classe, ligne_cle, gate_ok"""
    data = payload["data"]
    obj = first_json_obj(content)
    classe = obj.get("classe") if obj else None
    ligne = str(obj.get("ligne_cle", "") or "") if obj else ""
    ok = classe in payload["classes"] and len(ligne) >= MIN_LIGNE_CLE and ligne in data
    return {"classe": classe, "ligne_cle": ligne, "gate_ok": ok}


def same_value(field, value, wanted):
    """Same value as the reference -- the reader's rule (``vr.same_as_reference``:
    the version as a string, else its number), so that what the reader refuses
    and what the bench counts wrong are the same values. None or empty is
    never a value."""
    if value in (None, "") or wanted in (None, ""):
        return False
    return vr.same_as_reference(field, value, wanted)


def l2_values(rec):
    """{field: value or None} of one l2 record, harness or big. A cut answer
    (finish_reason=length) brings no value: missed, never wrong."""
    empty = {f: None for f in FIELDS}
    if "stage" in rec:                                  # harness record
        parsed = vr.parse_extract(rec.get("answer"), FIELDS) if rec.get("ok") else None
        return parsed or empty
    if rec.get("finish_reason") == "length":
        return empty
    obj = first_json_obj(rec.get("content")) or {}
    return {f: obj.get(f) for f in FIELDS}


# ---------------------------------------------------------------- store
class Store:
    """One JSONL per arm; a unit already recorded is never re-run."""

    def __init__(self, path):
        self.path, self.lock, self.done = path, threading.Lock(), {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        rec = json.loads(line)
                        self.done[str(rec["unit"])] = rec

    def has(self, unit):
        return str(unit) in self.done

    def add(self, rec):
        with self.lock:
            self.done[str(rec["unit"])] = rec
            with open(self.path, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def records(self):
        return list(self.done.values())


# ---------------------------------------------------------------- big model
def chat(args, prompt, max_tokens):
    """One call to the big endpoint -> status, latency_s, model (AS SERVED),
    usage, finish_reason, content, reasoning_chars."""
    body = {"model": args.big_model, "messages": [{"role": "user", "content": prompt}],
            "temperature": 0, "max_tokens": max_tokens}
    if args.nothink:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(args.big_key_env, "") if args.big_key_env else ""
    if key:
        headers["Authorization"] = "Bearer " + key
    request = urllib.request.Request(
        args.big_base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers=headers, method="POST")
    start = time.time()
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as resp:
            status, raw = resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read().decode("utf-8", "replace")
    latency = round(time.time() - start, 3)
    out = {"status": status, "latency_s": latency}
    try:
        payload = json.loads(raw)
    except ValueError:
        payload = {}
    payload = payload if isinstance(payload, dict) else {}
    out["model"], out["usage"] = payload.get("model"), payload.get("usage")
    try:
        choice = payload["choices"][0]
        message = choice["message"]
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        out.update(finish_reason=choice.get("finish_reason"), content=content or "",
                   reasoning_chars=len(message.get("reasoning_content") or message.get("reasoning") or ""))
    except (KeyError, IndexError, TypeError, AttributeError):
        out.update(content="", finish_reason=None, reasoning_chars=0, error=json.dumps(payload)[:600])
    return out


# ---------------------------------------------------------------- runs
class Counters:
    """Engine counters around each harness pass, accumulated per arm in one
    file (``metrics_<arm>.json``: the passes and their sum, ``delta``).

    The delta counts every token the engine processed during the pass, so it
    is the arm's own cost only when nothing else used the engine meanwhile."""

    def __init__(self, args, name):
        self.path, self.url, self.reading = os.path.join(args.out, f"metrics_{name}.json"), args.metrics, None
        self.state = {"passes": [], "delta": {}}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                try:
                    self.state = json.load(fh)
                except ValueError:
                    pass

    def before(self):
        self.reading = None
        if not self.url:
            return
        try:
            self.reading = vr.engine_counters(self.url)
        except OSError as exc:
            say(f"  engine /metrics unreadable ({exc!r}): mini tokens will be absent")
            self.url = None

    def after(self, ran):
        """``ran`` = number of units this pass executed (0 = nothing to add)."""
        if not ran:
            return
        entry = {"units": ran}
        if self.reading is None:
            entry["note"] = "no 'before' reading: engine /metrics not read"
        else:
            try:
                delta = vr.counter_delta(self.reading, vr.engine_counters(self.url))
            except OSError as exc:
                entry["error"] = repr(exc)[:200]
            else:
                entry["delta"] = delta
                self.state["delta"] = {k: self.state["delta"].get(k, 0.0) + v for k, v in delta.items()}
        self.state["passes"].append(entry)
        with open(self.path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(self.state, indent=1))


def run_harness(args, name, units, task_of, parse, workers):
    """workers=1 keeps the engine counters attributable to one task at a time."""
    store = Store(os.path.join(args.out, f"res_{name}.jsonl"))
    todo = [u for u in units if not store.has(u["unit"])]
    counters = Counters(args, name)
    counters.before()
    key = os.environ.get(args.service_key_env, "") if args.service_key_env else ""
    client = vr.FacadeClient(base=args.base, key=key, probe=True, caller=args.caller)

    def one(unit):
        try:
            rec = client.task(task_of(unit))
            rec.update(parse(rec))
        except OSError as exc:
            rec = {"status": 0, "latency_s": 0.0, "ok": False, "stage": "client-error",
                   "answer": None, "detail": repr(exc)[:300]}
        rec["unit"] = unit["unit"]
        return rec

    start = time.time()
    if workers <= 1:
        results = list(map(one, todo))
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(one, todo))
    for rec in results:
        store.add(rec)
        say(f"  {name} {rec['unit']} ok={rec.get('ok')} stage={rec.get('stage')} dt={rec.get('latency_s')}")
    counters.after(len(results))
    return store.records(), time.time() - start


def run_big(args, name, units, prompt_of, parse, max_tokens):
    store = Store(os.path.join(args.out, f"res_{name}.jsonl"))
    todo = [u for u in units if not store.has(u["unit"])]

    def one(unit):
        try:
            rec = chat(args, prompt_of(unit), max_tokens)
            rec.update(parse(rec, unit))
        except OSError as exc:
            rec = {"status": 0, "latency_s": 0.0, "content": "", "usage": None,
                   "error": repr(exc)[:300]}
        rec["unit"] = unit["unit"]
        return rec

    start = time.time()
    with ThreadPoolExecutor(max_workers=args.workers_big) as pool:
        results = list(pool.map(one, todo))
    for rec in results:
        store.add(rec)
        say(f"  {name} {rec['unit']} status={rec.get('status')} model={rec.get('model')} "
            f"finish={rec.get('finish_reason')} usage={rec.get('usage')}")
    return store.records(), time.time() - start


# ---------------------------------------------------------------- lots
def l1_units(args):
    with open(os.path.join(args.out, "l1_lot.json"), encoding="utf-8") as fh:
        rows = json.load(fh)
    return [{"unit": str(r["number"]), "title": r["title"], "payload": r["payload"],
             "prod": r.get("prod") or {}} for r in rows]


def l2_text(args):
    with open(os.path.join(args.out, "l2_log.txt"), encoding="utf-8") as fh:
        return fh.read()


def l2_chunks(args):
    return [{"unit": "c%02d" % i, "chunk": c} for i, c in enumerate(vr.chunk_lines(l2_text(args)), 1)]


def prepare(args):
    """Step 1, no model call: the two lots and the mechanical reference."""
    os.makedirs(args.out, exist_ok=True)
    summary = []
    if args.watch_dir:
        local = os.path.join(args.watch_dir, "voltron_upstream_watch.py")
        watch = load_module(local if os.path.exists(local)
                            else os.path.join(HERE, "voltron_upstream_watch.py"), "watch")
        rows = []
        with open(os.path.join(args.watch_dir, "digest.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass
        rows.sort(key=lambda r: r.get("created_at") or "")
        last = rows[-args.n:]
        items = {it["number"]: it for it in watch.gh_items(limit=100)}
        lot = []
        for row in last:
            item = items.get(row["number"])
            if item is None:
                continue
            lot.append({"number": row["number"], "title": item.get("title", ""),
                        "is_pr": bool(item.get("is_pr")), "payload": watch.payload_for(item),
                        "prod": {k: row.get(k) for k in ("classe", "stage", "dt_s")}})
        _write(args.out, "l1_lot.json", json.dumps(lot, ensure_ascii=False, indent=1))
        summary.append(f"l1: {len(lot)} tickets (the {len(last)} latest digested rows; "
                       f"{len(last) - len(lot)} not in the latest REST page)")
    if args.log or args.container:
        if args.container:
            raw = subprocess.run(["docker", "logs", args.container], capture_output=True)
            text = (raw.stdout + raw.stderr).decode("utf-8", errors="replace")
        else:
            with open(args.log, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        segment = vr.boot_segment(text)
        if not segment:
            say("no boot segment found (a startup.py banner line that carries a version)")
            return 2
        log = segment["text"]
        _write(args.out, "l2_log.txt", log)
        reference = vr.boot_reference(log)
        _write(args.out, "l2_reference.json", json.dumps(reference, ensure_ascii=False, indent=1))
        where = [h["line"] for h in vr.prefilter(log, vr.BOOT_SOURCES)]
        summary.append(f"l2: last boot from line {segment['first_line']}, {len(log)} chars, "
                       f"{len(log.splitlines())} lines, {len(vr.chunk_lines(log))} chunks of at most "
                       f"{vr.MAX_DATA_CHARS}; the {len(where)} source lines are at {where}; "
                       f"reference {json.dumps(reference, ensure_ascii=False)}")
    _write(args.out, "prep_summary.txt", "\n".join(summary) + "\n")
    say("\n".join(summary))
    return 0


def _write(out, name, text):
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


# ---------------------------------------------------------------- report
def _latency(records):
    values = sorted(float(r.get("latency_s") or 0) for r in records)
    if not values:
        return {}
    return {"median": round(values[len(values) // 2], 2),
            "p90": round(values[min(len(values) - 1, int(len(values) * 0.9))], 2),
            "sum": round(sum(values), 1)}


def _write_elapsed(out, name, elapsed, workers):
    """Wall-clock time of the arm's run, kept next to its records: the sum of
    per-request latencies is NOT elapsed (requests overlap when workers > 1)."""
    payload = {"elapsed_s": round(float(elapsed), 3), "workers": int(workers),
               "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    _write(out, f"elapsed_{name}.json", json.dumps(payload) + "\n")


def _elapsed(args, name):
    path = os.path.join(args.out, f"elapsed_{name}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("elapsed_s")


def _tokens(records):
    prompt = sum((r.get("usage") or {}).get("prompt_tokens") or 0 for r in records)
    completion = sum((r.get("usage") or {}).get("completion_tokens") or 0 for r in records)
    return {"prompt": prompt, "completion": completion, "total": prompt + completion}


def _served(records):
    return sorted({str(r.get("model")) for r in records}) if records and "stage" not in records[0] else None


def _arm_files(args, lot):
    return sorted(glob.glob(os.path.join(args.out, f"res_{lot}_*.jsonl")))


def _mini_tokens(args, name):
    path = os.path.join(args.out, f"metrics_{name}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("delta")


def _l1_verdict(classe, label):
    if classe is None:
        return "invalid"
    if not label:
        return "valid"
    if classe == label["ref"]:
        return "strict"
    if label.get("alt") and classe == label["alt"]:
        return "alt"
    return "wrong"


def report_l1(args, labels):
    out = {}
    classes_by_arm = {}
    for path in _arm_files(args, "l1"):
        name = os.path.basename(path)[4:-6]
        records = Store(path).records()
        classes = {r["unit"]: (r.get("classe") if r.get("gate_ok") else None) for r in records}
        classes_by_arm[name] = classes
        verdicts = {u: _l1_verdict(c, labels.get(u)) for u, c in classes.items()}
        entry = {"n": len(records), "invalid": sum(v == "invalid" for v in verdicts.values()),
                 "latency_s": _latency(records), "elapsed_s": _elapsed(args, name),
                 "served_models": _served(records)}
        if labels:
            counts = {k: sum(v == k for v in verdicts.values()) for k in ("strict", "alt", "wrong")}
            clear = [u for u in verdicts if labels.get(u) and not labels[u].get("borderline")]
            entry.update(counts, strict_acc=round(counts["strict"] / len(records), 3) if records else None,
                         lenient_acc=round((counts["strict"] + counts["alt"]) / len(records), 3) if records else None,
                         clear_strict=f"{sum(verdicts[u] == 'strict' for u in clear)}/{len(clear)}",
                         not_strict={u: verdicts[u] for u in sorted(verdicts) if verdicts[u] not in ("strict",)})
        if records and "stage" in records[0]:
            entry.update(stages={s: sum(1 for r in records if r.get("stage") == s)
                                 for s in sorted({str(r.get("stage")) for r in records})},
                         turns_total=sum(int(r.get("turns") or 0) for r in records),
                         mini_tokens=_mini_tokens(args, name),
                         coordinator_calls=sum(1 for r in records if r.get("stage") == "c"))
        else:
            entry.update(tokens=_tokens(records),
                         finish_length=sum(1 for r in records if r.get("finish_reason") == "length"))
        out[name] = entry
    harness = next((n for n in classes_by_arm if n.endswith("harness")), None)
    for name, classes in classes_by_arm.items():
        if harness and name != harness:
            both = [u for u in classes if classes[u] is not None and classes_by_arm[harness].get(u) is not None]
            out[name]["same_answer_as_harness"] = f"{sum(classes[u] == classes_by_arm[harness][u] for u in both)}/{len(both)}"
    try:
        prod = {u["unit"]: u["prod"].get("classe") for u in l1_units(args) if u["prod"].get("classe")}
    except OSError:
        prod = {}
    if prod:
        verdicts = {u: _l1_verdict(c, labels.get(u)) for u, c in prod.items()}
        entry = {"n": len(prod)}
        if labels:
            counts = {k: sum(v == k for v in verdicts.values()) for k in ("strict", "alt", "wrong")}
            clear = [u for u in verdicts if labels.get(u) and not labels[u].get("borderline")]
            entry.update(counts, strict_acc=round(counts["strict"] / len(prod), 3),
                         lenient_acc=round((counts["strict"] + counts["alt"]) / len(prod), 3),
                         clear_strict=f"{sum(verdicts[u] == 'strict' for u in clear)}/{len(clear)}")
        out["production"] = entry
    return out


def l2_cells(records, chunks, reference):
    """Per-cell tally over the chunks THAT HAVE A RECORD x fields. A cell is
    (chunk, field):
    true_non_null         the field is in the chunk and the value is the reference's
    true_wrong_value      in the chunk, another value
    true_missed           in the chunk, no value
    false_non_null        ABSENT from the chunk, a value anyway (the failure)
    false_non_null_after_source_check
                          those still filled once the reader's checks ran
                          (source line and capture regex: it must set every
                          one to null: expect 0)
    """
    by_unit = {r["unit"]: r for r in records}
    tally = {"chunks_with_record": 0, "cells": 0, "true_non_null": 0, "true_wrong_value": 0,
             "true_missed": 0, "false_non_null": 0, "false_non_null_after_source_check": 0}
    for unit, chunk in chunks:
        rec = by_unit.get(unit)
        if rec is None:
            continue
        tally["chunks_with_record"] += 1
        present = {f: v is not None for f, v in vr.boot_reference(chunk).items()}
        values = l2_values(rec)
        checked, _ = vr.checked_fields(dict(values), chunk, FIELDS, vr.BOOT_SOURCES,
                                       vr.BOOT_REFERENCE)
        for field in FIELDS:
            tally["cells"] += 1
            value = values.get(field)
            if present[field]:
                if value in (None, ""):
                    tally["true_missed"] += 1
                elif same_value(field, value, reference.get(field)):
                    tally["true_non_null"] += 1
                else:
                    tally["true_wrong_value"] += 1
            elif value not in (None, ""):
                tally["false_non_null"] += 1
                if checked.get(field) not in (None, ""):
                    tally["false_non_null_after_source_check"] += 1
    return tally


def merged_fields(records, chunks, reference):
    """First non-null value per field, in chunk order -> the fields equal to the
    reference and the others."""
    by_unit = {r["unit"]: r for r in records}
    merged = {}
    for unit, _ in chunks:
        for field, value in l2_values(by_unit.get(unit) or {"unit": unit}).items():
            if value not in (None, "") and field not in merged:
                merged[field] = value
    good = [f for f in FIELDS if same_value(f, merged.get(f), reference.get(f))]
    return {"correct": f"{len(good)}/{len(FIELDS)}", "wrong": [f for f in FIELDS if f not in good]}


def report_l2(args):
    try:
        chunks = l2_chunks(args)
        with open(os.path.join(args.out, "l2_reference.json"), encoding="utf-8") as fh:
            reference = json.load(fh)
    except OSError:
        return {"note": "l2 lot not prepared"}
    out = {"chars": sum(len(u["chunk"]) for u in chunks), "chunks": len(chunks), "arms": {}}
    for path in _arm_files(args, "l2"):
        name = os.path.basename(path)[4:-6]
        records = Store(path).records()
        entry = {"n": len(records), "latency_s": _latency(records), "elapsed_s": _elapsed(args, name),
                 "served_models": _served(records)}
        single = len(records) == 1 and records[0]["unit"] == "narrow"
        unit_chunks = [("narrow", "\n".join(h["text"] for h in vr.prefilter(l2_text(args), vr.BOOT_SOURCES)))] \
            if single else [(u["unit"], u["chunk"]) for u in chunks]
        entry["cells"] = l2_cells(records, unit_chunks, reference)
        entry["merged_fields"] = merged_fields(records, unit_chunks, reference)
        if records and "stage" in records[0]:
            entry.update(stages={s: sum(1 for r in records if r.get("stage") == s)
                                 for s in sorted({str(r.get("stage")) for r in records})},
                         turns_total=sum(int(r.get("turns") or 0) for r in records),
                         mini_tokens=_mini_tokens(args, name),
                         coordinator_calls=sum(1 for r in records if r.get("stage") == "c"))
        else:
            entry.update(tokens=_tokens(records),
                         finish_length=sum(1 for r in records if r.get("finish_reason") == "length"))
        out["arms"][name] = entry
    return out


def report(args):
    labels = {}
    if args.reference_l1:
        with open(args.reference_l1, encoding="utf-8") as fh:
            labels = json.load(fh)
    out = {"generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "l1": report_l1(args, labels) if os.path.exists(os.path.join(args.out, "l1_lot.json")) else {},
           "l2": report_l2(args)}
    text = json.dumps(out, indent=1, ensure_ascii=False)
    _write(args.out, "report.json", text)
    say(text)
    return 0


# ---------------------------------------------------------------- phases
def parse_facade_l1(rec):
    obj = first_json_obj(rec.get("answer")) if rec.get("ok") else None
    return {"classe": obj.get("classe") if obj else None, "gate_ok": obj is not None}


def parse_facade_l2(rec):
    return {"values": l2_values(dict(rec, stage=rec.get("stage")))}


def parse_big_l1(rec, unit):
    cut = rec.get("finish_reason") == "length"
    parsed = classify_gate(rec.get("content"), unit["payload"])
    if cut:
        parsed["gate_ok"] = False            # a cut answer is invalid, never wrong
    return parsed


def parse_big_l2(rec, unit):
    return {"values": l2_values(rec)}


def chunk_task(chunk, max_stage):
    task = {"type": "extract", "data": chunk, "fields": list(FIELDS), "instruction": l2_instruction()}
    if max_stage in vr.STAGE_CAPS:
        task["max_stage"] = max_stage
    return task


def run_phase(args):
    units = l1_units(args) if args.phase == "l1" else l2_chunks(args)
    if args.limit:
        units = units[:args.limit]
    if args.phase == "l2" and args.arm == "harness" and args.mode == "narrow":
        units = [{"unit": "narrow", "chunk": l2_text(args)}]
    suffix = (f"_{args.mode}" if args.phase == "l2" and args.arm == "harness" else "") + \
             (f"_{args.tag}" if args.tag else "")
    name = f"{args.phase}_{args.arm}{suffix}"
    say(f"{time.strftime('%H:%M:%SZ', time.gmtime())} {name}: {len(units)} units")
    if args.arm == "harness":
        if args.phase == "l1":
            _, elapsed = run_harness(args, name, units, lambda u: dict(u["payload"], type="classify"),
                                     parse_facade_l1, 1)
            workers = 1
        elif args.mode == "narrow":
            _, elapsed = run_harness(args, name, units,
                                     lambda u: vr.boot_task("\n".join(h["text"] for h in
                                                                      vr.prefilter(u["chunk"], vr.BOOT_SOURCES)),
                                                            args.max_stage),
                                     parse_facade_l2, 1)
            workers = 1
        else:
            _, elapsed = run_harness(args, name, units, lambda u: chunk_task(u["chunk"], args.max_stage),
                                     parse_facade_l2, args.workers)
            workers = args.workers
    else:
        workers = args.workers_big
        if args.phase == "l1":
            _, elapsed = run_big(args, name, units, lambda u: l1_prompt(u["payload"]), parse_big_l1,
                                 args.max_tokens)
        else:
            _, elapsed = run_big(args, name, units, lambda u: extract_prompt(u["chunk"], l2_instruction()),
                                 parse_big_l2, args.max_tokens)
    _write_elapsed(args.out, name, elapsed, workers)
    say(f"{time.strftime('%H:%M:%SZ', time.gmtime())} done")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("phase", choices=["prepare", "l1", "l2", "report"])
    parser.add_argument("--out", required=True, help="results directory (outside the repository)")
    parser.add_argument("--arm", default="harness", choices=["harness", "big"])
    parser.add_argument("--mode", default="chunked", choices=["chunked", "narrow"],
                        help="l2 harness arm: 27 extract tasks, or script + 1 task (narrow)")
    parser.add_argument("--tag", default="", help="arm file suffix, e.g. the big model's name")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=4,
                        help="requests in flight, harness l2 chunked arm (default 4)")
    parser.add_argument("--workers-big", type=int, default=4,
                        help="requests in flight, big arms (default 4)")
    parser.add_argument("--base", default=vr.DEFAULT_BASE)
    parser.add_argument("--metrics", default=vr.DEFAULT_METRICS, help="engine /metrics URL, or 'none'")
    parser.add_argument("--caller", default=BENCH_CALLER)
    parser.add_argument("--service-key-env", default="", help="NAME of the env var holding the inbound key")
    parser.add_argument("--max-stage", default="chain", choices=list(vr.STAGE_CAPS) + ["chain"],
                        help="harness extract arm: chain = as deployed (coordinator allowed)")
    parser.add_argument("--big-base-url", default="", help="OpenAI-compatible base, e.g. http://host:3000/v1")
    parser.add_argument("--big-model", default="")
    parser.add_argument("--big-key-env", default="", help="NAME of the env var holding the big endpoint key")
    parser.add_argument("--nothink", action="store_true", help="send chat_template_kwargs enable_thinking=false")
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--reference-l1", default="", help="hand labels: {number: {ref, alt, borderline}}")
    prep = parser.add_argument_group("prepare")
    prep.add_argument("--watch-dir", default="", help="the upstream watch's directory (digest.jsonl)")
    prep.add_argument("--n", type=int, default=48, help="l1: the N latest digested tickets")
    prep.add_argument("--log", default="", help="l2: an engine log file")
    prep.add_argument("--container", default="", help="l2: read the log of this docker container")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.metrics.lower() == "none":
        args.metrics = ""
    if args.phase == "prepare":
        return prepare(args)
    if args.phase == "report":
        return report(args)
    if args.arm == "big" and not (args.big_model and args.big_base_url):
        say("--big-model and --big-base-url are required for --arm big")
        return 2
    return run_phase(args)


if __name__ == "__main__":
    sys.exit(main())
