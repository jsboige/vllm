# mini_tests: unit tests written by a small model, kept by execution

A small local model writes unit tests for functions that have none. It never
judges its own work: every decision is computed.

1. `targets.py` lists the functions of a repository that no test names (pure
   Python, standard library only, at least two decision points).
2. The model writes 5 to 9 tests from the source alone.
3. A static gate (`blocks.py`) first repairs the slips a program can fix for sure (a
   function called without `mod.`, a missing fixture parameter, `mkdir()` without the
   parents, one test with a syntax error among good ones, an answer cut before its
   end), then refuses a test that imports, replaces, calls or writes what it must
   not. The helpers and fixtures of the model follow the same rules and are delivered
   with the tests that use them.
4. The sandbox runs the tests. A test is accepted if it passes on the real code,
   twice, with two hash seeds.
5. The accepted tests run on modified versions of the function (`mutate.py`: a
   comparison flipped, a constant changed, a statement removed...). The versions
   nobody detects go back to the model, which writes tests aimed at them.
6. `assemble.py` keeps the smallest set of tests that detects as much, writes one
   file per module, and runs the files again as a whole.

A function is delivered when its tests detect at least 60 % of the modified
versions. The rest stays in the ledger.

## Run

```bash
# once
docker build -t mini-tests-sandbox:v1 -f myia_vllm/scripts/adoption/mini_tests/Dockerfile.sandbox myia_vllm/scripts/adoption/mini_tests

python myia_vllm/scripts/adoption/mini_tests/driver.py \
  --repo . --subdirs myia_vllm --base-url http://127.0.0.1:5003/v1 --model sensenova-9b \
  --key-container myia_vllm-mini-sensenova-9b:VLLM_API_KEY

python myia_vllm/scripts/adoption/mini_tests/assemble.py \
  --ledger .tmp/mini_tests/ledger.jsonl --copy .tmp/mini_tests/<repo>-<sha> \
  --repo . --out-dir myia_vllm/tests/auto
```

The driver restarts where it stopped: a function already in the ledger for this
model and arm is skipped, as long as it, its helpers and its imports read the same.

## One file, on demand

For a script that has just been committed:

```bash
python myia_vllm/scripts/adoption/mini_tests/ask.py --repo D:/dev/some-repo --path scripts/tool.py
```

It prints one JSON answer: the test file, where to put it, what each function got, and
the tests that failed on the real code (`to_review`), with the questions to put to a
reader of a higher tier (`review_prompts`). Nothing is written in the repository. Count
about 20 seconds per function on the po-2025 seat, one minute for a hard one.

## What a failing test tells

A generated test that fails on the real code is dropped, but written in the
ledger (`divergences`). Most are arithmetic slips of the model. Some are defects
of the code: they need a reader of a higher tier, never the model itself.

```bash
python myia_vllm/scripts/adoption/mini_tests/triage.py --ledger .tmp/mini_tests/ledger.jsonl --copy .tmp/mini_tests/<repo>-<sha> --list
```

Without `--list`, it prints one question per function, ready for that reader. A
defect counts once it has been reproduced by hand.

## Keep a seat busy

`conveyor.py` goes through the repositories of a queue file, one after the other,
from the most recently changed files. It fetches and reads the clones, never
writes there, and ends by itself after `--hours`.

```bash
python myia_vllm/scripts/adoption/mini_tests/conveyor.py --queue myia_vllm/scripts/adoption/mini_tests/queue.po2025.json --hours 7
```

Another seat needs its own queue file: engine address, model name, workers.

## Compare models or settings

The same loop is the bench. Give each run an `--arm`, the same `--targets` file,
then:

```bash
python myia_vllm/scripts/adoption/mini_tests/report.py ledger.jsonl --common
```

The kill rate decides, then `killed_per_1k_tokens`, on the functions every arm has
treated. Any OpenAI-compatible engine works (`--base-url`, `--model`, `--key-env`).

To qualify a model of another seat, run the common sample at the common commit, then
compare the two ledgers. It needs Docker, the sandbox image and no other dependency:

```bash
python myia_vllm/scripts/adoption/mini_tests/driver.py --repo . --ref 794c38a6b4 --subdirs myia_vllm \
  --targets myia_vllm/scripts/adoption/mini_tests/bench16.jsonl --ledger .tmp/mini_tests/bench16-<model>.jsonl \
  --arm <model> --base-url http://127.0.0.1:<port>/v1 --model <served name> --key-container <container>:<variable>
```

Measured on 22/12 with SenseNova-Loop-9B, 15 functions, 226 modified versions, one pass
each: four rounds without reasoning detect 90.7 % for 37,022 tokens in 284 s; the former
setting (`off,off,default,off`, before cut answers were salvaged) 85.8 % for 102,473
tokens in 748 s. The round with reasoning hit its 8,192-token limit 6 times out of 9.

## Limits on the host

- Sandbox: no network, read-only, no capability, 1 GiB. It sees the tracked files
  of one commit, never the working copy (which holds `.env`).
- Outside requests come first: with one in flight, the driver keeps at most two.
- It waits when the card reaches 80 °C or when free memory drops below 4 GiB.
