# Vigie without a model — seat po-2026:vllm

The seat's probe (`scripts/testing/vigie_po2026_probe.py`) run every 15 minutes by a scheduled task
of the user, so that an episode of the embeddings service is read in minutes and no longer at the
next agent cycle. Standard library only, read-only on the watched services, nothing leaves the seat
in stage 1. The rules and the exit codes are in the docstring of
[`vigie_po2026_unattended.py`](../scripts/testing/vigie_po2026_unattended.py); this page is the
operator's view.

## Where things are

| What | Where |
| --- | --- |
| task | `vigie-po2026-unattended`, every 15 min, user level (`InteractiveToken`, `LeastPrivilege`): it runs while the user is logged on and asks nothing |
| copies the task runs | `%LOCALAPPDATA%\vigie-po2026\bin\`: the wrapper, the probe, the generated `vigie_unattended_task.ps1` and its `.launcher.vbs`; a copy that a new one replaces is kept in `bin\_previous\` under its sha256 |
| state | `%LOCALAPPDATA%\vigie-po2026\state\vigie-unattended.json`, the probe's own `…json.probe.json`, the lock `…json.lock` |
| journal | `%LOCALAPPDATA%\vigie-po2026\state\vigie-unattended.json.jsonl` (the state file's name plus `.jsonl`): one JSON line per run |
| log | `%LOCALAPPDATA%\vigie-po2026\log\vigie.log`: the same lines, readable |

The task's `LastTaskResult` is not a health signal: its launcher does not wait and always exits 0.
The journal is.

## Read it

```powershell
python -I "%LOCALAPPDATA%\vigie-po2026\bin\vigie_po2026_unattended.py" --state "%LOCALAPPDATA%\vigie-po2026\state\vigie-unattended.json" --since 2026-12-29T17:25:00Z
```

One line per run: date and time (UTC), final verdict, the readings it made with their reasons, what
it commanded (`alert`, `confirm`, `isolated`, `recover`, `remind`, `watch`) and what it announced.
The last line counts. A line that ends with `ERREUR` means the probe itself raised. The agent does
this at each tir: « no episode » in a cycle report covers the two passes of the cycle only, unless
the journal says so too.

## Install, change, stop

From the repository root; dry-run by default:

```powershell
powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1               # prints, writes nothing
powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1 -Apply         # stage 1: journal only
powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1 -Apply -Post   # stage 2: announcements on the dashboard
powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1 -Remove        # unregisters; state and journal stay
```

Register from committed sources. The dry-run's output goes on the workspace dashboard before
`-Apply`. After `-Apply`, start one run by hand (`Start-ScheduledTask -TaskName
vigie-po2026-unattended`) and read its line in the journal: that is the only proof that the task
runs hidden. `-Remove -RemoveCopies` also removes the four generated files of `bin\`, by name;
`_previous\`, the state and the journal stay.

## Two stages

1. **Journal only** (default): the runs measure and write; nobody is told. It stays there about a
   day, long enough to count the announcements it would have made. The journal keeps every post it
   did not send (`outcome: dry`), so the count is read, not guessed.
2. **Announcements** (`-Post`), when the false alerts of stage 1 are read and the change is announced
   on the workspace dashboard: a confirmed JAUNE gives a `[WARN]` on the seat's workspace dashboard,
   ROUGE an `[ERROR]` there and on the global one, the end of an announced episode an `[INFO]`; six
   posts a day at most, the end of an episode never stopped by that cap.

**Stage 1, read on 30 Dec** (29/12 20:08Z → 30/12 20:30Z, 99 runs): run 1 read 88 VERT, 11 JAUNE,
0 ROUGE, every JAUNE for `lan-warm-latency` (318 ms to 3.19 s warm); 0 error. The rule of that day
would have written 10 announcements for 5 episodes, 4 of them `unstable`: the list of isolated
readings was not reset when an episode closed, so each new isolated reading opened a new episode on
the readings of the last one. Two rules changed on 30 Dec, with these 99 runs kept as a test
([`test_vigie_po2026_unattended.py`](../scripts/testing/test_vigie_po2026_unattended.py)):

- an unstable episode spends the readings that opened it: closed, they are not counted again;
- the daily cap never drops the end of an announced episode and does not count it. Replayed with
  the cap of 6, the rule of that day dropped the end of the third episode: an alert would have
  stayed open on the dashboard.

The same runs give 3 episodes and 6 announcements, each episode opened and closed. Two facts about
the copy on the seat: it was older than the merged file by one rule (the copy of 29/12 19:59Z ends
an announced episode on the first VERT, the merged file on the second), so the journal of stage 1
was written under that older rule; and it changes only when the register script runs again. Stage 2
waits for the merge of the correction.

## What it asks of the watched services

One run is one pass of the probe: 12 embeddings POSTs, about 70 Qdrant reads (66 of them collection
reads), one vector search, two calls to the seat's model. At one run every 15 min that is 96 passes
a day, against 12 for the agent's cycles at 2 h (6 at 4 h). The owner of the embeddings service
(po-2023:vllm) is told before the task is registered.

## Not measured

- The false alerts under the rules of 30 Dec: one day of journal is read (above), none was written
  with them.
- Stage 2 end to end against the real store: the posting path is tested with fakes only. The
  `author` the wrapper sends is the one the seat's hand-made posts carry, which the host accepts.

Measures and incidents are on the seat's dashboard and in its memory.
