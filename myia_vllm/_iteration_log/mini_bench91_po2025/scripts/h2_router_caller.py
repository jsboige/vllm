#!/usr/bin/env python
"""H2 router caller: one classify task per call, through the hub, on the 91 frozen-bench items.

Written BEFORE the first call of the pass, as the pre-registration demands
(../preregistrations/PREREGISTRATION-H2-routeur-trio.md, section "Objects pinned at
registration"): its sha256 goes into addendum A1, beside the probe reply.

The texts, the class definitions and the class parser are those of
`myia_vllm/scripts/testing/voltron_router_run.py` (sha256 pinned in the fiche); the
bench is `myia_vllm/scripts/testing/bench/mech_bench_v3c_20261203.py`.

Route: the hub's OpenAI route (`/v1/chat/completions`), model `voltron-harness@voltron-harness`,
one task per call (the facade refuses an array on this route). The key is read from this seat's
untracked `.env` at launch and never printed; no key is asked from another seat, no LAN call.

Usage (python -I):
    python -I h2_router_caller.py --probe                     # 3 items (code, qa, niah)
    python -I h2_router_caller.py --arm a --out results-a     # the 91 calls of the primary arm
    python -I h2_router_caller.py --arm b --out results-b     # the 91 calls of the secondary arm

The results are written as JSONL (one record per item, kept as they come) and as a JSON list
in the format `h2_route_score.py --router` reads: `id`, `section`, `gated`, `predicted`,
`stage`, `draft`, `detail` (160 characters). Never a key.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
ROUTER_RUN = os.path.join(REPO, "myia_vllm", "scripts", "testing", "voltron_router_run.py")
BENCH = os.path.join(REPO, "myia_vllm", "scripts", "testing", "bench", "mech_bench_v3c_20261203.py")

HUB_BASE = "http://127.0.0.1:3000/v1"
HUB_MODEL = "voltron-harness@voltron-harness"
ENV_FILE = os.path.join(REPO, "myia_vllm", ".env")
CUT_LENGTH = 8000


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def hub_key(path):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if line.startswith("MT_HUB_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("MT_HUB_API_KEY absent from %s" % path)


def one_call(text, classes, definitions, max_stage, key, probe=False, timeout=180):
    """One classify task through the hub. Returns (status, parsed_result_or_error_text)."""
    task = {"type": "classify", "data": text, "classes": classes,
            "class_definitions": definitions, "max_stage": max_stage}
    body = {"model": HUB_MODEL, "stream": False,
            "messages": [{"role": "user", "content": json.dumps(task, ensure_ascii=False)}]}
    headers = {"Content-Type": "application/json; charset=utf-8",
               "Authorization": "Bearer " + key,
               "User-Agent": "po2025-vllm-h2/1.0",
               "X-Voltron-Caller": "po2025-vllm-h2"}
    if probe:
        headers["X-Voltron-Probe"] = "1"
    request = urllib.request.Request(HUB_BASE + "/chat/completions",
                                     data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                     headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            raw = reply.read().decode("utf-8", "replace")
            status = reply.status
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")[:400]
    except Exception as error:                      # transport: the hub restarting cuts the calls
        return 0, "transport: %s" % type(error).__name__
    try:
        envelope = json.loads(raw)
    except ValueError:
        return status, "unparsable envelope: %s" % raw[:200]
    try:
        content = envelope["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return status, "no choice in the envelope: %s" % json.dumps(envelope, ensure_ascii=False)[:300]
    if isinstance(content, str):
        try:
            return status, json.loads(content)
        except ValueError:
            return status, {"answer": content, "stage": None, "ok": None}
    return status, content


def cut(text, limit=CUT_LENGTH):
    half = limit // 2
    return text[:half] + "\n[...]\n" + text[-half:]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--arm", choices=["a", "b"], help="the stage cap of the arm: a or b")
    parser.add_argument("--probe", action="store_true", help="three items: one code, one qa, one niah")
    parser.add_argument("--out", help="base name of the results files (without extension)")
    parser.add_argument("--limit", type=int, help="stop after N calls (a trial run)")
    parser.add_argument("--env-file", default=ENV_FILE)
    args = parser.parse_args()
    if not args.probe and not args.arm:
        parser.error("give --arm a|b or --probe")

    router_run = load_module(ROUTER_RUN, "voltron_router_run")
    bench = load_module(BENCH, "frozen_bench")
    tasks = router_run.build_tasks(bench)
    by_section = {}
    for task in tasks:
        by_section.setdefault(task["section"], []).append(task)

    key = hub_key(args.env_file)
    print("hub key read from %s: len=%d (not printed)" % (args.env_file, len(key)))
    print("bench items: %d %s; model=%s; hub=%s" % (
        len(tasks), {s: len(v) for s, v in sorted(by_section.items())}, HUB_MODEL, HUB_BASE))

    if args.probe:
        probe_stage = args.arm or "a"
        picked = [by_section["code"][0], by_section["qa"][0], by_section["niah"][0]]
        print("probe items: %s (max_stage=%s)" % ([t["id"] for t in picked], probe_stage))
        for task in picked:
            started = time.time()
            status, reply = one_call(task["data"], router_run.CLASSES, router_run.DEFINITIONS,
                                     probe_stage, key, probe=True)
            print("-- %s HTTP %s dt=%.2fs" % (task["id"], status, time.time() - started))
            print(json.dumps(reply, ensure_ascii=False)[:1200])
        return 0

    arm = args.arm
    records = []
    started = time.time()
    errors = 0
    for index, task in enumerate(tasks):
        if args.limit and index >= args.limit:
            break
        item_started = time.time()
        status, reply = one_call(task["data"], router_run.CLASSES, router_run.DEFINITIONS, arm, key)
        if status == 400 and isinstance(reply, str) and len(task["data"]) > CUT_LENGTH:
            status, reply = one_call(cut(task["data"]), router_run.CLASSES, router_run.DEFINITIONS,
                                     arm, key)
        if status == 0 or status >= 500:
            errors += 1
            print("  %s HTTP %s %s" % (task["id"], status, str(reply)[:120]))
            records.append(dict(id=task["id"], section=task["section"], gated=False, predicted=None,
                                stage="transport", draft=None, detail=str(reply)[:160]))
            continue
        if not isinstance(reply, dict):
            errors += 1
            records.append(dict(id=task["id"], section=task["section"], gated=False, predicted=None,
                                stage="error", draft=None, detail=str(reply)[:160]))
            print("  %s HTTP %s %s" % (task["id"], status, str(reply)[:120]))
            continue
        answer = reply.get("answer")
        klass = router_run.answer_class(reply)
        gated = reply.get("ok") is True
        record = dict(id=task["id"], section=task["section"], gated=gated,
                      predicted=klass if gated else None,
                      stage=reply.get("stage"), draft=klass,
                      detail=(reply.get("detail") or "")[:160])
        records.append(record)
        if (index + 1) % 10 == 0 or index == 0:
            print("  %3d/%d %s HTTP %s ok=%s stage=%s class=%s dt=%.1fs" % (
                index + 1, len(tasks), task["id"], status, reply.get("ok"), reply.get("stage"),
                klass, time.time() - item_started))
        if args.out:
            with open(args.out + ".jsonl", "w", encoding="utf-8") as handle:
                for entry in records:
                    handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    wall = time.time() - started
    calls = len(records)
    print("arm %s: calls=%d errors=%d wall=%.1fs (%.2fs per call)" % (arm, calls, errors, wall,
                                                                       wall / max(calls, 1)))
    if args.out:
        with open(args.out + ".jsonl", "w", encoding="utf-8") as handle:
            for entry in records:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        with open(args.out + ".json", "w", encoding="utf-8") as handle:
            json.dump(records, handle, ensure_ascii=False, indent=1)
        print("results written: %s.jsonl and %s.json" % (args.out, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
