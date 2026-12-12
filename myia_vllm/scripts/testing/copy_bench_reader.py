"""Run one reader over the copy bench and write an answers file.

The bench (`s1_copy_bench.py build`) is a frozen list of units: the passages a
thread shows, the gold decision and the passage whose text carries the evidence.
This runner asks a reader, per unit, to copy that passage, and appends one answer
per unit in the form `s1_copy_bench.py score --answers` expects.

    python -I copy_bench_reader.py --bench BENCH.jsonl --out ANSWERS.jsonl \
        [--model NAME] [--base-url URL] [--env-file FILE] [--window N] \
        [--reverse] [--thinking] [--max-tokens N]

The credential is read from `VLLM_API_KEY` in the environment, or from the first
`VLLM_API_KEY=` line of `--env-file`. It is never printed. Thread text is never
printed either: the bench is private in two of its four corpora.

`--window N` shows a reader only the N last passages of each thread, under
their ids from the bench: the task becomes "which of these" instead of "which
of all". `--reverse` lists them newest first, so a choice that follows the
display order can be told from one that follows the content.

`--thinking` lets the model reason before it answers; `--max-tokens`, 600 by
default, is the room it gets for both. An answer the budget cuts short carries
no JSON: it is counted as failed, and its log line carries the `finish_reason`
and the tokens it spent.

`--gate` reads the engine's capacity before every call and lets one through only
on a `green`, `yellow` or `not-applicable` verdict; given bare, it runs the
sibling `adoption/swift_capacity_gate.py`. `--gate-url` is the metrics URL it
probes, `--gate-tries` how many readings it may take, `--gate-wait` the pause
between two. A `red` or unreadable verdict stops the run where it stands: the
answers file keeps what was read, exit is 2, and rerunning resumes from a fresh
bench pass (an interrupted pass is not scored). The gate open, an 8-token probe
asks the engine itself before the call; one not answered within 30 s stops the
run the same way (`stopped=probe`).

`--route CONFIG` reaches a model served through a hub: its entry of the sk-agent
config, named by `--model`, carries the base URL and the key, both read here and
nowhere else. `--env-key` names the key line of `--env-file`, so a seat `.env`
that carries `VLLM_API_KEY_MEDIUM` is used in place.
"""
import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

INSTRUCTION = """Tu reçois le fil d'une issue, découpé en passages numérotés, et une décision déjà prise à son sujet.
Recopie le passage qui justifie cette décision. Ne le reformule pas, ne le résume pas.
Réponds par un seul objet JSON : {"id": "<issue>", "passage_id": "<C3>"} ou {"id": "<issue>", "text": "<texte>"}.
"""

def read_key(path=None, name="VLLM_API_KEY"):
    if path:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip().startswith(name + "="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    key = os.environ.get(name)
    if key:
        return key
    raise SystemExit("no %s in the environment or in --env-file" % name)


def build_prompt(row, window=0, reverse=False):
    passages = row["passages"][-window:] if window > 0 else row["passages"]
    if reverse:
        passages = passages[::-1]
    lines = [INSTRUCTION, "", "Issue : %s" % row["id"],
             "Décision prise : %s" % row["decision"], "", "Passages :"]
    for pid, text in passages:
        lines.append("[%s] %s" % (pid, text))
    lines += ["", "Réponds par un seul objet JSON, rien d'autre."]
    return "\n".join(lines)


def parse_answer(content, unit_id):
    """Take the first JSON object that carries a passage id or a text copy."""
    if not content:
        return None
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", content):
        try:
            obj, _ = decoder.raw_decode(content, match.start())
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        if isinstance(obj.get("passage_id"), str) and obj["passage_id"].strip():
            return {"id": unit_id, "passage_id": obj["passage_id"].strip()}
        if isinstance(obj.get("text"), str) and obj["text"].strip():
            return {"id": unit_id, "text": obj["text"]}
    return None


def build_body(model, prompt, temperature, thinking, max_tokens):
    return json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        # reasoning is on by default on our service and, under a short
        # budget, consumes it all before the answer (measured: empty content)
        "chat_template_kwargs": {"enable_thinking": thinking},
    }).encode("utf-8")


def call(base_url, key, model, prompt, temperature, timeout, thinking=False,
         max_tokens=600):
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=build_body(model, prompt, temperature, thinking, max_tokens),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    choice = payload["choices"][0]
    return (choice["message"].get("content") or "", choice.get("finish_reason"),
            payload.get("usage") or {})


def route(config, model):
    """The seat's route to a hub-served model: base URL and key, read only here.

    The entry named `model` in the sk-agent config carries both; an entry whose
    key is missing or a placeholder is passed over.
    """
    entries = json.loads(Path(config).read_text(encoding="utf-8")).get("models", [])
    if isinstance(entries, dict):
        entries = [dict(value, id=key) for key, value in entries.items()]
    matches = [e for e in entries if model in (e.get("id"), e.get("model_id"))]
    for entry in sorted(matches, key=lambda e: e.get("id") != model):
        key = entry.get("api_key") or os.environ.get(entry.get("api_key_env") or "", "")
        if key and not any(mark in key for mark in ("YOUR_", "${")):
            return entry["base_url"].rstrip("/"), key
    raise SystemExit("no usable route to %s in %s" % (model, config))


DEFAULT_GATE = (Path(__file__).resolve().parents[1] / "adoption"
                / "swift_capacity_gate.py")
OPEN_VERDICTS = ("green", "yellow", "not-applicable")
PROBE_TOKENS, PROBE_SECONDS = 8, 30.0
# socket.timeout became TimeoutError in Python 3.10; a seat may run older.
CALL_ERRORS = (urllib.error.URLError, TimeoutError, socket.timeout,
               json.JSONDecodeError, KeyError)


def _run_gate(script, env):
    proc = subprocess.run([sys.executable, "-I", str(script)], capture_output=True,
                          text=True, env=env)
    lines = reversed(proc.stdout.splitlines())
    line = next((l for l in lines if l.startswith("{")), "")
    try:
        out = json.loads(line) if line else {}
    except json.JSONDecodeError:
        out = {}
    if not isinstance(out, dict) or "verdict" not in out:
        out = {"verdict": "unknown",
               "error": proc.stderr.strip()[-200:] or "no JSON from the gate"}
    out["exit"] = proc.returncode
    return out


def gate(url=None, tries=1, wait_s=60.0, script=None, runner=None):
    """Read the engine's capacity before a call; only an open verdict lets it through.

    `red` is retried at most `tries` readings, `wait_s` apart; a verdict that is
    not open — an `unknown` from an instrument that could not answer (the gate's
    exit 3) included — is never a green light either. The caller stops on the
    returned verdict.
    """
    env = dict(os.environ)
    if url:
        env["SWIFT_GATE_URL"] = url
    run = runner or _run_gate
    out = {}
    for attempt in range(1, max(1, tries) + 1):
        out = run(script or DEFAULT_GATE, env)
        if out.get("verdict") in OPEN_VERDICTS:
            return out
        print("GATE %s (%d/%d) %s" % (out.get("verdict"), attempt, max(1, tries),
                                      out.get("reason") or out.get("error") or ""),
              flush=True)
        if attempt < max(1, tries):
            time.sleep(wait_s)
    return out


def probe(base_url, key, model):
    """Ask the engine for 8 tokens once the gate is open: False when it does not
    answer within PROBE_SECONDS, and the caller stops as on a closed gate."""
    try:
        call(base_url, key, model, "1", 0.0, PROBE_SECONDS, False, PROBE_TOKENS)
    except CALL_ERRORS:
        return False
    return True


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--bench", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--model", default="po2026-mellum-awq")
    p.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    p.add_argument("--env-file", default=None)
    p.add_argument("--env-key", default="VLLM_API_KEY",
                   help="name of the key line in --env-file (e.g. VLLM_API_KEY_MEDIUM)")
    p.add_argument("--route", default=None,
                   help="sk-agent config: its --model entry carries the URL and key")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--window", type=int, default=0)
    p.add_argument("--reverse", action="store_true")
    p.add_argument("--thinking", action="store_true")
    p.add_argument("--max-tokens", type=int, default=600)
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--timeout", type=float, default=240.0)
    p.add_argument("--gate", nargs="?", const=str(DEFAULT_GATE), default=None,
                   help="capacity gate before each call; bare flag = the sibling one")
    p.add_argument("--gate-url", default=None,
                   help="metrics URL the gate probes (SWIFT_GATE_URL)")
    p.add_argument("--gate-tries", type=int, default=1)
    p.add_argument("--gate-wait", type=float, default=60.0)
    a = p.parse_args(argv)

    if a.route:
        base_url, key = route(a.route, a.model)
    else:
        base_url, key = a.base_url, read_key(a.env_file, a.env_key)
    rows = [json.loads(line) for line in open(a.bench, encoding="utf-8") if line.strip()]
    if a.limit:
        rows = rows[:a.limit]
    done = failed = prompt_tokens = completion_tokens = reasoning_tokens = cut = 0
    stopped = False
    started = time.time()
    with open(a.out, "a", encoding="utf-8") as sink:
        for index, row in enumerate(rows, 1):
            if a.gate:
                reading = gate(a.gate_url, a.gate_tries, a.gate_wait, a.gate)
                if reading.get("verdict") not in OPEN_VERDICTS:
                    stopped = "gate"
                    print("STOP: gate %s after %d readings; %d units left (resumable)"
                          % (reading.get("verdict"), a.gate_tries,
                             len(rows) - index + 1), flush=True)
                    break
                if not probe(base_url, key, a.model):
                    stopped = "probe"
                    print("STOP: probe of 8 tokens unanswered within %d s after %d units; "
                          "%d units left (resumable)"
                          % (PROBE_SECONDS, index - 1, len(rows) - index + 1), flush=True)
                    break
            t0 = time.time()
            try:
                content, finish, usage = call(base_url, key, a.model,
                                      build_prompt(row, a.window, a.reverse),
                                      a.temperature, a.timeout, a.thinking,
                                      a.max_tokens)
            except CALL_ERRORS as exc:
                failed += 1
                print("%3d/%d %-32s FAILED %s" % (index, len(rows), row["id"],
                                                  type(exc).__name__), flush=True)
                continue
            answer = parse_answer(content, row["id"])
            if answer is None:
                failed += 1
                cut += usage.get("completion_tokens") or 0
                print("%3d/%d %-32s no-json finish=%s tokens=%s %.0fs"
                      % (index, len(rows), row["id"], finish,
                         usage.get("completion_tokens"), time.time() - t0), flush=True)
                continue
            sink.write(json.dumps(answer, ensure_ascii=False) + "\n")
            sink.flush()
            done += 1
            prompt_tokens += usage.get("prompt_tokens") or 0
            completion_tokens += usage.get("completion_tokens") or 0
            details = usage.get("completion_tokens_details") or {}
            reasoning_tokens += details.get("reasoning_tokens") or 0
            kind = "id" if "passage_id" in answer else "text"
            print("%3d/%d %-32s %-4s %.0fs" % (index, len(rows), row["id"], kind,
                                               time.time() - t0), flush=True)
    print("done=%d failed=%d prompt_tokens=%s completion_tokens=%s minutes=%.1f"
          % (done, failed, prompt_tokens or "?", completion_tokens or "?",
             (time.time() - started) / 60.0)
          + (" reasoning_tokens=%d" % reasoning_tokens if reasoning_tokens else "")
          + (" cut_completion_tokens=%d" % cut if cut else "")
          + (" stopped=%s" % stopped if stopped else ""))
    if stopped:
        return 2
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
