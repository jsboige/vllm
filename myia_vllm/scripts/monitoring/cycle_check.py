"""cycle_check.py -- the read-only measurements of one vllm surveillance cycle (ai-01 only).

    python -I myia_vllm/scripts/monitoring/cycle_check.py [--out DIR] [section ...]

Sections (all of them by default):
  engine    health, container, log, VRAM, /dev/shm, watchdog, metrics, fs-tier pruner
  belt      nb_coder conveyor: queue, gate, grains, feeder, keepalive tasks
  host      commit charge, available memory, Maintenance verdict, free disk, G: write probe
  producers nbaudit hourly run, host watchdog and its undelivered alerts
  access    external addresses answered 200, keys (fingerprints only), who loads the engine
  condense  served RooSync build against main, condensation events of the day

Each line starts with OK, INFO, LOOK (a threshold is crossed: read the rule in
.claude/commands/vllm-surveillance.md) or FAIL (the instrument did not answer: never read it as
"nothing new"). Exit 0 = no LOOK and no FAIL, 1 = at least one LOOK, 2 = at least one FAIL.

The script changes nothing, except one probe file written then removed on G:. It never prints a
key, not even a prefix. Known external addresses live OUTSIDE this public repository, in the JSON
file named by VLLM_KNOWN_IPS_FILE ({"<address or prefix ending in . or :>": "<label>"}).
"""

import argparse
import collections
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[3]
BASE = "http://127.0.0.1:5002"          # never "localhost": its IPv6 branch fails by episodes
ENGINE = os.environ.get("VLLM_ENGINE_CONTAINER", "myia_vllm-medium-muse-glimmer-15")
WATCHDOG = os.environ.get("VLLM_WATCHDOG_CONTAINER", "myia_vllm-watchdog-muse-glimmer-15")
SIDECAR = os.environ.get("VLLM_WEDGE_CONTAINER", "myia_vllm-wedge-telemetry-muse15")
FALLBACK = "myia-vllm-muse15-secours"    # serve_muse_*_wsl.sh, in Ubuntu's Docker: no watchdog, no KV tier
DOCKER = ["docker"]
WSL_DOCKER = ["wsl.exe", "-d", "Ubuntu", "--exec", "docker"]
NBCODER = ROOT / ".tmp" / "nbcoder"
STATE = Path(os.environ.get("ProgramData", "C:/ProgramData")) / "maint-scripts"
KNOWN_IPS = Path(os.environ.get("VLLM_KNOWN_IPS_FILE", Path.home() / ".claude" / "projects" / "d--vllm" / "memory" / "known-external-ips.json"))
GPU0_LOOK_MIB = 24100                   # proposed threshold, not calibrated on a Muse failure
SHM_LOOK_GB = 38                        # private 40g mount
COMMIT_LOOK_PCT = 85
FIRST_TOKEN_LOOK_S = 56                 # stop threshold of the Hermes trial
counts = collections.Counter()


def say(level, text):
    counts[level] += 1
    print(f"{level:4s} {text}", flush=True)


def run(cmd, timeout=60):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout,
                          stdin=subprocess.DEVNULL).stdout.decode("utf-8", "replace")


def locate_engine():
    """(docker command, container) that serves: prod first, else the fallback in Ubuntu's Docker."""
    for docker, name in ((DOCKER, ENGINE), (WSL_DOCKER, FALLBACK)):
        if run(docker + ["inspect", name, "--format", "{{.State.Running}}"]).strip() == "true":
            return docker, name
    return DOCKER, ENGINE


def gpu_row(row):
    """[index, used MiB, total MiB], or None: nvidia-smi answers a sentence for a card it has lost."""
    cells = [x.strip() for x in row.split(",")]
    return [int(x) for x in cells] if len(cells) == 3 and all(x.isdigit() for x in cells) else None


def age_min(stamp):
    t = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - t).total_seconds() / 60


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


# -- engine ------------------------------------------------------------------------------------

def parse_metrics(text):
    """(histograms, counters) of /metrics, label sets summed."""
    hist, cnt = collections.defaultdict(lambda: collections.defaultdict(float)), collections.Counter()
    for line in text.splitlines():
        m = re.match(r'vllm:(\w+?)_bucket\{.*?le="([^"]+)".*?\} (\S+)', line)
        if m:
            hist[m[1]][float(m[2].replace("+Inf", "inf"))] += float(m[3])
            continue
        m = re.match(r"vllm:(\w+)(?:\{[^}]*\})? (\S+)$", line)
        if m:
            cnt[m[1]] += float(m[2])
    return hist, cnt


def quantile(buckets, p):
    """Linear interpolation inside the bucket; the last finite bound when it falls in +Inf."""
    edges = sorted(buckets)
    if not edges or not buckets[edges[-1]]:
        return None
    target, low, before = p * buckets[edges[-1]], 0.0, 0.0
    for edge in edges:
        if buckets[edge] >= target:
            if edge == float("inf"):
                return low
            return low + (edge - low) * (target - before) / max(buckets[edge] - before, 1e-9)
        low, before = edge, buckets[edge]
    return low


def slow_share(log):
    """(active log intervals, share of them under 2 tok/s per running request)."""
    act = [(float(a), int(b)) for a, b in re.findall(r"generation throughput: ([\d.]+) tokens/s, Running: (\d+) reqs", log)]
    act = [(a, b) for a, b in act if b >= 1]
    return len(act), (sum(a / b < 2 for a, b in act) / len(act) if act else None)


def window(old, new, seconds):
    """What the engine served between two /metrics texts; None after a restart or without a request.

    A quantile "since boot" hides a slowdown: one good hour before it is enough (29 Dec, 06:00Z:
    p95 8.8 s since boot, 34 s over the last 73 min).
    """
    (h0, c0), (h1, c1) = parse_metrics(old), parse_metrics(new)
    name = "time_to_first_token_seconds"
    first = {edge: n - h0[name].get(edge, 0) for edge, n in h1[name].items()}
    if not first or min(first.values()) < 0 or not max(first.values()):
        return None
    delta = lambda k: c1[k] - c0[k]                             # noqa: E731
    asked = delta("prefix_cache_queries_total")
    return {"requests": first[float("inf")], "p": [quantile(first, p) for p in (.5, .95, .99)],
            "out": delta("generation_tokens_total") / seconds, "read": delta("request_prefill_kv_computed_tokens_sum") / seconds,
            "hit": delta("prompt_tokens_cached_by_source_total") / asked if asked else 0}


def last_saved(out, now, least=1800):
    """The newest /metrics file of an earlier cycle, at least half an hour old: (path, age in s) or None."""
    ages = [(now - p.stat().st_mtime, p) for p in out.parent.glob("cycle-*/metrics.txt") if p.parent != out]
    return next(((p, age) for age, p in sorted(ages) if age >= least), None)


def engine(out):
    t = time.time()
    try:
        code = urllib.request.urlopen(BASE + "/health", timeout=8).status
    except Exception as e:                                      # noqa: BLE001 -- any failure is the finding
        code = type(e).__name__
    say("OK" if code == 200 else "LOOK", f"health {code} in {time.time() - t:.3f} s")
    docker, name = locate_engine()
    if name != ENGINE:
        say("LOOK", f"{name} serves instead of {ENGINE}: no watchdog, no KV tier")
    rc, health, started = (run(docker + ["inspect", name, "--format",
                                         "{{.RestartCount}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} {{.State.StartedAt}}"]).split() + ["?"] * 3)[:3]
    say("OK" if health == "healthy" or (health == "none" and name != ENGINE) else "LOOK",
        f"container health={health} RestartCount={rc} StartedAt={started} (compare with the last cycle)")
    log = run(docker + ["logs", "--tail", "5000", name])
    (out / "engine.log").write_text(log, encoding="utf-8")
    lines, oom = log.count("\n"), log.count("out of memory")
    say("FAIL" if lines == 0 else "LOOK" if oom else "OK", f"engine log: {lines} lines, {oom} 'out of memory' (0 line = blind instrument)")
    for row in run(["nvidia-smi", "--query-gpu=index,memory.used,memory.total", "--format=csv,noheader,nounits"]).splitlines():
        if not row.strip():
            continue
        gpu = gpu_row(row)
        if gpu is None:
            say("LOOK", f"nvidia-smi: {row.strip()[:150]}")
            continue
        i, used, total = gpu
        say("LOOK" if i == 0 and used > GPU0_LOOK_MIB else "INFO", f"GPU {i}: {used} / {total} MiB" + (" (CoursIA)" if i == 2 else ""))
    states = dict(x.split("\t") for x in run(DOCKER + ["ps", "-a", "--filter", "name=myia_vllm", "--format", "{{.Names}}\t{{.State}}"]).splitlines())
    down = [c for c in (ENGINE, WATCHDOG, SIDECAR) if states.get(c) != "running"]
    say("INFO" if name != ENGINE else "LOOK" if down else "OK", f"prod containers running: {3 - len(down)}/3" + (f", not running: {down}" if down else ""))
    df = run(docker + ["exec", name, "df", "-BM", "/dev/shm"]).splitlines()[-1].split()
    used = int(df[2].rstrip("M")) / 1024
    say("LOOK" if used > SHM_LOOK_GB else "OK", f"/dev/shm {used:.1f} GiB of {int(df[1].rstrip('M')) / 1024:.0f}")
    wd = run(DOCKER + ["logs", "--tail", "4000", WATCHDOG]).splitlines()
    (out / "watchdog.log").write_text("\n".join(wd), encoding="utf-8")
    banner = next((x for x in wd if "Watchdog v" in x), "banner out of the live segment")
    events = [x for x in wd if re.search(r"WEDGE health|CRASH-LOOP|RESTARTING|BOOT-STALL", x) and not x[:1].isspace()]
    say("INFO", f"watchdog: {banner.strip()[:90]}; {sum('OK health=200 decode=200' in x for x in wd)} OK probes; last: {wd[-1][:110] if wd else '-'}")
    say("INFO", f"watchdog events: {len(events)}" + "".join("\n       " + x[:170] for x in events[-6:]))
    text = urllib.request.urlopen(BASE + "/metrics", timeout=15).read().decode()
    (out / "metrics.txt").write_text(text, encoding="utf-8")
    hist, c = parse_metrics(text)
    q = c["prefix_cache_queries_total"]
    ratio = c["prompt_tokens_cached_by_source_total"] / q if q else 0
    waiting, kv = c["num_requests_waiting"], c["kv_cache_usage_perc"]
    say("LOOK" if kv >= 0.95 and waiting >= 5 else "OK", f"KV {100 * kv:.1f} %, running {c['num_requests_running']:.0f}, waiting {waiting:.0f}")
    say("LOOK" if c["num_preemptions_total"] else "OK", f"preemptions since boot: {c['num_preemptions_total']:.0f}")
    say("INFO", f"prefix hit (all tiers): {100 * ratio:.1f} % of {q:.3g} tokens")
    ttft = hist["time_to_first_token_seconds"]
    if quantile(ttft, .5) is not None:
        say("INFO", "first token since boot: " + ", ".join(f"p{int(100 * p)} {quantile(ttft, p):.1f} s" for p in (.5, .95, .99)) + f" ({ttft[float('inf')]:.0f} requests)")
    before = last_saved(out, time.time())
    w = window(before[0].read_text(encoding="utf-8"), text, before[1]) if before else None
    if w:
        say("LOOK" if w["p"][1] > FIRST_TOKEN_LOOK_S else "OK", f"last {before[1] / 60:.0f} min: {w['requests']:.0f} requests, first token "
            + ", ".join(f"p{p} {v:.1f} s" for p, v in zip((50, 95, 99), w["p"]))
            + f", {w['out']:.0f} tok/s out, {w['read']:.0f} prompt tok/s read cold, hit {100 * w['hit']:.1f} % (Hermes trial stops at p95 {FIRST_TOKEN_LOOK_S} s)")
    else:
        say("INFO", "no window to compare: no earlier cycle saved, or the engine restarted since")
    n, slow = slow_share(log)
    if n:
        say("LOOK" if slow > .28 else "OK", f"below 2 tok/s per request: {100 * slow:.0f} % of {n} active intervals (Hermes trial stops at 28 %)")
    s = load(ROOT / "myia_vllm" / "logs" / "fstier_state.json")
    age, guest, cap = age_min(s["ts_utc"]), s["space_checks"]["guest_root"]["free_bytes"] / 1e9, s.get("cap_bytes", -1) / 1e9
    say("LOOK" if age > 35 or guest < 43 or cap <= 0 or s.get("errors_count") else "OK",
        f"fs-tier pruner: {age:.0f} min old, tier {s['bytes_total'] / 1e9:.1f} GB, cap {cap:.1f}, guest free {guest:.0f}, errors {s.get('errors_count')}")


# -- belt --------------------------------------------------------------------------------------

def belt(out):
    conv = max((p for p in NBCODER.glob("conveyor-*") if (p / "live" / "state.json").exists()), key=lambda p: (p / "live" / "state.json").stat().st_mtime)
    s = load(conv / "live" / "state.json")
    age, by = age_min(s["updated"]), collections.Counter(g.get("status") for g in s["grains"].values())
    say("LOOK" if age > 10 else "OK", f"{conv.name}: state {age:.0f} min old; " + ", ".join(f"{k} {v}" for k, v in by.most_common()))
    ticks = [json.loads(x) for x in (conv / "live" / "scheduler.jsonl").read_text(encoding="utf-8").splitlines()[-400:]]
    last, gate = ticks[-1], s.get("last_gate") or {}
    say("INFO", f"last tick {last['ts'][11:19]}Z {last.get('kind')} {last.get('reason', '')}; pending {last.get('pending')}, active {last.get('active')}")
    say("INFO", "last 400 ticks: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(t.get("reason") or t.get("kind") for t in ticks).most_common(6)))
    say("LOOK" if gate.get("verdict") in ("red", "unknown") else "OK", f"gate {gate.get('verdict')} reason={gate.get('reason')} memory={gate.get('host_memory')} commit={gate.get('host_commit_perc')} % disk free={gate.get('disk_free_perc')} %")
    for k, g in s["grains"].items():
        if g.get("status") in ("running", "deferred"):
            say("INFO", f"  {g['status']}: #{g.get('issue')} {k.rsplit('/', 1)[-1]}")
    pend = sum(1 for x in (NBCODER / "feeder" / "pending.jsonl").read_text(encoding="utf-8").splitlines() if x.strip())
    say("LOOK" if (last.get("pending") or 0) + pend < 5 else "OK", f"supply: {last.get('pending')} pending in the queue, {pend} waiting in the feeder (open a batch under 5)")
    feeder = NBCODER / "feeder" / "feeder.log"
    say("LOOK" if time.time() - feeder.stat().st_mtime > 3600 else "OK", f"feeder: last line {(time.time() - feeder.stat().st_mtime) / 60:.0f} min old")
    ps = ("foreach($t in 'vllm-nbcoder-keepalive','vllm-nbcoder-feeder-keepalive'){"
          "\"$t $((Get-ScheduledTask -TaskName $t).State) $((Get-ScheduledTaskInfo -TaskName $t).LastTaskResult)\"};"
          "\"schedulers $(@(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object CommandLine -like '*nb_coder_scheduler.py*').Count)\"")
    rows = [x.strip() for x in run(["powershell", "-NoProfile", "-Command", ps]).splitlines() if x.strip()]
    n = next((int(r.split()[1]) for r in rows if r.startswith("schedulers")), None)
    # Two interpreters (venv launcher + child) make one scheduler.
    say("FAIL" if n is None else "OK" if n in (1, 2) else "LOOK", "; ".join(rows) + " (0x800710E0 on a Running task = the instance is held, not a failure)")


# -- host --------------------------------------------------------------------------------------

def host(out):
    ps = ("$m=Get-CimInstance Win32_PerfRawData_PerfOS_Memory;"
          "'{0} {1} {2}' -f [math]::Round($m.CommittedBytes/1GB,1),[math]::Round($m.CommitLimit/1GB,1),[math]::Round($m.AvailableBytes/1GB,1)")
    used, limit, avail = [float(x.replace(",", ".")) for x in run(["powershell", "-NoProfile", "-Command", ps]).split()]
    pct = 100 * used / limit
    say("LOOK" if pct > COMMIT_LOOK_PCT else "OK", f"commit {used} / {limit} GB = {pct:.1f} %, available memory {avail} GB")
    v = load(STATE / "state" / "memory-headroom-gate.json")
    say("LOOK" if v["level"] != "VERT" or age_min(v["updatedUtc"]) > v["staleAfterMinutes"] else "OK",
        f"Maintenance memory verdict {v['level']} since {v['sinceUtc']}, {v['availableGB']} GB at {v['updatedUtc']}")
    import shutil
    for d in ("C:/", "D:/", "G:/"):
        try:
            u = shutil.disk_usage(d)
            say("INFO", f"{d} {u.free / 2**30:.0f} GiB free of {u.total / 2**30:.0f}")
        except OSError as e:
            say("FAIL", f"{d} {e}")
    probe = "G:/Mon Drive/Synchronisation/RooSync/.vllm-probe.tmp"
    try:
        subprocess.run([sys.executable, "-I", "-c", "import os,sys;open(sys.argv[1],'w').write('probe');os.remove(sys.argv[1])", probe], check=True, timeout=30, stdin=subprocess.DEVNULL)
        say("OK", "G: write probe")
    except (subprocess.SubprocessError, OSError) as e:
        say("LOOK", f"G: write probe failed ({type(e).__name__}): the dashboards may refuse posts, tell roo-extensions")


# -- producers ---------------------------------------------------------------------------------

def producers(out):
    r = load(Path(os.environ["LOCALAPPDATA"]) / "nbaudit" / "last-result.json")
    say("OK" if r.get("ok") and not r.get("consecutive_failures") else "LOOK", f"nbaudit {json.dumps(r)}")
    logs = STATE / "logs"
    lines = (logs / "vllm-watchdog.log").read_text(encoding="utf-8", errors="replace").splitlines()
    say("INFO", f"host watchdog: {lines[-1][:150]}")
    for f in ("vllm-watchdog-undelivered.jsonl", "vllm-watchdog-undelivered.corrupt.jsonl"):
        p = logs / f
        if p.exists() and p.stat().st_size:
            say("LOOK", f"{f}: {len(p.read_text(encoding='utf-8', errors='replace').splitlines())} alert(s) not delivered, post them by hand")
    res = run(["powershell", "-NoProfile", "-Command", "(Get-ScheduledTaskInfo -TaskName 'Watchdog-vLLM-API').LastTaskResult"]).strip()
    say("LOOK" if res == "5" else "INFO", f"Watchdog-vLLM-API LastTaskResult={res} (0 up, 1/2 down seen by the host probe, 5 alert not delivered)")


# -- access ------------------------------------------------------------------------------------

READER = """
import collections, hashlib, json, sys, time
now, rows = time.time(), []
for line in open('/logs/error_sources.jsonl', errors='ignore'):
    try: r = json.loads(line)
    except ValueError: continue
    if now - (r.get('ts') or 0) <= 7 * 3600: rows.append(r)
C = collections.Counter
ip = lambda r: (r.get('x_forwarded_for') or '').split(',')[0].strip()
fp = lambda r: hashlib.sha256(r['auth_prefix'].encode()).hexdigest()[:12] if r.get('auth_prefix') else 'none'
print(json.dumps({
  'n': len(rows), 'first': rows[0]['ts'] if rows else None, 'last': rows[-1]['ts'] if rows else None,
  'status': C(r.get('status') for r in rows).most_common(6),
  'ip': [[i, n, sum(1 for r in rows if ip(r) == i and r.get('status') == 200)] for i, n in C(ip(r) for r in rows).most_common(200) if i],
  'key': [[k, n, sum(1 for r in rows if fp(r) == k and r.get('status') == 200)] for k, n in C(fp(r) for r in rows).most_common(12)],
  'seat': C((r.get('x_claudish_client') or r.get('x_claudish_machine') or (r.get('user_agent') or '?')[:28]) for r in rows).most_common(10),
  'big': sum(1 for r in rows if (r.get('body_bytes') or 0) > 100000)}))
"""


def key_names():
    """{fingerprint: name} of the keys of .env; the value of a key never leaves this function."""
    names = {}
    for line in (ROOT / "myia_vllm" / ".env").read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            v = v.strip().strip("\"'")
            if "KEY" in k.upper() and v:
                names[hashlib.sha256(("Bearer " + v[:17] + "...").encode()).hexdigest()[:12]] = k.strip()
    return names


def known(ip, table):
    return next((label for k, label in table.items() if ip == k or (k[-1] in ".:" and ip.startswith(k))), None)


def access(out):
    docker, name = locate_engine()
    answer = run(docker + ["exec", name, "python3", "-c", READER], timeout=120).splitlines()
    if not answer or not answer[-1].startswith("{"):
        return say("FAIL", f"no access log in {name}: {answer[-1][:120] if answer else 'no answer'}")
    d = json.loads(answer[-1])
    if not d["n"]:
        return say("FAIL", "no request in the engine log over 7 h: blind instrument, or no traffic at all")
    span = (d["last"] - d["first"]) / 60
    say("INFO", f"{d['n']} requests over {span:.0f} min ({d['n'] / max(span, 1):.1f}/min), {d['big']} bodies above 100 KB, status {d['status']}")
    say("INFO", "loaded by: " + ", ".join(f"{k} {n}" for k, n in d["seat"]))
    names = key_names()
    for k, n, ok in d["key"]:
        say("LOOK" if ok and k != "none" and k not in names else "INFO", f"key fp={k} {names.get(k, 'NOT in .env')}: {n} requests, {ok} answered 200")
    if not KNOWN_IPS.exists():
        return say("FAIL", "VLLM_KNOWN_IPS_FILE is missing: external addresses cannot be checked")
    table = load(KNOWN_IPS)
    for ip, n, ok in d["ip"]:
        if ok and not ip.startswith("172."):
            label = known(ip, table)
            say("INFO" if label else "LOOK", f"external {ip}: {n} requests, {ok} answered 200 -- {label or 'UNKNOWN: alert the user in this cycle'}")


# -- condensation ------------------------------------------------------------------------------

def condense(out):
    root = Path("D:/roo-extensions/mcps/internal/servers/roo-state-manager")
    served = load(root / (root / "build-current").read_text(encoding="utf-8").strip() / "build-info.json")["sha"]
    main = run(["git", "ls-remote", "https://github.com/jsboige/jsboige-mcp-servers.git", "refs/heads/main"])[:40]
    say("INFO", f"RooSync build served {served[:10]}, main {main[:10]}" + ("" if served == main else " (late: the owner lane deploys, not us)"))
    files = glob.glob(os.path.join(os.environ["LOCALAPPDATA"], "Temp", "roo-state-manager-logs", f"roosync-{datetime.now(timezone.utc):%Y%m%d}*.log"))
    if not files:
        return say("FAIL", "no RooSync log for today")
    text = "\n".join(Path(f).read_text(encoding="utf-8", errors="replace") for f in files)
    n = {k: text.count(p) for k, p in (("triggers", "Summary exceeds size limit, auto-condensing"), ("condensed", "Auto-condensed Summary (attempt"),
                                       ("first try failed", "Auto-condense Summary attempt 1 failed"), ("truncated", "Auto-condense Summary: LLM did not converge"))}
    say("INFO", f"{len(files)} process logs; summary size guard: " + ", ".join(f"{k} {v}" for k, v in n.items()))


SECTIONS = {f.__name__: f for f in (engine, belt, host, producers, access, condense)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / ".tmp" / f"cycle-{datetime.now(timezone.utc):%Y%m%dT%H%M}")
    ap.add_argument("sections", nargs="*", metavar="section", help=", ".join(SECTIONS))
    a = ap.parse_args()
    if set(a.sections) - set(SECTIONS):
        ap.error(f"unknown section: {sorted(set(a.sections) - set(SECTIONS))}")
    a.out.mkdir(parents=True, exist_ok=True)
    print(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}  raw files: {a.out}")
    for name in a.sections or SECTIONS:
        print(f"\n[{name}]")
        try:
            SECTIONS[name](a.out)
        except Exception as e:                                  # noqa: BLE001 -- one blind section never hides the others
            say("FAIL", f"{name}: {type(e).__name__}: {str(e)[:200]}")
    print(f"\n{dict(counts)}")
    return 2 if counts["FAIL"] else 1 if counts["LOOK"] else 0


if __name__ == "__main__":
    sys.exit(main())
