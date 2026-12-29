"""Two hours with the three cards computing together: the test of the 30 Dec visit (Maintenance#739).

GPU 1 left the PCIe bus twice on 28 Dec, both times while the three cards were computing. After the
cards are reseated (or swapped), this script loads the three at once, watches them, and writes a
verdict. It never touches the prod containers.

    python -I three_card_load.py check                 # read-only: are the three cards there and ready
    python -I three_card_load.py start [--apply]       # second Muse on the card prod does not use (dry by default)
    python -I three_card_load.py load --minutes 120    # load + watch + verdict, exit 0 held, 3 lost
    python -I three_card_load.py stop                  # removes the second Muse

Prod must already serve :5002 on two of the three cards, whichever they are: `start` takes the third one.
The cards are named by bus and by UUID, never by index: a lost card or a swap renumbers them.
The prod engine keeps its own traffic; the script only tops it up when fewer than `--prod-floor`
requests run, because the host reboot empties the fleet for a while.
"""
import argparse
import csv
import json
import os
import pathlib
import statistics
import subprocess
import sys
import threading
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[3]
SLOTS = {"01:00.0": "slot 1", "02:00.0": "slot 2", "72:00.0": "slot 3"}   # bus of each slot, 29 Dec
FREE_MIB = 4000                # below this a card is free; each prod card holds more than 20 000 MiB
PROD, SPARE = 5002, 5012
SPARE_NAME = "myia-vllm-muse15-charge"
MODEL = "muse-glimmer-15-30b"
QUERY = ("index,uuid,pci.bus_id,pcie.link.gen.gpucurrent,pcie.link.width.current,power.draw,power.limit,"
         "temperature.gpu,utilization.gpu,memory.used")
FIELDS = ["index", "uuid", "bus", "gen", "width", "watts", "limit", "temp", "util", "mib"]
BUSY = 50                      # % of use from which a card counts as computing
TOGETHER = 0.90                # share of samples where the three cards must compute
PROMPT = ("Ecris en detail, etape par etape, comment un compilateur transforme une boucle en code machine : "
          "analyse, representation intermediaire, vectorisation, allocation des registres. Passe %d. ")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def say(text):
    print(f"[{now()}] {text}", flush=True)


def parse_cards(out):
    """nvidia-smi CSV -> {bus: row}. A lost card has no row: its message goes to stderr."""
    cards = {}
    for row in csv.reader(out.splitlines(), skipinitialspace=True):
        if len(row) != len(FIELDS):
            continue
        card = dict(zip(FIELDS, row))
        card["bus"] = card["bus"].split(":", 1)[1].lower()
        for k in ("gen", "width", "watts", "limit", "temp", "util", "mib"):
            try:
                card[k] = float(card[k])
            except ValueError:     # "[N/A]" or "[GPU is lost]"
                card[k] = None
        cards[card["bus"]] = card
    return cards


def read_cards():
    r = subprocess.run(["nvidia-smi", f"--query-gpu={QUERY}", "--format=csv,noheader,nounits"],
                       capture_output=True, text=True, timeout=60)
    return parse_cards(r.stdout), r.stderr.strip()


def readable(cards):
    """Buses whose card answers with real numbers."""
    return {b for b, c in cards.items() if c["util"] is not None and c["watts"] is not None}


def bus_events(since):
    """PCIe (WHEA) and NVIDIA driver events since `since` (UTC epoch), or None when the log cannot be read.

    One event = (time, provider, id, detail). A WHEA detail names the root port and the two error registers:
    both losses of 28 Dec read `00:01.1`, uncorrectable 0x4000 then 0x100000.
    """
    ps = r"""
$t = [DateTimeOffset]::FromUnixTimeSeconds(SINCE).LocalDateTime; $bad = 0
foreach ($p in 'Microsoft-Windows-WHEA-Logger', 'nvlddmkm') {
  try {
    Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName=$p; StartTime=$t} -ErrorAction Stop | ForEach-Object {
      $x = @(([xml]$_.ToXml()).Event.EventData.Data); $d = @{}; foreach ($k in $x) { if ($k.Name) { $d[$k.Name] = $k.'#text' } }
      if ($d.ContainsKey('UncorrectableErrorStatus')) {
        $s = '{0:x2}:{1:x2}.{2} uncorrectable={3} corrected={4}' -f [int]$d.Bus, [int]$d.Device, [int]$d.Function, $d.UncorrectableErrorStatus, $d.CorrectableErrorStatus
      } else { $s = (($x | ForEach-Object { if ($_ -is [string]) { $_ } else { $_.'#text' } }) -join ' ') }
      $_.TimeCreated.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') + '|' + $_.ProviderName + '|' + $_.Id + '|' + $s
    }
  } catch { if ($_.FullyQualifiedErrorId -notmatch 'NoMatchingEventsFound') { $bad++ } }
}
"unread=$bad"
""".replace("SINCE", str(int(since)))
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, errors="replace", timeout=120)
    lines = [x.strip() for x in r.stdout.splitlines() if x.strip()]
    if not lines or lines[-1] != "unread=0":
        return None
    return sorted(tuple(x.split("|", 3)) for x in lines[:-1])


def free_bus(cards):
    """The one card that nobody uses, or None. Prod runs on slots 1 and 2, or 1 and 3 since 29 Dec."""
    free = [b for b in SLOTS if (cards.get(b) or {}).get("mib") is not None and cards[b]["mib"] <= FREE_MIB]
    return free[0] if len(free) == 1 else None


def study_pids():
    """Processes of `gpu1_campaign.py run|load`: between two loads they leave the card empty and at rest."""
    ps = ("(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" -ErrorAction Stop | "
          "Where-Object { $_.CommandLine -match 'gpu1_campaign.py.* (run|load)' }).ProcessId; 'read'")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, errors="replace", timeout=60)
    lines = r.stdout.split()
    return lines[:-1] if lines and lines[-1] == "read" else None


def broken_link(event):
    """A PCIe event whose uncorrectable register is not zero: what both losses left in the log."""
    return "WHEA" in event[1] and "uncorrectable=" in event[3] and "uncorrectable=0x0 " not in event[3]


def verdict(samples, events, minutes, wanted=tuple(SLOTS)):
    """(held, reasons). Held = the three cards answered and computed together, with no driver event."""
    why = []
    if not samples:
        return False, ["no sample"]
    lost = next((s for s in samples if not set(wanted) <= set(s["ok"])), None)
    if lost:
        gone = sorted(set(wanted) - set(lost["ok"]))
        why.append(f"card lost at {lost['t']}: {', '.join(f'{SLOTS.get(b, b)} ({b})' for b in gone)}")
    together = sum(all((s["util"].get(b) or 0) >= BUSY for b in wanted) for s in samples) / len(samples)
    if together < TOGETHER:
        why.append(f"the three cards computed together in {together:.0%} of the samples, {TOGETHER:.0%} wanted")
    span = (samples[-1]["epoch"] - samples[0]["epoch"]) / 60
    if span < minutes * 0.98:
        why.append(f"{span:.0f} min measured, {minutes} wanted")
    if events is None:
        why.append("the Windows event log could not be read")
    else:
        driver = [e for e in events if e[1] == "nvlddmkm"]
        if driver:
            why.append(f"{len(driver)} NVIDIA driver event(s), first {driver[0][0]} id {driver[0][2]} {driver[0][3]}")
        link = [e for e in events if broken_link(e)]
        if link:
            why.append(f"{len(link)} uncorrectable PCIe error(s), first {link[0][0]} {link[0][3]}")
    return not why, why


def summary(samples, events):
    out = {"samples": len(samples), "from": samples[0]["t"], "to": samples[-1]["t"], "cards": {}}
    for bus, slot in SLOTS.items():
        for key in ("watts", "util", "temp"):
            v = [s[key][bus] for s in samples if s[key].get(bus) is not None]
            if v:
                out["cards"].setdefault(slot, {"bus": bus, "uuid": samples[0]["uuid"].get(bus)})[key] = {
                    "median": statistics.median(v), "max": max(v)}
    totals = [sum(x for x in s["watts"].values() if x) for s in samples]
    out["watts_three_cards"] = {"median": statistics.median(totals), "max": max(totals)}
    out["pcie_events"] = None if events is None else [f"{e[0]} id {e[2]} {e[3]}" for e in events if "WHEA" in e[1]]
    out["driver_events"] = None if events is None else [e for e in events if e[1] == "nvlddmkm"]
    return out


def http(port, path, payload=None, key=None, timeout=900):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    data = json.dumps(payload).encode() if payload is not None else None
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", data, headers), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def healthy(port):
    try:
        http(port, "/health", timeout=10)
        return True
    except OSError:
        return False


def running(port):
    try:
        text = http(port, "/metrics", timeout=20)
        return sum(float(x.rsplit(" ", 1)[1]) for x in text.splitlines() if x.startswith("vllm:num_requests_running"))
    except (OSError, ValueError):
        return None


def api_key():
    """Read in-process, never printed nor passed on a command line."""
    env = pathlib.Path(os.environ.get("MUSE_ENV_FILE", "D:/vllm/myia_vllm/.env"))
    for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("VLLM_API_KEY_MEDIUM="):
            return line.split("=", 1)[1].strip()
    return None


def stream(port, n, key, stop, count, floor=None):
    """One client in a loop. With `floor`, it sends only when fewer than `floor` requests run."""
    i = n
    while not stop.is_set():
        if floor is not None and (running(port) or 0) >= floor:
            stop.wait(5)
            continue
        i += 1000
        try:
            http(port, "/v1/completions", {"model": MODEL, "prompt": PROMPT % i, "max_tokens": 1024,
                                           "ignore_eos": True, "temperature": 0.8}, key)
            count["ok"] += 1
        except OSError:
            count["error"] += 1
            stop.wait(5)


def cmd_check(_):
    cards, err = read_cards()
    good = readable(cards)
    for bus, slot in SLOTS.items():
        c = cards.get(bus)
        say(f"{slot} {bus}: " + ("ABSENT" if bus not in good else
            f"{c['uuid']} PCIe gen {c['gen']:.0f} x{c['width']:.0f}, {c['watts']:.0f} W of {c['limit']:.0f}, "
            f"{c['util']:.0f} %, {c['mib']:.0f} MiB"))
    for bus in sorted(set(cards) - set(SLOTS)):
        say(f"card at an unknown bus {bus}: {cards[bus]['uuid']} -> correct SLOTS before the test")
    if err:
        say("nvidia-smi: " + err.splitlines()[0])
    say(f"prod :{PROD} {'answers' if healthy(PROD) else 'does not answer'}; second engine :{SPARE} "
        f"{'answers' if healthy(SPARE) else 'does not answer'}")
    ready = set(SLOTS) <= good
    say("three cards present" if ready else f"NOT READY: {len(good)} card(s) of 3")
    return 0 if ready else 1


def cmd_start(a):
    cards, _ = read_cards()
    if not set(SLOTS) <= readable(cards):
        say(f"REFUSED: {len(readable(cards))} card(s) of 3 answer")
        return 1
    if not healthy(PROD):
        say(f"REFUSED: prod does not answer on :{PROD}; start it first")
        return 1
    bus = free_bus(cards)
    if bus is None:
        say("REFUSED: exactly one free card is needed: "
            + ", ".join(f"{slot} holds {cards[b]['mib']:.0f} MiB" for b, slot in SLOTS.items()))
        return 1
    pids = study_pids()
    if pids != []:
        say("REFUSED: " + ("the process list could not be read" if pids is None else
            f"the study of GPU 1 still runs (pid {', '.join(pids)}): create D:/vllm/.tmp/gpu1/STOP and wait for it to end"))
        return 1
    card = cards[bus]
    say(f"second engine on {SLOTS[bus]} ({bus})")
    script = "/mnt/" + str(HERE / "serve_muse_single_card_wsl.sh").replace("\\", "/").replace(":", "", 1)
    script = script[:5] + script[5].lower() + script[6:]
    cmd = ["wsl.exe", "-d", "Ubuntu", "--exec", "env", f"CNAME={SPARE_NAME}", f"PORT={SPARE}", f"CUDA_DEVS={card['uuid']}",
           f"CHECK_GPUS={card['uuid']}", "KV_GB=0", "MEMORY=32g", "MUSE_GQA_ATTN=1", "LOGS=/home/user/vllm/charge-logs", "bash", script]
    say(("RUN " if a.apply else "DRY ") + " ".join(cmd))
    return subprocess.run(cmd).returncode if a.apply else 0


def cmd_stop(_):
    return subprocess.run(["wsl.exe", "-d", "Ubuntu", "--exec", "docker", "rm", "-f", SPARE_NAME]).returncode


def cmd_load(a):
    wanted = tuple(a.only.split(",")) if a.only else tuple(SLOTS)
    cards, _ = read_cards()
    if not set(wanted) <= readable(cards):
        say(f"REFUSED: {len(readable(cards))} card(s) answer, wanted {', '.join(wanted)}")
        return 1
    for port in (PROD, SPARE) if not a.only else ():
        if not healthy(port):
            say(f"REFUSED: nothing answers on :{port}")
            return 1
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    key, stop = api_key(), threading.Event()
    counts = {"prod": {"ok": 0, "error": 0}, "spare": {"ok": 0, "error": 0}}
    work = [threading.Thread(target=stream, args=(PROD, n, key, stop, counts["prod"], a.prod_floor), daemon=True)
            for n in range(a.prod_floor)]
    if not a.only:
        work += [threading.Thread(target=stream, args=(SPARE, n, key, stop, counts["spare"]), daemon=True)
                 for n in range(a.streams)]
    for t in work:
        t.start()
    # The clock starts when every wanted card computes, not when the clients start.
    t_ready = time.time()
    while time.time() - t_ready < 600:
        cards, _ = read_cards()
        if not set(wanted) <= readable(cards):
            break
        if all(cards[b]["util"] >= BUSY for b in wanted):
            break
        time.sleep(5)
    t0, samples, last_log = time.time(), [], 0.0
    say(f"START: {len(wanted)} card(s) computing together; end at "
        + time.strftime("%H:%M:%SZ", time.gmtime(t0 + a.minutes * 60)))
    with open(out / "samples.jsonl", "w", encoding="utf-8", newline="\n") as f:
        while True:
            try:
                cards, err = read_cards()
            except subprocess.TimeoutExpired:
                cards, err = {}, "nvidia-smi did not answer in 60 s"
            s = {"t": now(), "epoch": time.time(), "ok": sorted(readable(cards)), "err": err[:200]}
            for k in ("watts", "util", "temp", "uuid"):
                s[k] = {b: c[k] for b, c in cards.items()}
            samples.append(s)
            f.write(json.dumps(s) + "\n")
            f.flush()
            if not set(wanted) <= set(s["ok"]):
                say(f"CARD LOST: {', '.join(sorted(set(wanted) - set(s['ok'])))} | {err[:160]}")
                break
            if time.time() - last_log >= 300:
                last_log = time.time()
                say(" | ".join(f"{SLOTS.get(b, b)} {cards[b]['watts']:.0f} W {cards[b]['util']:.0f} % {cards[b]['temp']:.0f} C"
                               for b in wanted) + f" | done {counts}")
            if time.time() - t0 >= a.minutes * 60:
                break
            time.sleep(a.every)
    stop.set()
    events = bus_events(int(t0))
    held, why = verdict(samples, events, a.minutes, wanted)
    result = {"held": held, "why": why, "minutes": a.minutes, "requests": counts, **summary(samples, events)}
    (out / "verdict.json").write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    say("HELD: nothing fell. That does not prove a repair" if held else "NOT HELD: " + "; ".join(why))
    say(json.dumps({k: result[k] for k in ("watts_three_cards", "pcie_events", "requests")}))
    lost = not set(wanted) <= set(samples[-1]["ok"])
    return 0 if held else 3 if lost else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("stop")
    p = sub.add_parser("start")
    p.add_argument("--apply", action="store_true")
    p = sub.add_parser("load")
    p.add_argument("--minutes", type=float, default=120)
    p.add_argument("--every", type=float, default=10, help="seconds between two samples")
    p.add_argument("--streams", type=int, default=16, help="clients on the second engine")
    p.add_argument("--prod-floor", type=int, default=4, help="top prod up when fewer requests run")
    p.add_argument("--only", help="buses to watch, comma-separated: rehearsal on fewer cards, no second engine")
    p.add_argument("--out", default=str(REPO / ".tmp" / ("three_cards_" + time.strftime("%Y%m%dT%H%MZ", time.gmtime()))))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return {"check": cmd_check, "start": cmd_start, "stop": cmd_stop, "load": cmd_load}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
