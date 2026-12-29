"""In which condition does GPU 1 leave the PCIe bus? One recorder, one campaign of separate loads, one report.

GPU 1 (slot 2, bus 02:00.0) was lost twice on 28 Dec 2026 under a mixed load, so nobody could tell the PCIe
path from the power, the heat or the memory of the card. Here each load moves one thing at a time, on the
doubtful card only, while Muse keeps serving on the two healthy ones:

    idle    nothing: does the card fall at rest?
    link    copies both ways at full speed, almost no computing: the PCIe path
    edges   rest, then a short burst: the link changes speed each time
    heat    steady computing, no traffic: heat and constant power
    steps   computing switched on and off, three rhythms: power jumps
    vram    random patterns written and read back over most of the memory: the memory chips
    mixed   computing + small copies + pauses, as an engine does

    PY=C:/Users/MYIA/miniconda3/envs/llmcompressor/python.exe
    $PY gpu1_campaign.py record                 # until the STOP file; started at logon by gpu1_boot.ps1
    $PY gpu1_campaign.py run [--minutes-scale 1] [--only link,heat] [--bus 02:00.0]
    $PY gpu1_campaign.py report [run folder]

The driver counts PCIe errors per card and per lane (`nvidia-smi pci -gErrCnt`): they move long before a card
is lost, and the two healthy cards are the control. On 29 Dec both read 0 after 13 hours of service.
No power cap, no clock lock, nothing elevated. Exit codes of `run`: 0 nothing fell, 3 card lost, 4 a load
hung while the card still answers, 1 refused, 5 stopped by the STOP file.
"""
import argparse
import collections
import datetime
import json
import os
import pathlib
import re
import statistics
import subprocess
import sys
import threading
import time

ROOT = pathlib.Path(os.environ.get("GPU1_OUT", "D:/vllm/.tmp/gpu1"))
STOP = ROOT / "STOP"
STATE = ROOT / "state.json"            # what the previous boots already showed
SLOTS = {"01:00.0": "slot 1", "02:00.0": "slot 2", "72:00.0": "slot 3"}
SUSPECT = "02:00.0"
MINUTES = collections.OrderedDict(idle=10, link=15, edges=15, heat=20, steps=15, vram=10, mixed=35)
COUNTERS = {"replay": 94, "rollover": 95, "recovery": 169, "correctable": 173, "naks_rx": 174, "receiver": 175,
            "bad_tlp": 176, "naks_tx": 177, "bad_dllp": 178, "non_fatal": 179, "fatal": 180, "unsupported": 181,
            "lcrc": 182}
ERRORS = [k for k in COUNTERS if k != "recovery"]      # a recovery is also what a normal change of speed does
LANES = range(8)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-4] + "Z"


def say(text):
    print(f"[{now()}] {text}", flush=True)


def boot_id():
    ms = __import__("ctypes").windll.kernel32.GetTickCount64
    ms.restype = __import__("ctypes").c_uint64
    return time.strftime("%Y%m%dT%H%MZ", time.gmtime(round((time.time() - ms() / 1000) / 120) * 120))


# ---------------------------------------------------------------- reading a card

def nvml():
    import pynvml
    pynvml.nvmlInit()
    return pynvml


def handle(n, bus):
    return n.nvmlDeviceGetHandleByPciBusId(("00000000:" + bus).encode())


def counters(n, h):
    """Error counters since the driver started. A field the card does not know is left out."""
    asked = [(v, 0) for v in COUNTERS.values()] + [(183, lane) for lane in LANES]
    out, lanes = {}, []
    for (fid, _), name, v in zip(asked, list(COUNTERS) + ["lane"] * len(LANES), n.nvmlDeviceGetFieldValues(h, asked)):
        if v.nvmlReturn:
            continue
        value = {0: v.value.dVal, 1: v.value.uiVal, 2: v.value.ulVal, 3: v.value.ullVal}.get(v.valueType, v.value.ullVal)
        if name == "lane":
            lanes.append(value)
        else:
            out[name] = value
    if lanes:
        out["lanes"] = lanes
    return out


def sample(n, h):
    power = n.nvmlDeviceGetFieldValues(h, [186])[0]
    use = n.nvmlDeviceGetUtilizationRates(h)
    return {"w": (power.value.uiVal if not power.nvmlReturn else n.nvmlDeviceGetPowerUsage(h)) / 1000,
            "c": n.nvmlDeviceGetTemperature(h, 0), "sm": n.nvmlDeviceGetClockInfo(h, 1), "mem": n.nvmlDeviceGetClockInfo(h, 2),
            "util": use.gpu, "p": n.nvmlDeviceGetPerformanceState(h),
            "gen": n.nvmlDeviceGetCurrPcieLinkGeneration(h), "x": n.nvmlDeviceGetCurrPcieLinkWidth(h),
            "why": n.nvmlDeviceGetCurrentClocksThrottleReasons(h), "mib": n.nvmlDeviceGetMemoryInfo(h).used >> 20}


class Out:
    """Appends JSON lines and forces them to the disk: the machine may freeze with the card."""
    def __init__(self, path):
        self.f, self.lock, self.last = open(path, "a", encoding="utf-8", newline="\n"), threading.Lock(), 0.0

    def put(self, **row):
        with self.lock:
            self.f.write(json.dumps({"t": now(), **row}) + "\n")
            if row.get("kind") != "s" or time.time() - self.last > 1:
                self.f.flush()
                os.fsync(self.f.fileno())
                self.last = time.time()


def watch_card(out, bus, hz):
    n, h, tick, lost = nvml(), None, 0, False
    while not STOP.exists():
        t0 = time.time()
        try:
            h = h or handle(n, bus)
            if lost:
                out.put(kind="back", bus=bus)
                lost = False
            if tick % (2 * hz) == 0:
                out.put(kind="c", bus=bus, **counters(n, h))
            out.put(kind="s", bus=bus, **sample(n, h))
        except n.NVMLError as e:
            if not lost:
                out.put(kind="lost", bus=bus, error=str(e))
                say(f"{SLOTS[bus]} {bus}: {e}")
            lost, h = True, None
            time.sleep(5)
        tick += 1
        time.sleep(max(0.0, 1 / hz - (time.time() - t0)))


def windows_events(seconds):
    """PCIe (WHEA) and NVIDIA driver events of the last `seconds`, as (time, provider, id, detail)."""
    q = ("*[System[Provider[@Name='Microsoft-Windows-WHEA-Logger' or @Name='nvlddmkm'] and "
         f"TimeCreated[timediff(@SystemTime) <= {int(seconds * 1000)}]]]")
    r = subprocess.run(["wevtutil", "qe", "System", "/q:" + q, "/f:xml"], capture_output=True, timeout=60)
    if r.returncode:
        raise OSError(r.stderr.decode("utf-8", "replace").strip()[:200])
    rows = []
    for x in re.findall(r"<Event .*?</Event>", r.stdout.decode("utf-8", "replace"), re.S):
        def field(name):
            m = re.search(rf"<Data Name='{name}'>([^<]*)<", x)
            return m.group(1) if m else ""
        when = re.search(r"SystemTime='([^']+)'", x).group(1)[:22] + "Z"
        who = re.search(r"Provider Name='([^']+)'", x).group(1)
        num = re.search(r"<EventID[^>]*>(\d+)<", x).group(1)
        if field("UncorrectableErrorStatus"):
            def h(k):
                v = field(k) or "0"
                return int(v, 16) if v.lower().startswith("0x") else int(v)
            detail = (f"port {h('Bus'):02x}:{h('Device'):02x}.{h('Function')} uncorrectable={field('UncorrectableErrorStatus')} "
                      f"corrected={field('CorrectableErrorStatus')}")
        else:
            detail = " ".join(re.findall(r"<Data[^>]*>([^<]+)<", x))[:300]
        rows.append((when, who, num, detail))
    return rows


def watch_events(out):
    seen, bad = set(), 0
    while not STOP.exists():
        try:
            for row in windows_events(60 if seen or bad else 3600):
                if row not in seen:
                    seen.add(row)
                    out.put(kind="event", when=row[0], provider=row[1], id=row[2], detail=row[3])
            bad = 0
        except (OSError, subprocess.TimeoutExpired) as e:
            bad += 1
            if bad == 1:
                out.put(kind="event_reader_down", error=str(e))
        time.sleep(5)


def watch_rails(out):
    """12 V at the 16-pin plug, hot spot and memory temperature, when HWiNFO shares its sensors (needs its own start)."""
    import ctypes
    import struct
    k = ctypes.windll.kernel32
    k.OpenFileMappingW.restype = k.MapViewOfFile.restype = ctypes.c_void_p
    k.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]
    k.UnmapViewOfFile.argtypes = k.CloseHandle.argtypes = [ctypes.c_void_p]
    said = False
    while not STOP.exists():
        shared = k.OpenFileMappingW(4, False, "Global\\HWiNFO_SENS_SM2")
        view = k.MapViewOfFile(shared, 4, 0, 0, 0) if shared else None
        if view:
            so, ss, sn, ro, rs, rn = struct.unpack_from("<IIIIII", ctypes.string_at(view, 44), 20)
            raw = ctypes.string_at(view, ro + rs * rn)
            k.UnmapViewOfFile(view)
        if shared:
            k.CloseHandle(shared)
        if not view:
            time.sleep(15)
            continue

        def text(b):
            return b.split(b"\0", 1)[0].decode("latin-1")
        names = [text(raw[so + i * ss + 8:so + i * ss + 136]) for i in range(sn)]
        rows = {}
        for i in range(rn):
            o = ro + i * rs
            idx = struct.unpack_from("<I", raw, o + 4)[0]
            label = text(raw[o + 12:o + 140])
            if idx < sn and "GPU" in names[idx] and re.search(r"16-pin|HVPWR|PCIe \+?12V|Hot ?Spot|Memory Junction|Input", label, re.I):
                rows.setdefault(names[idx], {})[label] = round(struct.unpack_from("<d", raw, o + 284)[0], 3)
        if rows:
            out.put(kind="rails", rails=rows)
            if not said:
                say("HWiNFO sensors: " + ", ".join(f"{a}: {len(b)}" for a, b in rows.items()))
                said = True
        time.sleep(1)


def cmd_record(a):
    ROOT.mkdir(parents=True, exist_ok=True)
    out = Out(ROOT / f"record_{boot_id()}.jsonl")
    out.put(kind="start", pid=os.getpid(), boot=boot_id())
    say(f"recording to {out.f.name}")
    work = [threading.Thread(target=watch_card, args=(out, bus, a.hz), daemon=True) for bus in SLOTS]
    work += [threading.Thread(target=f, args=(out,), daemon=True) for f in (watch_events, watch_rails)]
    for t in work:
        t.start()
    while not STOP.exists():
        time.sleep(2)
    out.put(kind="stop")
    return 0


# ---------------------------------------------------------------- the loads (child process, one card visible)

def cmd_load(a):
    import torch
    dev = torch.device("cuda:0")
    end = time.time() + a.seconds
    done = collections.Counter()
    beat = [0.0]

    def tick(force=False):
        if force or time.time() - beat[0] > 5:
            beat[0] = time.time()
            print(json.dumps({"t": now(), **done}), flush=True)
        return time.time() < end

    def square(size):
        return torch.randn(size, size, device=dev, dtype=torch.float16), torch.randn(size, size, device=dev, dtype=torch.float16)

    def pinned(mib):
        n = mib << 18
        return torch.ones(n, dtype=torch.float32).pin_memory(), torch.zeros(n, device=dev, dtype=torch.float32)

    def both_ways(up, down, s_up, s_down, seconds):
        stop = time.time() + seconds
        while time.time() < stop and tick():
            with torch.cuda.stream(s_up):
                up[1].copy_(up[0], non_blocking=True)
            with torch.cuda.stream(s_down):
                down[0].copy_(down[1], non_blocking=True)
            torch.cuda.synchronize()
            done["gb"] += 2 * up[0].numel() * 4 / 1e9

    def compute(m, seconds):
        stop = time.time() + seconds
        while time.time() < stop:
            for _ in range(4):
                m[0] @ m[1]
            torch.cuda.synchronize()
            done["products"] += 4

    tick(True)
    if a.phase in ("link", "edges"):
        up, down, s1, s2 = pinned(256), pinned(256), torch.cuda.Stream(), torch.cuda.Stream()
        while tick():
            both_ways(up, down, s1, s2, 5 if a.phase == "link" else 3)
            if a.phase == "edges":
                stop = min(end, time.time() + 20)      # long enough for the link to go down to its rest speed
                while time.time() < stop:
                    time.sleep(1)
                    tick()
                done["bursts"] += 1
    elif a.phase == "heat":
        m = square(a.size)
        while tick():
            compute(m, 2)
    elif a.phase == "steps":
        m = square(4096)
        periods = (2.0, 0.2, 0.04)
        start = time.time()
        while tick():
            period = periods[min(2, int(3 * (time.time() - start) / a.seconds))]
            compute(m, period / 2)
            time.sleep(period / 2)
            done["steps"] += 1
    elif a.phase == "vram":
        blocks, seed = max(1, int(a.gb * 2)), 0         # blocks of 512 MiB, and one more to write the pattern again
        cells = [torch.empty(1 << 26, dtype=torch.int64, device=dev) for _ in range(blocks)]
        again = torch.empty_like(cells[0])
        while tick():
            for i, c in enumerate(cells):
                torch.cuda.manual_seed(seed + i)
                c.random_()
            torch.cuda.synchronize()
            for i, c in enumerate(cells):
                torch.cuda.manual_seed(seed + i)
                again.random_()
                done["bad_words"] += int((c != again).sum())
                done["gib_checked"] += 0.5
                tick()
            seed += blocks
    elif a.phase == "mixed":
        m, up, down = square(4096), pinned(16), pinned(16)
        s1, s2, start, n = torch.cuda.Stream(), torch.cuda.Stream(), time.time(), 0
        while tick():
            compute(m, 0.03)
            both_ways(up, down, s1, s2, 0.002)
            n += 1
            if n % 600 == 0:                            # a long prompt, then a pause between two requests
                compute(m, 5)
                time.sleep(3)
    tick(True)
    return 0


# ---------------------------------------------------------------- the campaign

def answers(bus):
    """The card answers in a fresh process, so that a stuck NVML handle of ours cannot lie."""
    code = ("import sys,json;sys.path.insert(0,sys.argv[1]);import gpu1_campaign as g;n=g.nvml();h=g.handle(n,sys.argv[2]);"
            "print(json.dumps({'uuid':n.nvmlDeviceGetUUID(h),'c':g.counters(n,h),'s':g.sample(n,h)}))")
    try:
        r = subprocess.run([sys.executable, "-c", code, str(pathlib.Path(__file__).parent), bus], capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout) if r.returncode == 0 else {"error": (r.stderr.strip().splitlines() or ["?"])[-1][:200]}
    except subprocess.TimeoutExpired:
        return {"error": "no answer in 60 s"}


def order(only):
    """The phase that lost the card last time goes first: does it fall there again?"""
    names = only.split(",") if only else list(MINUTES)
    state = json.loads(STATE.read_text()) if STATE.exists() else []
    last = next((r["phase"] for r in reversed(state) if r["result"] == "lost"), None)
    return [last] + [x for x in names if x != last] if last in names else names


def cmd_run(a):
    out_dir = ROOT / f"run_{time.strftime('%Y%m%dT%H%MZ', time.gmtime())}_{a.bus[:2]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = Out(out_dir / "phases.jsonl")
    first = answers(a.bus)
    if "error" in first:
        say(f"REFUSED: {a.bus} does not answer: {first['error']}")
        out.put(kind="refused", bus=a.bus, error=first["error"])
        return 1
    uuid = first["uuid"] if isinstance(first["uuid"], str) else first["uuid"].decode()
    out.put(kind="campaign", bus=a.bus, uuid=uuid, boot=boot_id(), scale=a.minutes_scale, order=order(a.only))
    say(f"{SLOTS.get(a.bus)} {a.bus} {uuid} gen {first['s']['gen']} x{first['s']['x']}; order {', '.join(order(a.only))}; {out_dir}")
    code = 0
    while True:
        for phase in order(a.only):
            if STOP.exists():
                return 5
            code = one_phase(a, phase, uuid, out)
            if code:
                break
            time.sleep(min(60, 60 * a.minutes_scale))
        if code or not a.repeat:
            break
    cmd_report(argparse.Namespace(folder=str(out_dir)))
    return code


def one_phase(a, phase, uuid, out):
    seconds = MINUTES[phase] * 60 * a.minutes_scale
    before = {b: answers(b) for b in SLOTS}
    out.put(kind="begin", phase=phase, seconds=seconds, before=before)
    say(f"{phase}: {seconds / 60:.1f} min")
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": uuid, "CUDA_DEVICE_ORDER": "PCI_BUS_ID"}
    child, beat, work = None, [time.time()], [{}]
    if phase != "idle":
        child = subprocess.Popen([sys.executable, "-u", __file__, "load", phase, "--seconds", str(seconds), "--gb", str(a.gb),
                                  "--size", str(a.size)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")

        def read():
            tail = collections.deque(maxlen=15)
            for line in child.stdout:
                beat[0] = time.time()
                try:
                    work[0] = json.loads(line)
                except ValueError:
                    tail.append(line.rstrip()[:300])
            work.append(list(tail))
        threading.Thread(target=read, daemon=True).start()
    t0, result, n, h = time.time(), "held", nvml(), None
    while True:
        time.sleep(1)
        try:
            h = h or handle(n, a.bus)
            n.nvmlDeviceGetTemperature(h, 0)
        except n.NVMLError as e:
            result = "lost"
            say(f"{phase}: CARD LOST after {time.time() - t0:.0f} s: {e}")
            break
        if child is None:
            if time.time() - t0 >= seconds or STOP.exists():
                break
        elif child.poll() is not None:
            result = "held" if child.returncode == 0 else "failed"
            break
        elif time.time() - beat[0] > 120:
            result = "hung"
            break
        elif STOP.exists():
            result = "stopped"
            break
    ran = time.time() - t0
    if child and child.poll() is None:
        child.kill()
    time.sleep(8 if result != "held" else 2)
    after = {b: answers(b) for b in SLOTS}
    if result in ("failed", "hung") and "error" in after[a.bus]:
        result = "lost"
    try:
        events = windows_events(ran + 40)
    except (OSError, subprocess.TimeoutExpired) as e:
        events = [("", "event reader", "", str(e))]
    row = {"phase": phase, "result": result, "ran": round(ran, 1), "work": work[0], "after": after, "events": events,
           "child": work[1] if len(work) > 1 and result != "held" else []}
    out.put(kind="end", **row)
    if a.bus == SUSPECT and a.minutes_scale >= 0.5:
        state = json.loads(STATE.read_text()) if STATE.exists() else []
        STATE.write_text(json.dumps(state + [{"t": now(), "boot": boot_id(), "uuid": uuid, "phase": phase, "result": result, "ran": round(ran)}], indent=1))
    moved = {b: moves(before[b], after[b]) for b in SLOTS}
    say(f"{phase}: {result} after {ran:.0f} s, work {work[0]}, PCIe errors {moved}, {len(events)} Windows event(s)")
    return {"held": 0, "lost": 3, "hung": 4, "failed": 4, "stopped": 5}[result]


def moves(before, after):
    if "c" not in before or "c" not in after:
        return "card gone" if "c" in before else "not read"
    d = {k: after["c"].get(k, 0) - before["c"].get(k, 0) for k in COUNTERS}
    d = {k: v for k, v in d.items() if v}
    lanes = {i: y - x for i, (x, y) in enumerate(zip(before["c"].get("lanes", []), after["c"].get("lanes", []))) if y != x}
    return {**d, **({"lanes": lanes} if lanes else {})}


# ---------------------------------------------------------------- the report

READING = {
    "link": "traffic alone: the path between the port and the card (contact, riser, port). Remedy to try: reseat, swap the riser, "
            "slot 2 forced to Gen3 in the BIOS",
    "edges": "the change of speed of the link. Remedy to try: slot 2 at a fixed speed (Gen3) in the BIOS",
    "heat": "steady computing without traffic: heat or power supply of the card. Look at the temperatures and the 12 V",
    "steps": "power jumps: 16-pin plug, cable or power supply. Remedy to try: change the cable, then cap the power",
    "vram": "the memory of the card: the card itself is faulty",
    "idle": "at rest: neither load nor heat; the slot, the plug, or a card that is dying",
    "mixed": "only the mix: no single cause is isolated, compare the counters of the other phases",
}


def cmd_report(a):
    folder = pathlib.Path(a.folder) if a.folder else max(ROOT.glob("run_*"), key=lambda p: p.stat().st_mtime)
    rows = [json.loads(x) for x in (folder / "phases.jsonl").read_text(encoding="utf-8").splitlines()]
    head = next(r for r in rows if r["kind"] == "campaign")
    samples = []
    for rec in ROOT.glob("record_*.jsonl"):        # by time, not by boot name: the clock may be set after the logon
        with open(rec, encoding="utf-8") as f:
            samples += [json.loads(x) for x in f if x.startswith('{"t": "') and x.endswith("}\n") and rows[0]["t"] <= x[7:31] <= rows[-1]["t"]]
    bus, lines, begin, seen = head["bus"], [], None, []
    lines.append(f"# {SLOTS.get(bus)} {bus}, {head['uuid']}, boot {head['boot']}\n")
    lines.append("| phase | result | min | W median / max | °C max | link gen seen | GB copied | PCIe errors, this card | same, two other cards | Windows events |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["kind"] == "begin":
            begin = r
        if r["kind"] != "end":
            continue
        s = [x for x in samples if x["kind"] == "s" and x["bus"] == bus and begin["t"] <= x["t"] <= r["t"]]
        w = [x["w"] for x in s] or [0]
        gens = sorted({x["gen"] for x in s})
        mine = moves(begin["before"][bus], r["after"][bus])
        others = [moves(begin["before"][b], r["after"][b]) for b in SLOTS if b != bus]
        lines.append(f"| {r['phase']} | **{r['result']}** | {r['ran'] / 60:.1f} | {statistics.median(w):.0f} / {max(w):.0f} | "
                     f"{max([x['c'] for x in s] or [0])} | {gens} | {r['work'].get('gb', 0):.0f} | {mine} | {others} | {len(r['events'])} |")
        seen.append((r, mine))
    lines.append("")
    for r, mine in seen:
        bad = isinstance(mine, dict) and any(k in mine for k in ERRORS + ["lanes"])
        if r["result"] == "lost" or bad:
            lines.append(f"- **{r['phase']}**, {'card lost' if r['result'] == 'lost' else 'PCIe errors counted'}: {READING[r['phase']]}.")
        if r["work"].get("bad_words"):
            lines.append(f"- **{r['phase']}**: {r['work']['bad_words']} memory words read back wrong: the card itself is faulty.")
        for e in r["events"][:12]:
            lines.append(f"  - {r['phase']}: {e[0]} {e[1]} id {e[2]} {e[3]}")
    if not any(r["result"] == "lost" for r, _ in seen):
        lines.append("- Nothing fell. This does not prove a repair: the first loss came more than a day after a boot.")
    text = "\n".join(lines) + "\n"
    (folder / "report.md").write_text(text, encoding="utf-8", newline="\n")
    print(text, flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("record")
    p.add_argument("--hz", type=int, default=5)
    p = sub.add_parser("run")
    p.add_argument("--bus", default=SUSPECT, choices=list(SLOTS))
    p.add_argument("--only", help="phases, comma-separated")
    p.add_argument("--minutes-scale", type=float, default=1.0)
    p.add_argument("--gb", type=float, default=20, help="memory tested by the vram phase")
    p.add_argument("--size", type=int, default=12288, help="matrix side of the heat phase")
    p.add_argument("--repeat", action="store_true", help="again and again until a loss or the STOP file")
    p = sub.add_parser("load")
    p.add_argument("phase", choices=[x for x in MINUTES if x != "idle"])
    p.add_argument("--seconds", type=float, required=True)
    p.add_argument("--gb", type=float, default=20)
    p.add_argument("--size", type=int, default=12288)
    p = sub.add_parser("report")
    p.add_argument("folder", nargs="?")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return {"record": cmd_record, "run": cmd_run, "load": cmd_load, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
