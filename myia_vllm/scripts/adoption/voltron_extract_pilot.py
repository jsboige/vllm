#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pool pilot (jsboige/vllm#663): the `extract` contract on REAL material, v2.

What v1 taught (40 eligible items, 2x20): `premiere_etiquette` produced 4 false-ok
out of 40 -- the gate accepts a verbatim value that conforms to the spec and is NOT
the first tag (it cannot check "first"). A field the gate cannot constrain does not
belong to the measured contract.

v2: three fields, two of them **fully constrained** by the gate
  - `numero` (integer, must appear in the line)
  - `genre`  (enum ["PR", "Issue"], the word is in the line)
and a third where the gate is only a NECESSARY condition:
  - `titre`  (verbatim: the gate checks the substring, so a truncation passes)
=> we report TWO scores: what the gate certifies, and what an independent check
finds true. Their gap IS the measurement (false-ok rate on a free-text field).

The corpus is any JSONL digest of real records carrying `number`, `title`,
`is_pr`; the submitted line is rebuilt from those fields (`PR #N : title`), so the
ground truth is the record itself, never the model's answer.

The call is marked `X-Voltron-Probe: 1`, so it never enters the adoption counters.

v2.1 -- the three read-through corrections (follow-up to #746, review of 08/12):
  1. the refused-but-correct count is named `false_reject` (it was printed
     "rejets-legitimes", which reads as the exact opposite of what it counts);
  2. an answer whose `titre` is empty gets its own false-ok class `titre-vide`
     -- `"".endswith` is always true, so it used to be filed as a truncation;
  3. an HTTP/client failure is a TRANSPORT failure, not a refusal: it is
     carried as `transport` and excluded from every rate and from the latency
     percentiles (its `dt_s` is 0.0 and used to pull p50 down).
None of the three moves a published number: on the 240-row ledger of
`pilot746_20261208_results.jsonl` there were 0 refusals, 0 empty titles and
0 transport rows. They make the next ledger honest, not this one different.

Usage:
    python voltron_extract_pilot.py --env <env file> --digest <digest.jsonl>
        [--base http://127.0.0.1:5029] [--out prefix] [--pass-size 120]
        [--stage-c-cap 16] [--smoke] [--breakdown]

The key is read by regex from the env file and never printed.
"""
import argparse
import io
import json
import os
import time
import urllib.error
import urllib.request
from collections import Counter

FIELDS = ["numero", "genre", "titre"]
SPEC = {"numero": {"type": "integer"}, "genre": {"enum": ["PR", "Issue"]}}
INSTR = ("Extrais de cette ligne de veille GitHub le numéro du ticket ou de la PR "
         "(entier), le genre (PR ou Issue) et le titre complet, recopié mot pour mot.")
KEY_NAME = "VOLTRON_INBOUND_KEY"


def read_key(env_path):
    """Read the inbound key by exact prefix; the value is never printed."""
    key = ""
    for raw in io.open(env_path, encoding="utf-8", errors="replace"):
        line = raw.strip()
        if line.startswith(KEY_NAME + "="):
            key = line.split("=", 1)[1].strip().strip('"').strip("'")
            break
    if not key:
        raise SystemExit("%s introuvable dans %s" % (KEY_NAME, env_path))
    return key


def post(base, key, path, body, timeout=300):
    req = urllib.request.Request(
        base + path, data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                 "X-Voltron-Caller": "po-2028:vllm:663-pilote",
                 "X-Voltron-Probe": "1"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        # An HTTP failure is not a refusal by the gate: the facade answers 200
        # with ok=false when the gate refuses, so a non-2xx code means the call
        # never reached the measurement. Marked as such and counted apart.
        return {"ok": False, "stage": "http-%d" % exc.code, "answer": "",
                "detail": exc.read().decode("utf-8", "replace")[:300],
                "turns": 0, "dt_s": 0.0, "transport": True}
    except Exception as exc:
        return {"ok": False, "stage": "client-error", "answer": "",
                "detail": repr(exc), "turns": 0, "dt_s": 0.0, "transport": True}
    if not isinstance(out, dict):
        return {"ok": False, "stage": "client-error", "answer": "",
                "detail": "non-object JSON body: %r" % (out,), "turns": 0,
                "dt_s": 0.0, "transport": True}
    out["transport"] = False
    return out


def load_corpus(digest_path):
    items, seen = [], set()
    for raw in io.open(digest_path, encoding="utf-8", errors="replace"):
        raw = raw.strip()
        if not raw:
            continue
        try:
            rec = json.loads(raw)
        except Exception:
            continue
        num, title = rec.get("number"), (rec.get("title") or "").strip()
        if not isinstance(num, int) or not title:
            continue
        genre = "PR" if rec.get("is_pr") else "Issue"
        if num in seen:
            continue
        seen.add(num)
        items.append({"ligne": "%s #%d : %s" % (genre, num, title),
                      "gt": {"numero": num, "genre": genre, "titre": title}})
    return items


def parse_answer(ans):
    try:
        obj = json.loads(ans) if isinstance(ans, str) else ans
    except Exception:
        return None
    return obj if isinstance(obj, dict) else None


def pct(values, q):
    if not values:
        return 0.0
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    k = (len(s) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def run_pass(base, key, name, items, stage_c_cap):
    rows, stage_c = [], 0
    t0 = time.time()
    for it in items:
        r = post(base, key, "/v1/task", {"type": "extract", "data": it["ligne"],
                                         "fields": FIELDS, "instruction": INSTR,
                                         "spec": SPEC})
        stage = r.get("stage")
        if stage == "c":
            stage_c += 1
        ans = parse_answer(r.get("answer"))
        by_field = {}
        if ans:
            by_field = {"numero": ans.get("numero") == it["gt"]["numero"],
                        "genre": ans.get("genre") == it["gt"]["genre"],
                        "titre": str(ans.get("titre", "")).strip() == it["gt"]["titre"]}
        rows.append({"pass": name, "i": len(rows) + 1, "numero": it["gt"]["numero"],
                     "ok": bool(r.get("ok")), "stage": stage, "turns": r.get("turns"),
                     "transport": bool(r.get("transport")),
                     "dt_s": r.get("dt_s"), "champs": by_field,
                     "correct": bool(by_field) and all(by_field.values()),
                     "detail": (r.get("detail") or "")[:200],
                     "answer": (json.dumps(ans, ensure_ascii=False) if ans
                                else str(r.get("answer"))[:240])})
        if len(rows) % 30 == 0:
            print("  [%s] %d/%d ok=%d c=%d" % (name, len(rows), len(items),
                  sum(1 for x in rows if x["ok"]), stage_c), flush=True)
        if stage_c >= stage_c_cap:
            print("  [%s] PLAFOND étage c (%d) — arrêt à %d éléments"
                  % (name, stage_c, len(rows)))
            break
    return rows, stage_c, time.time() - t0


def summarise(rows, wall, label):
    """Rates over the MEASURED rows only; transport failures are reported apart.

    A transport failure (non-2xx, client exception) never reached the gate, so
    counting it as a refusal would understate the gate and its dt_s=0.0 would
    pull the latency percentiles down. It is printed, named by stage, and kept
    out of every rate and every percentile.
    """
    measured = [r for r in rows if not r.get("transport")]
    transport = [r for r in rows if r.get("transport")]
    ok = sum(1 for r in measured if r["ok"])
    corr = sum(1 for r in measured if r["correct"])
    dts = [r["dt_s"] for r in measured if isinstance(r["dt_s"], (int, float))]
    stages = Counter(r["stage"] for r in measured)
    turns = Counter(r["turns"] for r in measured)
    fields_ok = {f: sum(1 for r in measured if r["champs"].get(f)) for f in FIELDS}
    print("== %s : n=%d mesurés=%d transport=%d gate-ok=%d correct=%d faux-ok=%d faux-refus=%d" % (
        label, len(rows), len(measured), len(transport), ok, corr,
        sum(1 for r in measured if r["ok"] and not r["correct"]),
        sum(1 for r in measured if not r["ok"] and r["correct"])))
    if transport:
        print("   transport (%d, hors taux et percentiles) : %s"
              % (len(transport), dict(Counter(r["stage"] for r in transport))))
    print("   champs OK %s | étages %s | tours %s" % (fields_ok, dict(stages), dict(turns)))
    print("   p50=%.2fs p95=%.2fs max=%.2fs mur=%.1fs (%.2f items/s)" % (
        pct(dts, .5), pct(dts, .95), max(dts) if dts else 0, wall,
        len(measured) / wall if wall else 0))
    return {"n": len(rows), "measured": len(measured), "transport": len(transport),
            "transport_stages": dict(Counter(r["stage"] for r in transport)),
            "gate_ok": ok, "correct": corr,
            "false_ok": sum(1 for r in measured if r["ok"] and not r["correct"]),
            "false_reject": sum(1 for r in measured if not r["ok"] and r["correct"]),
            "fields_ok": fields_ok, "stages": dict(stages), "turns": dict(turns),
            "p50_s": round(pct(dts, .5), 2), "p95_s": round(pct(dts, .95), 2),
            "max_s": round(max(dts), 2) if dts else 0, "wall_s": round(wall, 1)}


def breakdown(rows, truth):
    """Classify every false-ok by how its title relates to the true one.

    The gate checks a verbatim substring; this is what it let through:
    `titre-vide` (nothing returned at all -- `"".endswith` is always true, so
    this used to be filed as a truncation), `egal-mais-ko` (truth is right,
    another field failed), `prefixe-tronque` (truncation),
    `sous-chaine-interne`, `autre`, `non-json`."""
    cat = Counter()
    examples = {}
    for r in rows:
        if not (r["ok"] and not r["correct"]):
            continue
        try:
            ans = json.loads(r["answer"])
        except Exception:
            ans = None
        got = None if ans is None else ans.get("titre")
        t = truth.get(r["numero"], "")
        if not isinstance(got, str):
            cat["non-json"] += 1
            examples.setdefault("non-json", []).append((r["numero"], r["answer"][:100]))
            continue
        got = got.strip()
        if got == "":
            # `"".endswith(t)` is true for every t: an empty answer must be
            # classed before the truncation test, or it inflates that class.
            cat["titre-vide"] += 1
            examples.setdefault("titre-vide", []).append((r["numero"], t[:90]))
            continue
        if got == t:
            cat["egal-mais-ko"] += 1
        elif t.endswith(got):
            cat["prefixe-tronque"] += 1
            examples.setdefault("prefixe-tronque", []).append((r["numero"], got[:70]))
        elif got in t:
            cat["sous-chaine-interne"] += 1
            examples.setdefault("sous-chaine-interne", []).append(
                (r["numero"], got[:70], t[:90]))
        else:
            cat["autre"] += 1
            examples.setdefault("autre", []).append((r["numero"], got[:70], t[:100]))
    print("-- faux-ok par classe : %s" % dict(cat))
    for k, v in examples.items():
        print("-- %s (%d)" % (k, len(v)))
        for x in v[:5]:
            print("   ", x)
    return dict(cat)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Pilote extract #663 sur materiau reel.")
    ap.add_argument("--env", default=os.environ.get("VOLTRON_ENV_FILE", ""),
                    help="fichier env portant %s (defaut: $VOLTRON_ENV_FILE)" % KEY_NAME)
    ap.add_argument("--digest", required=True, help="digest JSONL (number, title, is_pr)")
    ap.add_argument("--base", default="http://127.0.0.1:5029")
    ap.add_argument("--out", default="voltron_extract_pilot",
                    help="prefixe des deux fichiers de sortie")
    ap.add_argument("--pass-size", type=int, default=120)
    ap.add_argument("--stage-c-cap", type=int, default=16,
                    help="arret si l'etage c (Swift) est atteint N fois")
    ap.add_argument("--smoke", action="store_true", help="3 elements, une seule passe")
    ap.add_argument("--breakdown", action="store_true",
                    help="classer les faux-ok par relation de titre")
    args = ap.parse_args(argv)
    if not args.env:
        raise SystemExit("--env requis (ou $VOLTRON_ENV_FILE)")

    key = read_key(args.env)
    items = load_corpus(args.digest)
    truth = {it["gt"]["numero"]: it["gt"]["titre"] for it in items}
    half = 3 if args.smoke else min(args.pass_size, len(items) // 2)
    print("corpus : %d enregistrements reels ; passes de %d" % (len(items), half))
    passes = {"p1-anciennes": items[:half]}
    if not args.smoke:
        passes["p2-recentes"] = items[-half:]
    summary = {"corpus": len(items), "pass_size": half, "stage_c_cap": args.stage_c_cap}
    all_rows = []
    with io.open(args.out + "_results.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for name, subset in passes.items():
            rows, stage_c, wall = run_pass(args.base, key, name, subset,
                                           args.stage_c_cap)
            all_rows.extend(rows)
            summary[name] = summarise(rows, wall, name)
            summary[name]["stage_c"] = stage_c
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    total_wall = sum(summary[k]["wall_s"] for k in passes)
    summary["total"] = summarise(all_rows, total_wall, "TOTAL")
    if args.breakdown:
        summary["false_ok_classes"] = breakdown(all_rows, truth)
    with io.open(args.out + "_summary.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
