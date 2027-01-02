#!/usr/bin/env python
"""H8, stage 2 — the trio with roles on fresh passes, its stand-in, a fault injection. The live harness.

The pre-registration is ../preregistrations/PREREGISTRATION-H8-trio-roles.md (registered
2026-12-31T12:37Z, on `main` before any call). This file is committed, and its sha256 written into
addendum A1 of that registration, before the first call.

- The bench is the frozen v3c, run unmodified through `bench91_wrap_v3c.py`, which checks its sha256.
- The classes are H2's primary arm (`../preregistrations/h2-results-arm-a.json`): no router call here.
- The readings L, G and their words come from the registered function `readings` of
  `h2_route_score.py`, imported from its pinned file. This harness adds what H8 adds: the stand-in
  on fresh passes, the trigger log, the fault injection.
- The keys are read by the bench at run time from this seat's untracked `.env`: their NAMES travel
  by environment, their VALUES are never printed and never on a command line.
- No call to the facade's stage `c`, no big model, in any path.

Members, as registered (rule R: `code` -> R1; `tools`, `fr`, `qa`, `niah` -> R2; an item without a
usable class -> R2):

- R1 = MiniCPM5-JuskoDynamic Q3_K_M, reached from this seat through the hub (seeds 46, 47; ceiling
  8 192, 4 096 on the long-context items, as on its published passes). The hub of this seat accepts it
  for this seat's key only as `minicpm5@minicpm5-jusko-q3km` (measured 2027-01-02T05:22Z: the registered
  alias `minicpm5-jusko-q3km` was refused, HTTP 403, `[InboundKey] ... allowed models: ...`; the same
  call under the other name answered 200). The bench sends one name, the one given by `--served-name`,
  so a pass of R1 records `served: minicpm5@minicpm5-jusko-q3km`; the engine's own reply names the
  model `minicpm5-jusko-q3km`. Both names are kept in the run record (`served`, `model`).
- R2 = SenseNova-Loop-9B AWQ, this seat's engine, the served profile (ceiling 2 048).

Where the bench sits. The frozen bench reads its key file two levels above its own file
(`<two levels up>/myia_vllm/.env`). At its versioned path that file does not exist and
`auth_headers()` raises `FileNotFoundError` (measured 2027-01-02, no call). A byte-identical copy —
same sha256, checked here and by the wrapper — is therefore placed directly in the seat's scratch
folder `<clone>/.tmp/`, and both the passes and the in-process steps run that copy.

Usage (isolated mode, from any directory)::

    python -I h8_trio_live.py selfcheck                    # the maths against H2's registered figures; no call
    python -I h8_trio_live.py probe --out FILE [--dry]        # R2's health, one short call per member (the first call)
    python -I h8_trio_live.py pass --member r2 --seed 46 --out PASS.jsonl
    python -I h8_trio_live.py fault --out FILE [--dry]     # 5 items, R1's address closed; --dry calls nothing
    python -I h8_trio_live.py route --r1 A.jsonl B.jsonl --r2 C.jsonl D.jsonl [--fault-log FILE] [--big-model-alone-83 N]

Exit: `probe` 0 when R1 answered 200, 2 otherwise (stop condition 1); `pass` 0 when the bench exits 0,
3 the pass waits (stop condition 3: host commit 90 % and more; or under 8 GiB available on the host — the
lane's own rule, fixed before the first call), 4 member not reachable, 5 the conveyor runs; `fault` 0 when
both bars hold; `route` 0 when it read 2 R1 passes and 2 R2 passes, 1 otherwise.
"""

import argparse
import ctypes
import glob
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
ITER = os.path.abspath(os.path.join(HERE, ".."))
REPO = os.path.abspath(os.path.join(ITER, "..", "..", ".."))
SCRATCH = os.path.join(REPO, ".tmp")
BENCH_NAME = "mech_bench_v3c_20261203.py"
BENCH_FROZEN = "21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162"
WRAP = os.path.join(ITER, "..", "alpie_seed_eval_po2026", "scripts", "bench91_wrap_v3c.py")
SCORER = os.path.join(HERE, "h2_route_score.py")
SCORER_PIN = "69d0c00df691353df2f88b750f54370aaa0ecc7d0628664e4d936c914a6ec53d"
ORACLE = os.path.join(HERE, "trio_oracle.py")
ORACLE_PIN = "2c0606c9fdaed557defd05fdc1d58b13d10ab7f6af853b7abdf32b123b1cd7da"
ROUTER = os.path.join(ITER, "preregistrations", "h2-results-arm-a.json")
R1_PUBLISHED = os.path.join(ITER, "..", "minicpm5_eval_po2026", "passes_20261229")
R2_PUBLISHED = os.path.join(ITER, "passes_v2_20261231")
UA = "po2025-vllm-h8/1.0"
SECTIONS = ["code", "tools", "fr", "qa", "niah"]
PROBE_PROMPT = "Donne la capitale du Portugal en un mot."
FAULT_ITEMS = ["c01", "t01", "f01", "q01", "n01"]  # the first item of each section, fixed before the call
H2_READING_1 = "holds"  # RESULTS-H2.md: L = +0 on the 16 published pairings, by reference

MEMBERS = {
    "r1": dict(served="minicpm5-jusko-q3km", model="minicpm5@minicpm5-jusko-q3km",  # the name the hub accepts
               base="http://127.0.0.1:3000", key_env="MT_HUB_API_KEY", max_tokens=8192, niah_max_tokens=4096),
    "r2": dict(served="sensenova-9b", base="http://127.0.0.1:5003", key_env="VLLM_API_KEY_MINI",
               max_tokens=2048, niah_max_tokens=2048),
}
for _member in MEMBERS.values():
    _member.setdefault("model", _member["served"])  # the name sent to the route
    _member["url"] = _member["base"] + "/v1/chat/completions"
CLOSED_URL = "http://127.0.0.1:9/v1/chat/completions"  # R1's address, closed on purpose (nothing listens)


# ------------------------------------------------------------------ common
def utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def mask(text):
    """No key-shaped string leaves this harness."""
    return re.sub(r"[A-Za-z0-9_\-]{24,}", "<masked>", str(text))


def env_value(name):
    """The VALUE of one variable of the seat's .env — for a header, never for a print."""
    prefix = name + "="
    with open(os.path.join(REPO, "myia_vllm", ".env"), encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.strip().startswith(prefix):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                if value:
                    return value
    raise SystemExit("%s: absent or empty in the seat's .env" % name)


def import_pinned(path, name, pin):
    digest = sha256(path)
    if digest != pin:
        raise SystemExit("%s: sha256 %s is not the registered pin %s" % (os.path.basename(path), digest, pin))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pinned_modules():
    """The registered scorer and the oracle it uses, both read from their pinned files."""
    sha256(ORACLE) == ORACLE_PIN or sys.exit("%s: not the registered pin" % os.path.basename(ORACLE))
    scorer = import_pinned(SCORER, "h2_route_score", SCORER_PIN)
    oracle = scorer.oracle
    if os.path.normcase(os.path.abspath(oracle.__file__)) != os.path.normcase(os.path.abspath(ORACLE)):
        sys.exit("the registered scorer does not read the pinned oracle")
    return scorer, oracle


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def host_memory():
    """(commit per cent of the commit limit, physical memory available in GiB) — or (None, None)."""
    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)) or not status.ullTotalPageFile:
        return None, None
    commit = 100.0 * (status.ullTotalPageFile - status.ullAvailPageFile) / status.ullTotalPageFile
    return commit, status.ullAvailPhys / 2 ** 30


def conveyors_running():
    """How many python processes run the conveyor. Their command lines are matched, never printed."""
    command = ("@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
               "Where-Object { $_.CommandLine -match 'conveyor\\.py' }).Count")
    done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                          capture_output=True, text=True, timeout=120)
    count = (done.stdout or "").strip()
    if not count.isdigit():
        sys.exit("the number of conveyor processes could not be read (exit %d)" % done.returncode)
    return int(count)


def http_status(url, headers=None, timeout=30):
    """GET without a generation: the status code, or 0 on a transport error."""
    try:
        with urlopen(Request(url, headers=headers or {}), timeout=timeout) as reply:
            return reply.status, reply.read().decode("utf-8", "replace")
    except HTTPError as error:
        return error.code, ""
    except Exception:
        return 0, ""


def hub_lists(member):
    """GET <base>/v1/models with the member's key: is the served name listed? No generation.

    A listing is not a permission: the hub lists `minicpm5-jusko-q3km` to a key that may only call it as
    `minicpm5@minicpm5-jusko-q3km`. What a key may call is read from a call, not from this listing.
    """
    status, body = http_status(member["base"] + "/v1/models",
                               {"Authorization": "Bearer " + env_value(member["key_env"]), "User-Agent": UA})
    if status != 200:
        return status, False
    try:
        listed = [row.get("id") for row in json.loads(body).get("data", [])]
    except ValueError:
        return status, False
    return status, member["served"] in listed


def load_bench(bench_dir):
    """The frozen bench, loaded in-process from a byte-identical copy (the probe and the fault step)."""
    path = os.path.join(bench_dir, BENCH_NAME)
    digest = sha256(path)
    if digest != BENCH_FROZEN:
        raise SystemExit("bench fingerprint mismatch: %s %s" % (path, digest))
    spec = importlib.util.spec_from_file_location("mech_bench_h8", path)
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    if not os.path.exists(bench.ENV_FILE):
        raise SystemExit("the bench finds no key file two levels above itself: %s" % bench.ENV_FILE)
    for index, row in enumerate(bench.QA_ITEMS):
        bench.QA_ITEMS[index] = dict(id=row[0], q=row[1], check=row[2])
    return bench


def point(bench, member, url=None):
    """Point the bench's globals at one member. `url` set = a closed address: it is sent no key."""
    bench.HTTP_URL = url or member["url"]
    bench.profile_key = "sense_fleet"
    bench.PROFILE = dict(bench.PROFILES["sense_fleet"])
    bench.PROFILE["served"] = member["model"]
    bench.ARGS = argparse.Namespace(seed=46, max_tokens=member["max_tokens"],
                                    niah_max_tokens=member["niah_max_tokens"])
    os.environ["BENCH_API_KEY_ENV"] = member["key_env"] if url is None else ""


def takes_r1(scorer, classes, item_id):
    """Rule R, as the registered scorer applies it: an item without a usable class goes to R2."""
    section = classes.get(item_id)
    return section in scorer.CLASSES and scorer.takes_r1(section)


TRANSPORT_ERRORS = ("URLError", "TimeoutError", "ConnectionError", "ConnectionResetError", "RemoteDisconnected",
                    "socket.timeout", "OSError", "WinError")


def failure_cause(record):
    """Why a record of R1's arm carries no verdict (None when it carries one)."""
    if record.get("ok") is not None:
        return None
    if record.get("finish") == "length":
        return "length"
    error = str(record.get("error") or "")
    if error.startswith("HTTP "):
        return " ".join(error.split()[:2])
    if not error:
        return "no verdict"
    if any(name in error for name in TRANSPORT_ERRORS):
        return "transport error: " + mask(error)[:60]
    return "call failed: " + mask(error)[:80]


def calls_of(record):
    """Producer calls behind one record: one, plus one per further turn of the tool loop."""
    if record.get("detail") == "skipped_budget":
        return 0
    return max(1, int(record.get("turns") or 1))


# ------------------------------------------------------------------ passes on disk
def load_any(path):
    """One bench file: a full pass (meta, items, summary) or an export of bench_pass_export.py."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    first = json.loads(lines[0])
    last = json.loads(lines[-1])
    if first.get("export"):
        kind = "export"
    elif first.get("meta"):
        kind = "pass"
    else:
        raise SystemExit("%s: neither a pass nor an export" % os.path.basename(path))
    if not last.get("summary"):
        raise SystemExit("%s: no summary line (the pass did not end)" % os.path.basename(path))
    items = {}
    for line in lines[1:-1]:
        record = json.loads(line)
        if record["id"] in items:
            raise SystemExit("%s: item read twice: %s" % (os.path.basename(path), record["id"]))
        items[record["id"]] = record
    return dict(kind=kind, path=path, name=os.path.basename(path), meta=first, items=items, summary=last)


def is_r1(meta):
    return (str(meta.get("served", "")).startswith("minicpm5") and meta.get("profile") == "sense_fleet"
            and int(meta.get("max_tokens", 0)) == MEMBERS["r1"]["max_tokens"])


def is_r2(meta):
    return (str(meta.get("served", "")).startswith("sensenova") and meta.get("profile") == "sense_fleet"
            and int(meta.get("max_tokens", 0)) == MEMBERS["r2"]["max_tokens"]
            and (meta.get("ctk") or {}).get("enable_thinking") is True)


def classes_from(path):
    with open(path, encoding="utf-8") as handle:
        records = json.load(handle)
    classes = {}
    for record in records:
        if record["id"] in classes:
            raise SystemExit("the router file reads %s twice" % record["id"])
        classes[record["id"]] = record.get("predicted") if record.get("gated") is True else None
    return classes


# ------------------------------------------------------------------ the reading (no call)
def score(scorer, oracle, classes, r1, r2):
    """2d: the registered function on the fresh pairings, then the stand-in and the cost on the same pairings."""
    ids = sorted(classes)
    for group, name in ((r1, "R1"), (r2, "R2")):
        for entry in group:
            if sorted(entry["items"]) != ids:
                raise SystemExit("%s: %s does not carry the 91 items once" % (name, entry["name"]))
    true_section = {i: r1[0]["items"][i]["section"] for i in ids}
    for entry in r1 + r2:
        if any(entry["items"][i]["section"] != true_section[i] for i in ids):
            raise SystemExit("%s: a section differs from the bench's" % entry["name"])
    alone_r1 = [sum(1 for i in ids if oracle.ok(entry["items"], i)) for entry in r1]
    alone_r2 = [sum(1 for i in ids if oracle.ok(entry["items"], i)) for entry in r2]
    registered = {}
    scorer.readings("primary", classes, true_section, [(e["meta"], e["items"]) for e in r1],
                    [(e["meta"], e["items"]) for e in r2], ids, alone_r1, alone_r2, registered)

    pairings, triggers, lost, r2_without = [], [], [], []
    for a, pass2 in enumerate(r2):
        for b, pass1 in enumerate(r1):
            items1, items2 = pass1["items"], pass2["items"]
            name = "r2 seed %s / r1 seed %s" % (pass2["meta"].get("seed"), pass1["meta"].get("seed"))
            plain = stand_in = plain83 = 0
            tokens = seconds = calls = 0
            for i in ids:
                record = items1[i] if takes_r1(scorer, classes, i) else items2[i]
                plain += record["ok"] is True
                plain83 += record["ok"] is True and i not in oracle.OVER_THE_CEILING
                tokens += record.get("completion_tokens") or 0
                seconds += record.get("seconds") or 0
                calls += calls_of(record)
                if record["ok"] is None:
                    cause = failure_cause(record)
                    if record is items1[i]:
                        triggers.append(dict(pairing=name, item=i, **{"class": classes.get(i)}, cause=cause,
                                             r2_verdict=items2[i]["ok"]))
                        record = items2[i]
                        if record["ok"] is None:
                            lost.append(dict(pairing=name, item=i, cause_r1=cause, cause_r2=failure_cause(record)))
                    else:
                        r2_without.append(dict(pairing=name, item=i, cause=cause))
                stand_in += record["ok"] is True
            best = max(alone_r1[b], alone_r2[a])
            pairings.append(dict(pairing=name, r2=pass2["name"], r1=pass1["name"], routed=plain,
                                 routed_on_the_83=plain83, routed_with_stand_in=stand_in, best_member_alone=best,
                                 gain=plain - best, gain_with_stand_in=stand_in - best,
                                 trio_completion_tokens=tokens, trio_item_seconds=round(seconds, 1),
                                 trio_calls=calls if pass1["kind"] == pass2["kind"] == "pass" else None))
    count = len(pairings)

    def mean(key):
        return round(sum(p[key] for p in pairings) / count, 3)

    if abs(mean("routed") - registered["primary"]["routed_mean"]) > 0.001:
        raise SystemExit("this harness and the registered scorer disagree: %s against %s"
                         % (mean("routed"), registered["primary"]["routed_mean"]))
    registered["primary"].update(routed_min=min(p["routed"] for p in pairings),
                                 routed_max=max(p["routed"] for p in pairings),
                                 pairings_above_0=sum(1 for p in pairings if p["gain"] > 0),
                                 pairings=count)
    print(f"   alone: R1 {alone_r1}; R2 {alone_r2}")
    print(f"   routed on the 83: mean {mean('routed_on_the_83'):.2f}")
    print(f"   with the stand-in: mean {mean('routed_with_stand_in'):.2f}, "
          f"min {min(p['routed_with_stand_in'] for p in pairings)}, max {max(p['routed_with_stand_in'] for p in pairings)}; "
          f"G {mean('gain_with_stand_in'):+.2f}")
    print(f"   stand-in on the fresh passes: {len(triggers)} trigger(s) {triggers}; "
          f"items lost by the harness (bar 0): {len(lost)} {lost}")
    print(f"   items of R2's arm without a verdict (no stand-in is registered in that direction): "
          f"{len(r2_without)} {[row['item'] for row in r2_without]}")
    for entry in r1 + r2:
        items = entry["items"]
        print(f"   pass {entry['name']}: seed {entry['meta'].get('seed')}, served {entry['meta'].get('served')}, "
              f"ceiling {entry['meta'].get('max_tokens')}/{entry['meta'].get('niah_max_tokens')}, "
              f"{entry['summary'].get('passed')}/91, cut {entry['summary'].get('truncated')}, "
              f"skipped {entry['summary'].get('skipped')}, wall {entry['summary'].get('minutes')} min, "
              f"completion tokens {entry['summary'].get('completion_tokens')}, "
              f"item seconds {entry['summary'].get('seconds_sum')}, "
              f"calls {sum(calls_of(r) for r in items.values()) if entry['kind'] == 'pass' else 'not kept in an export'}")
    print(f"   trio, mean per pairing: completion tokens {mean('trio_completion_tokens'):.0f}, "
          f"item seconds {mean('trio_item_seconds'):.0f}, calls "
          + (f"{mean('trio_calls'):.1f}" if pairings[0]["trio_calls"] is not None else "not kept in an export")
          + " (its wall is not measured: the passes were played member by member)")
    return dict(registered=registered, alone_r1=alone_r1, alone_r2=alone_r2, pairings=pairings,
                triggers=triggers, lost=lost, r2_arm_without_verdict=r2_without)


def run_selfcheck(args):
    """The routing of this harness on the published passes, against H2's registered figures. No call."""
    scorer, oracle = pinned_modules()
    r1 = [load_any(path) for path in sorted(glob.glob(os.path.join(R1_PUBLISHED, "*.jsonl")))]
    r2 = [load_any(path) for path in sorted(glob.glob(os.path.join(R2_PUBLISHED, "*.jsonl")))]
    r1 = [entry for entry in r1 if is_r1(entry["meta"])]
    r2 = [entry for entry in r2 if is_r2(entry["meta"])]
    if len(r1) != 4 or len(r2) != 4:
        print(f"published passes read: R1 {len(r1)}, R2 at the served profile {len(r2)} (4 and 4 expected)")
        return 1
    result = score(scorer, oracle, classes_from(ROUTER), r1, r2)
    primary = result["registered"]["primary"]
    checks = [("routed mean 86.25", primary["routed_mean"] == 86.25), ("routed 85 to 87", (primary["routed_min"], primary["routed_max"]) == (85, 87)),
              ("L = 0, holds", primary["L"] == 0 and primary["word1"] == "holds"),
              ("G = +0.69, no gain", round(primary["G"], 2) == 0.69 and primary["word2"] == "no gain"),
              ("7 pairings above 0 of 16", primary["pairings_above_0"] == 7 and primary["pairings"] == 16),
              ("0 trigger on the published passes", not result["triggers"]), ("0 item lost", not result["lost"])]
    for label, holds in checks:
        print(f"{'OK     ' if holds else 'DIFFERS'} {label}")
    return 0 if all(holds for _, holds in checks) else 1


def run_route(args):
    scorer, oracle = pinned_modules()
    r1 = [load_any(path) for path in args.r1]
    r2 = [load_any(path) for path in args.r2]
    for entry, keep, name in [(e, is_r1, "R1") for e in r1] + [(e, is_r2, "R2") for e in r2]:
        if not keep(entry["meta"]):
            raise SystemExit("%s: %s is not a pass of %s as registered" % (name, entry["name"], name))
    print(f"== H8 2d: fresh pairings at the served profile — R1 {[e['name'] for e in r1]}, R2 {[e['name'] for e in r2]}")
    result = score(scorer, oracle, classes_from(ROUTER), r1, r2)
    primary = result["registered"]["primary"]
    fault = None
    if args.fault_log:
        with open(args.fault_log, encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        verdicts = [row for row in rows if row.get("step") == "2c-verdict"]
        fired = [row for row in rows if row.get("step") == "2c-trigger"]
        fault = dict(verdicts_returned=sum(1 for row in verdicts if row.get("ok") is not None), of=len(verdicts),
                     triggers=len(fired), dry=any(row.get("dry") for row in rows))
    print("== by the registered rule")
    print(f"   R-a roles: routed {primary['routed_mean']:.2f} ({primary['routed_min']} to {primary['routed_max']}) against the better "
          f"member alone; G {primary['G']:+.2f} -> {primary['word2']} (four pairings: reported, cannot alone change a verdict)")
    print(f"   R-b route: H2's Reading 1 « {H2_READING_1} », by reference; on these passes L = {primary['L']:+d} -> {primary['word1']}")
    print(f"   R-c stand-in: {len(result['triggers'])} trigger(s) on the fresh passes; items lost {len(result['lost'])} (bar 0)")
    if fault is not None:
        print(f"   R-c fault injection{' (DRY: nothing was called)' if fault['dry'] else ''}: {fault['verdicts_returned']} of {fault['of']} "
              f"verdicts returned (bar 5), {fault['triggers']} trigger(s) logged (bar 1)")
    lost = len(result["lost"])
    fault_ok = True if fault is None else fault["verdicts_returned"] == fault["of"] == 5 and fault["triggers"] == 1
    trio83 = sum(p["routed_on_the_83"] for p in result["pairings"]) / len(result["pairings"])
    if args.big_model_alone_83 is None:
        big_model = "not measured"
    else:
        big_model = "at-or-under" if args.big_model_alone_83 <= trio83 else "above"
    if primary["word2"] == "loss" or lost or not fault_ok:
        verdict = "REJET"
    elif primary["word2"] == "gain" and H2_READING_1 == "holds" and big_model == "at-or-under":
        verdict = "PROMOTE"
    else:
        verdict = "INCONCLUSIF"
    print("   third condition of PROMOTE: the trio %.2f on the 83; the big model alone %s" % (
        trio83, "not measured" if args.big_model_alone_83 is None
        else "%d -> %s" % (args.big_model_alone_83, big_model)))
    print(f"   verdict: {verdict}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(dict(clock=utc(), r1=[e["name"] for e in r1], r2=[e["name"] for e in r2], **result,
                           trio_on_the_83=round(trio83, 3), fault=fault,
                           big_model_alone_on_the_83=args.big_model_alone_83, verdict=verdict),
                      handle, indent=1, ensure_ascii=False)
    if args.trigger_log:
        with open(args.trigger_log, "w", encoding="utf-8") as handle:
            for row in result["triggers"]:
                handle.write(json.dumps(dict(step="2b", **row), ensure_ascii=False) + "\n")
    return 0 if len(r1) == 2 and len(r2) == 2 else 1


# ------------------------------------------------------------------ the first call
def install_fake(bench):
    """`--dry`: a fake answer stands for every member and the closed address refuses. Nothing is called."""
    def fake_call(payload, channel, timeout):
        if bench.HTTP_URL == CLOSED_URL:
            raise URLError(ConnectionRefusedError(10061, "refused (dry run)"))
        return {"choices": [{"finish_reason": "stop", "message": {"content": "4"}}],
                "usage": {"completion_tokens": 1, "prompt_tokens": 5}}
    bench.call = fake_call
    os.environ["BENCH_API_KEY_ENV"] = ""


def one_probe(bench, name):
    """One short call to one member, through the bench's own `ask`: the same route and headers as a pass."""
    member = MEMBERS[name]
    point(bench, member)
    entry = dict(member=name, served=member["served"], model=member["model"], route=member["url"], clock=utc(),
                 prompt=PROBE_PROMPT, max_tokens=256, seed=46)
    started = time.time()
    try:
        reply = bench.ask({"messages": [{"role": "user", "content": PROBE_PROMPT}]}, bench.PROFILE, 300, 256)
    except HTTPError as error:
        entry.update(http=error.code, error=mask(bench.http_error(error))[:200])
    except Exception as error:
        entry.update(http=0, error="transport: %s" % mask(getattr(error, "reason", error))[:160])
    else:
        choice = reply["choices"][0]
        message = choice["message"]
        content = message.get("content") or ""
        entry.update(http=200, finish=choice.get("finish_reason"), usage=reply.get("usage"), model=reply.get("model"),
                     reasoning_chars=len(message.get("reasoning") or message.get("reasoning_content") or ""),
                     content_chars=len(content), content_head=content.strip()[:80])
    entry["seconds"] = round(time.time() - started, 2)
    return entry


def run_probe(args):
    """Stop condition 1, read before the passes. R2's health, then one short call per member."""
    bench = load_bench(args.bench_dir)
    if args.dry:
        install_fake(bench)
    commit, available = host_memory()
    result = dict(step="probe", clock=utc(), harness_sha256=sha256(os.path.abspath(__file__)),
                  bench_sha256=BENCH_FROZEN, dry=args.dry or None, host_commit_pct=None if commit is None else round(commit, 1),
                  host_available_gib=None if available is None else round(available, 2),
                  r2_health=http_status(MEMBERS["r2"]["base"] + "/health")[0])
    print("H8 PROBE %s harness=%s host commit %s %% available %s GiB R2 /health %s" % (
        result["clock"], result["harness_sha256"][:12], result["host_commit_pct"], result["host_available_gib"],
        result["r2_health"]))
    for name in ("r2", "r1"):
        entry = one_probe(bench, name)
        result[name] = entry
        print("H8 PROBE %-2s http=%s finish=%s seconds=%s reasoning_chars=%s content_chars=%s usage=%s model=%s error=%s" % (
            name, entry.get("http"), entry.get("finish"), entry.get("seconds"), entry.get("reasoning_chars"),
            entry.get("content_chars"), entry.get("usage"), entry.get("model"), entry.get("error")))
        print("H8 PROBE %-2s answer head: %r" % (name, entry.get("content_head")))
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0 if result["r1"].get("http") == 200 else 2


# ------------------------------------------------------------------ a fresh pass
def run_pass(args):
    """2b: the frozen bench, unmodified, as a child process; R2 direct, R1 through the hub."""
    member = MEMBERS[args.member]
    if os.path.exists(args.out):
        sys.exit("output exists: %s" % args.out)
    if sha256(os.path.join(args.bench_dir, BENCH_NAME)) != BENCH_FROZEN:
        sys.exit("the bench copy in %s is not the frozen v3c" % args.bench_dir)
    running = conveyors_running()
    if running:
        print("H8 PASS member=%s seed=%d NOT STARTED: %d conveyor process(es) run — stop it first, the "
              "durations must mean something" % (args.member, args.seed, running))
        return 5
    commit, available = host_memory()
    if commit is None or commit >= 90:
        print("H8 PASS member=%s seed=%d NOT STARTED: host commit %s %% (bar 90) — the pass waits" % (args.member, args.seed, commit))
        return 3
    if available < args.min_available_gib:
        print("H8 PASS member=%s seed=%d NOT STARTED: %.2f GiB available on the host (bar %.1f, the lane's rule) — "
              "the pass waits" % (args.member, args.seed, available, args.min_available_gib))
        return 3
    if args.member == "r2":
        reachable = http_status(member["base"] + "/health")[0] == 200
        detail = "/health 200"
    else:
        status, listed = hub_lists(member)
        reachable = status == 200 and listed
        detail = "/v1/models %s, served name %s" % (status, "listed" if listed else "absent")
    if not reachable:
        print("H8 PASS member=%s seed=%d NOT STARTED: %s — not reachable" % (args.member, args.seed, detail))
        return 4
    environment = dict(os.environ, BENCH_HTTP_URL=member["url"], BENCH_API_KEY_ENV=member["key_env"],
                       PYTHONIOENCODING="utf-8")
    command = [sys.executable, "-I", WRAP, args.bench_dir, "--profile", "sense_fleet", "--served-name", member["model"],
               "--out", args.out, "--sections", "code,tools,fr,qa,niah", "--seed", str(args.seed),
               "--max-tokens", str(member["max_tokens"]), "--niah-max-tokens", str(member["niah_max_tokens"]),
               "--workers", "4", "--budget-minutes", "75"]
    run = dict(step="pass", member=args.member, served=member["served"], model=member["model"], route=member["url"],
               seed=args.seed,
               max_tokens=member["max_tokens"], niah_max_tokens=member["niah_max_tokens"], harness_sha256=sha256(os.path.abspath(__file__)),
               bench_sha256=BENCH_FROZEN, host_commit_pct=round(commit, 1), host_available_gib=round(available, 2),
               conveyors=0, reachable=detail, started=utc())
    print("H8 PASS member=%s seed=%d started=%s route=%s max_tokens=%d niah_max_tokens=%d host commit %.1f %% "
          "available %.2f GiB %s" % (args.member, args.seed, run["started"], member["url"], member["max_tokens"],
                                     member["niah_max_tokens"], commit, available, detail))
    clock = time.time()
    with open(args.out + ".log", "w", encoding="utf-8") as log:
        done = subprocess.run(command, env=environment, stdout=log, stderr=subprocess.STDOUT, cwd=REPO)
    run.update(ended=utc(), rc=done.returncode, wall_s=round(time.time() - clock, 1))
    if os.path.exists(args.out):
        run["summary"] = load_any(args.out)["summary"]
    print("H8 PASS member=%s seed=%d ended=%s rc=%d wall_s=%s summary=%s" % (
        args.member, args.seed, run["ended"], done.returncode, run["wall_s"], json.dumps(run.get("summary"))))
    with open(args.out + ".run.json", "w", encoding="utf-8") as handle:
        handle.write(json.dumps(run, ensure_ascii=False) + "\n")
    return done.returncode


# ------------------------------------------------------------------ the fault injection
def run_item(bench, item, section):
    if section == "code":
        return bench.code_run(item)
    if section == "tools":
        return bench.tool_run(item)
    ceiling = min(bench.ARGS.niah_max_tokens, bench.ARGS.max_tokens) if section == "niah" else bench.ARGS.max_tokens
    return bench.simple_item(item, section, item["check"], ceiling)


def short(record, producer):
    return dict(producer=producer, ok=record.get("ok"), finish=record.get("finish"),
                completion_tokens=record.get("completion_tokens"), seconds=record.get("seconds"),
                error=mask(record.get("error"))[:120] if record.get("error") else None,
                detail=mask(record.get("detail"))[:120] if record.get("detail") else None)


def play(bench, item, section, classes, dry):
    """One item of 2c by rule R. An item of R1's arm goes to R2 when R1 gives no verdict."""
    first = takes_r1_from(classes, item["id"])
    verdict = dict(step="2c-verdict", item=item["id"], section=section, **{"class": classes.get(item["id"])},
                   clock=utc(), dry=dry or None)
    if not first:
        point(bench, MEMBERS["r2"])
        record = run_item(bench, item, section)
        verdict.update(short(record, "r2"), attempts=1)
        return verdict, None
    causes = []
    for _attempt in (1, 2):
        point(bench, MEMBERS["r1"], CLOSED_URL)
        try:
            record = run_item(bench, item, section)
            cause = failure_cause(record)
        except Exception as error:  # the bench raised on reading R1's answer
            record, cause = None, "the bench raised %s" % type(error).__name__
        if cause is None:
            verdict.update(short(record, "r1"), attempts=len(causes) + 1)
            return verdict, None
        causes.append(cause)
        if cause == "length":
            break  # a cut ends the same way at the same ceiling: it is not called again
    trigger = dict(step="2c-trigger", item=item["id"], **{"class": classes.get(item["id"])}, clock=utc(),
                   attempts=len(causes), cause=causes[-1], dry=dry or None)
    point(bench, MEMBERS["r2"])
    record = run_item(bench, item, section)
    trigger["r2_verdict"] = record.get("ok")
    verdict.update(short(record, "r2 (stand-in)"), attempts=len(causes) + 1)
    return verdict, trigger


def takes_r1_from(classes, item_id):
    section = classes.get(item_id)
    return section in SECTIONS and section == "code"


def run_fault(args):
    """2c: five items (the first of each section), R1's address closed; 5 verdicts and 1 trigger are the bars."""
    bench = load_bench(args.bench_dir)
    classes = classes_from(ROUTER)
    if args.dry:
        install_fake(bench)
    pools = {item["id"]: (item, name) for name, pool in (("code", bench.CODE), ("tools", bench.TOOLS_ITEMS),
                                                          ("fr", bench.FR_ITEMS), ("qa", bench.QA_ITEMS),
                                                          ("niah", bench.NIAH_ITEMS)) for item in pool}
    rows = []
    print("H8 FAULT %s dry=%s harness=%s items=%s" % (utc(), args.dry, sha256(os.path.abspath(__file__))[:12], FAULT_ITEMS))
    for item_id in FAULT_ITEMS:
        item, section = pools[item_id]
        verdict, trigger = play(bench, item, section, classes, args.dry)
        rows.append(verdict)
        print("H8 FAULT item=%s section=%s class=%s producer=%s ok=%s finish=%s seconds=%s attempts=%s" % (
            item_id, section, classes.get(item_id), verdict["producer"], verdict["ok"], verdict.get("finish"),
            verdict.get("seconds"), verdict["attempts"]))
        if trigger:
            rows.append(trigger)
            print("H8 FAULT trigger item=%s cause=%s attempts=%s r2_verdict=%s" % (
                trigger["item"], trigger["cause"], trigger["attempts"], trigger["r2_verdict"]))
    returned = sum(1 for row in rows if row["step"] == "2c-verdict" and row["ok"] is not None)
    fired = sum(1 for row in rows if row["step"] == "2c-trigger")
    print("H8 FAULT verdicts returned %d of %d (bar 5); triggers logged %d (bar 1)" % (returned, len(FAULT_ITEMS), fired))
    with open(args.out, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return 0 if returned == len(FAULT_ITEMS) and fired == 1 else 1


# ------------------------------------------------------------------ entry
def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("selfcheck", help="the maths against H2's registered figures; no call")
    probe = commands.add_parser("probe", help="R2's health, one short call per member (the first call)")
    probe.add_argument("--out", required=True)
    probe.add_argument("--bench-dir", default=SCRATCH)
    probe.add_argument("--dry", action="store_true", help="call nothing: a fake answer stands for every member")
    for name, help_text in (("pass", "one fresh pass of one member (2b)"), ("fault", "the fault injection on 5 items (2c)")):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("--out", required=True)
        sub.add_argument("--bench-dir", default=SCRATCH)
        if name == "pass":
            sub.add_argument("--member", choices=sorted(MEMBERS), required=True)
            sub.add_argument("--seed", type=int, required=True)
            sub.add_argument("--min-available-gib", type=float, default=8.0,
                             help="the lane's rule: no work of its own under this; a starved host also cuts the VM")
        else:
            sub.add_argument("--dry", action="store_true", help="call nothing: a fake answer stands for every member")
    route = commands.add_parser("route", help="the reading 2d on fresh passes; no call")
    route.add_argument("--r1", nargs="+", required=True, help="R1's fresh passes")
    route.add_argument("--r2", nargs="+", required=True, help="R2's fresh passes")
    route.add_argument("--fault-log", help="the output of `fault`, for its two bars")
    route.add_argument("--big-model-alone-83", type=int, help="the big model's score on the 83 items, when a published pass "
                        "gives it; absent = not measured, and PROMOTE cannot be pronounced")
    route.add_argument("--json")
    route.add_argument("--trigger-log")
    args = parser.parse_args()
    return dict(selfcheck=run_selfcheck, probe=run_probe, **{"pass": run_pass}, fault=run_fault, route=run_route)[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
