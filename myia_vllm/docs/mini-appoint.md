# Mini appoint — the mini tier as an adjunct of a big model

**What it is.** A mini model is too weak to do a lane's work alone. It is good at one narrow judgment: given a need and a
list of file paths, saying which files to open first. So the mini does not answer — it points. A big model (Muse, Haiku,
Sonnet) reads the files it points to and skips the others: the saved quantity is the big model's tokens.

**What is measured.** Three pre-registered benches on 28 Dec 2026, tables, lots, bars and deviations in
[`_iteration_log/mini_appoint_rerank/RESULTS_20261228.md`](../_iteration_log/mini_appoint_rerank/RESULTS_20261228.md).
The deciding one, on a fresh lot of 55 needs: the right file is among the 3 first for **31** needs when the mini points
(search order: 7; a word-matching rule without any model: 20); against that rule, 25 ranks won and 7 lost (p = 0.002).
One call per need: 1 311.5 prompt tokens and 0.77 s on the mini, 0 token of the big model.

**What is not measured.** The saving on real agents (the figures come from a reading policy applied to the lots), other
models, other repositories. When the file is not among the 60 best of the search — 18 needs of 55 — the appoint cannot help.

## What the mini is allowed to do

[`configs/mini_appoint_allowance.json`](../configs/mini_appoint_allowance.json) is the only source of permission. One entry
per kind of job; the scheduler launches a kind only with the verdict `PROMOTE`, inside its `limits`.

| kind | verdict | why |
|---|---|---|
| `rerank_listwise` | **PROMOTE** (bench n° 12) | one call on a numbered list of at most 60 paths → the 5 numbers to read first |
| `rerank_pointwise` | INCONCLUSIVE | one yes/no token per file : 12 times the mini's tokens for the same quality (n° 11) |
| `rerank_pointwise_excerpt` | INCONCLUSIVE | the excerpt adds nothing and costs 1.6 times the tokens (n° 10) |
| anything else | UNMEASURED | no call without a pre-registration |

Limits of the promoted kind: at most 60 candidates, 5 numbers asked, 24 tokens of answer, 4 jobs in flight.

## Use it from a lane

On the seat `myia-po-2026` (the mini `alpie-seed-q4` runs at `127.0.0.1:5027`; it listens on `0.0.0.0:5027`, so the other
seats reach it on the LAN with the bearer key). Keys are read in process from the seat's files, never printed.

The defaults are this seat's, declared at the top of the script and each overridable by a flag of the same name:
`--base http://127.0.0.1:5027` (`--model alpie-seed-q4`), `--emb-base http://192.168.0.46:8004`
(`qwen3-4b-awq-embedding`), `--qdrant-base http://192.168.0.47:6333`, `--root D:/Dev/vllm`,
`--collection ws-fc1a37694049b210`, `--key-file C:\Production\vllm-po2026\alpie-seed\api-keys.txt`,
`--env-emb C:\Production\Embeddings\.env`. Another seat sets its own values. The allowance's `model` entry carries `seats`
and `trial_until` (`2027-01-02`: the 7-day trial of Alpie Seed).

```bash
# the search of the seat's code collection + ONE pick by the mini : the 5 files to read first
python -I myia_vllm/scripts/testing/mini_appoint_rerank.py search --need "Where are KV cache blocks handed to a request?" --json

# a list of paths already in hand (one per line, best first, 60 at most)
python -I myia_vllm/scripts/testing/mini_appoint_rerank.py pick --need "..." --paths paths.txt
```

`search` prints, for each file of the order: its rank, its path, its rank in the search order and the search score. The
`mini` block gives the HTTP status, the numbers cited, the tokens and the time. Exit codes: 0 (answer read), 1 (the mini did
not answer: the order is then the search order), 2 (a search service did not answer).

A `--top` other than 5 changes the prompt : outside the measure.

## The scheduler of appoint jobs

[`scripts/testing/mini_appoint_scheduler.py`](../scripts/testing/mini_appoint_scheduler.py) sits beside
[`scripts/adoption/nb_coder/nb_coder_scheduler.py`](../scripts/adoption/nb_coder/nb_coder_scheduler.py) and never touches the
big engine : it queues the side jobs that make a big model spend fewer tokens, and runs them on the seat's mini.

```bash
# a lane adds a job (checked, then appended) ; id, kind and need are required
python -I myia_vllm/scripts/testing/mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint \
    --enqueue '{"id":"c200-a1","kind":"rerank_listwise","lane":"myia-po-2026:vllm","need":"Where is X handled?"}'

# drains the queue and exits
python -I myia_vllm/scripts/testing/mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint

# keeps reading the queue ; a job appended later is picked up without a restart
python -I myia_vllm/scripts/testing/mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint --watch

# one tick, events only : nothing is run
python -I myia_vllm/scripts/testing/mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint --dry-run
```

| contract | rule |
|---|---|
| queue | a JSONL file, one job per line; a closed set of fields (`id`, `kind`, `lane`, `need`, `root`, `collection`, `top`); an unknown key is refused loud; an `id` is `[A-Za-z0-9._-]{1,120}` (it names the result file), anything else is refused |
| enqueue | the job is checked first, then the queue as it stands: an unreadable queue or an invalid line is refused (exit 2), an id already present prints `already queued` (exit 0) and appends nothing; a hand-written file without its final newline gets one before the new line; a path that cannot be opened or written is refused (exit 2). Known limit: two concurrent `--enqueue` are not serialised — their ids could both land and make the queue read as `duplicate id` |
| admission | only a kind with the verdict `PROMOTE` costs a call; any other kind is `refused` with the reason and the caller keeps the plain search order |
| capacity | at most 4 jobs in flight (the smallest `in_flight` limit of the allowance; `--max-active` can only lower it) |
| gate | a job is launched only while the mini answers `/health` and the host memory is measured and above 1.5 GiB (Windows: `GlobalMemoryStatusEx`; POSIX: `MemAvailable` of `/proc/meminfo`); memory that cannot be read closes the gate; red holds the NEW launches and never touches a job in flight |
| failure | a job that fails is offered again after a backoff (30 s × attempts), at most 3 times, then `failed` |
| stop | a file named `STOP` in the work directory freezes the new launches; the jobs in flight end |
| persisting | `state.json` (the status of every job) and `scheduler.jsonl` (one JSON event per decision) in the work directory |
| result | `results/<safe_name(id)>.json` : the answer of the capability with `id`, `kind`, `lane` and `status` (`done`, `refused`, `failed`); a lower-case id names its file as is, an id with an upper-case letter is written lower-case plus a sha256 suffix (NTFS is case-insensitive: `A` and `a` stay two files) |

Three differences with `nb_coder_scheduler.py`, declared: a job whose kind is not promoted is refused before anything else;
after a crash a job found `running` is played again (an appoint job is read-only on every server, so a replay is harmless);
a job is one call of about a second, so it runs in a thread of the scheduler, not as a detached child.

## Proposed integration — not wired

1. **A lane that searches code before reading files.** Right after its code search, it sends the same need to the appoint and
   reads the 5 files returned first. Today, on this seat: the two commands above.
2. **nb_coder lanes (other seats).** Their grains read code before editing it. The proposed link is one line appended to a
   queue per search, and one file read for the answer : the scheduler above needs no change for that. What is missing is
   the route from their seat to this mini : an entry for `alpie-seed-q4` in the hub (`sk-agent`), with its key. That entry
   is the hub owner's call — asked, not applied.
3. **An MCP tool** (`mini_appoint_search(need, workspace)` → the ordered paths) for the agents that do not run shell
   commands. To build once 2 has an answer.

The measure that would justify 2 and 3 is the one not done yet : tokens of a big model spent on real grains, with and
without the appoint.

## Tests

```bash
python -I myia_vllm/scripts/testing/test_mini_appoint_rerank.py      # 23 tests, no network, no key
python -I myia_vllm/scripts/testing/test_mini_appoint_scheduler.py   # 29 tests, no network, no key
```

Both organs were also run once on the real services on 28 Dec (3 calls to the mini): the same answer as the bench on two of
the three needs, four of five numbers on the third (the file cited first both times), see the end of the results file.
