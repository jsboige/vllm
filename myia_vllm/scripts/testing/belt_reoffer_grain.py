# -*- coding: utf-8 -*-
"""belt_reoffer_grain.py -- put `failed` grains of one lot issue back in the queue at the current
generation + 1, AFTER the cause is corrected. The existing queue line is taken as it is; only `retry`
changes. The line goes to the feeder's `pending.jsonl`; the feeder serves a `failed` grain again only
at a higher generation (pinned scheduler, merge_queue l.1407-1445, _apply_retry l.1447-1476).

Guards (fail closed): status `failed`, exactly one queue line per grain, a free delivery name
(`held_branch` of the pinned harness), every path of the line present on origin/main, `pending.jsonl`
empty (the feeder may be writing the queue), the line accepted by the scheduler's own `load_queue` and
by the feeder's `line_defect` -- and, with `--comments` + `--spec`, the `[SPEC-DRAFT]` the harness will
select for this notebook (select_target_spec: the LAST one of its target) carries the expected id.
A spec republished after the grain left changes nothing for that grain: spec first, re-offer then.

usage : belt_reoffer_grain.py --issue <n> [--comments <comments.json> --spec <id>] [--depose] <target prefix>...

Without `--depose`: read-only. `comments.json` is what renders
`gh api repos/jsboige/CoursIA/issues/<n>/comments --paginate --jq '[.[] | {id, created_at, user: .user.login, body}]'`.
"""
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
DEPOT = "D:/Production/nbcoder/coursia-tapis"
QUEUE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/queue.jsonl")
STATE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")


def load(name):
    spec = importlib.util.spec_from_file_location(name, HARNESS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def lire_pages(chemin):
    raw = Path(chemin).read_text(encoding="utf-8")
    dec, i, pages = json.JSONDecoder(), 0, []
    while True:
        while i < len(raw) and raw[i].isspace():
            i += 1
        if i >= len(raw):
            break
        v, i = dec.raw_decode(raw, i)
        pages.extend(v if isinstance(v, list) else [v])
    pages.sort(key=lambda c: c.get("id"))
    return [{"id": c.get("id"), "created_at": c.get("created_at"),
             "login": c.get("user") if isinstance(c.get("user"), str) else (c.get("user") or {}).get("login"),
             "body": c.get("body") or ""} for c in pages]


def valider(lignes):
    sched, fed = load("nb_coder_scheduler"), load("nb_coder_feeder")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "queue.jsonl"
        p.write_text("".join(l + "\n" for l in lignes), encoding="utf-8", newline="")
        items, digest = sched.load_queue(p)
    print("  load_queue : %d grain(s), sha256=%s" % (len(items), digest[:12]))
    for it in items:
        d = fed.line_defect(it)
        print("  line_defect %-22s -> %s" % (it["notebook"].rsplit("/", 1)[-1][:22], d or "OK"))
        if d:
            raise SystemExit("ligne refusée par le feeder : " + d)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--issue", type=int, required=True)
    ap.add_argument("prefixes", nargs="+")
    ap.add_argument("--comments")
    ap.add_argument("--spec", type=int)
    ap.add_argument("--depose", action="store_true")
    a = ap.parse_args()
    if bool(a.comments) != bool(a.spec):
        ap.error("--comments et --spec vont ensemble")
    comms = lire_pages(a.comments) if a.comments else None
    drv = load("nb_coder_driver")
    g = json.loads(STATE.read_text(encoding="utf-8"))["grains"]
    rows = [l for l in QUEUE.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    print("%s file : %d lignes ; sha256=%s" % (time.strftime("%H:%M:%SZ", time.gmtime()), len(rows),
                                               hashlib.sha256(QUEUE.read_bytes()).hexdigest()[:12]))
    pend = [l for l in PENDING.read_text(encoding="utf-8-sig").splitlines() if l.strip()] if PENDING.exists() else []
    print("pending.jsonl : %d ligne(s)" % len(pend))
    if pend:
        raise SystemExit("pending.jsonl n'est pas vide (%d) : le feeder n'a pas fini son dernier service" % len(pend))
    sorties = []
    for pref in a.prefixes:
        t = [i for i, r in enumerate(rows) if (lambda d: d.get("issue") == a.issue and (
            d.get("notebook") or "").rsplit("/", 1)[-1].startswith(pref))(json.loads(r))]
        if len(t) != 1:
            raise SystemExit("%s : %d lignes dans la file pour l'issue %d" % (pref, len(t), a.issue))
        d = json.loads(rows[t[0]])
        cible = d["notebook"]
        s = g.get("#%d:%s" % (a.issue, cible)) or {}
        vivant = int(s.get("retry") or 0)
        held = drv.held_branch(Path(DEPOT), drv.default_pr_branch(a.issue, cible))
        spec = "non vérifiée"
        if comms is not None:
            info = drv.select_target_spec({"body": "(corps)"}, [dict(c) for c in comms], cible)
            spec = "%s (statut %s, %s version(s))" % (info.get("comment_id"), info.get("status"), info.get("versions"))
            if info.get("comment_id") != a.spec:
                raise SystemExit("%s : le harnais lirait la spec %s, %s attendue" % (pref, spec, a.spec))
        print("  %-34s status=%-8s retry=%s attempts=%s -> génération %d | branche libre=%s | spec %s" % (
            pref, s.get("status"), s.get("retry"), s.get("attempts"), vivant + 1, held is None, spec))
        if s.get("status") != "failed":
            raise SystemExit("%s est %s, `failed` attendu" % (pref, s.get("status")))
        if held is not None:
            raise SystemExit("%s : la branche de livraison est tenue : %s" % (pref, held))
        for rel in sorted({d.get("source_nb"), d.get("meta_from"), cible.replace("-Rust.ipynb", "-Python.ipynb")}):
            if rel:
                rc = subprocess.run(["git", "-C", DEPOT, "cat-file", "-e", "origin/main:" + rel],
                                    capture_output=True).returncode
                print("    %-7s origin/main:%s" % ("OK" if rc == 0 else "MANQUE", rel.rsplit("/", 1)[-1]))
                if rc != 0:
                    raise SystemExit("chemin absent d'origin/main : " + rel)
        d["retry"] = vivant + 1
        sorties.append((pref, json.dumps(d, ensure_ascii=False, sort_keys=True)))
    print("validation des %d ligne(s) :" % len(sorties))
    valider([l for _, l in sorties])
    if not a.depose:
        print("lecture seule (ajouter --depose pour déposer)")
        return 0
    with open(PENDING, "a", encoding="utf-8", newline="\n") as fh:
        for _, l in sorties:
            fh.write(l + "\n")
    apres = [l for l in PENDING.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    for nom, l in sorties:
        print("  déposé %-34s retry=%s" % (nom, json.loads(l)["retry"]))
    print("%s pending.jsonl relu : %d ligne(s), %d attendues ; %d octets" % (
        time.strftime("%H:%M:%SZ", time.gmtime()), len(apres), len(sorties), PENDING.stat().st_size))
    return 0 if len(apres) == len(sorties) else 3


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
