#!/usr/bin/env python3
"""Qwen4 upstream watch: a closed list of artefacts, read-only, compared with a frozen baseline.

    python qwen4_upstream_watch.py                # exit 0 same, 1 wake, 2 read error
    python qwen4_upstream_watch.py --write-baseline   # + one FROZEN line per key it freezes unseen
    python qwen4_upstream_watch.py --qualify      # + one line of facts per new Hub id

The list is `myia_vllm/configs/qwen4_upstream_watch.json`; this file holds no artefact.
Every criterion is literal: a value read at a path, a substring test on one field.
A failed read is reported, never read as "unchanged". GitHub is read with GITHUB_TOKEN when
it is set, else with `gh auth token` when `gh` is logged in (read once, never printed), else
anonymously (60/h per IP — the shared seat exhausts it). `ids` and `numbers` are compared as
sets: another order is not a wake, an id added or removed is. One exception, printed `SLID` and
not a wake: an id that leaves a full `limit=N` window with no new id (see `window_slid`).
A connection cut before the answer is complete (reset, timeout, truncated body) is read again,
over IPv4 only, and each retry is printed `RETRY`: a read that needed it is reported, not
silently passed (see `get`).
"""
import argparse
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "configs",
                        "qwen4_upstream_watch.json")
GH = "https://api.github.com/"
HF = "https://huggingface.co/api/"
_TOKEN = None
# The address families of the retries, after the default path (None). Measured on po-2028,
# 29/12 06:10Z: huggingface.co is answered by 8 IPv6 and 4 IPv4 addresses there, and one TLS
# handshake in three or four is RESET on the IPv6 path (WinError 10054: the socket is
# connected, the reset comes at the handshake), 25 of 25 reads succeeded over IPv4, and IPv6
# to four other hosts was 24 of 24. urllib keeps the first socket that connects, so the reset
# leaves it no other address to try: a pass of 8 Hub sources ended in exit 2 nearly every
# time (escalation of 19/12, still open 29/12). The network fact itself is not fixed here.
RETRIES = (socket.AF_INET, socket.AF_INET)
BACKOFF = (1.0, 3.0)
RETRYABLE = (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError)
_retries_used = 0


class _OneFamilyHTTPSHandler(urllib.request.HTTPSHandler):
    """HTTPS through one address family only: DNS alone is forced, TLS is the default one."""

    def __init__(self, family):
        super().__init__()
        self.family = family

    def https_open(self, req):
        resolve = socket.getaddrinfo

        def one_family(host, port, family=0, type=socket.SOCK_STREAM, proto=0, flags=0):
            return resolve(host, port, self.family, type, proto, flags)

        socket.getaddrinfo = one_family           # the script is single-threaded
        try:
            return self.do_open(http.client.HTTPSConnection, req, context=self._context)
        finally:
            socket.getaddrinfo = resolve


def _token():
    """The GitHub token to send, or None for an anonymous read.

    GITHUB_TOKEN first; else `gh auth token` once per process (captured, never printed): the
    60/h anonymous bucket of the seat's IP is shared by every lane and was exhausted on 21/12
    (five GitHub artefacts in ERR on a control pass). An authenticated read counts against the
    5 000/h REST bucket shared by the user instead.
    """
    global _TOKEN
    if _TOKEN is None:
        tok = os.environ.get("GITHUB_TOKEN", "").strip()
        if not tok:
            try:
                tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True,
                                     timeout=15).stdout.strip()
            except (OSError, subprocess.SubprocessError):   # no gh on PATH, or it timed out
                tok = ""                                    # not logged in: exit 1, empty stdout
        _TOKEN = tok or False
    return _TOKEN or None


def _fetch(url, family=None):
    """One read; `family` restricts DNS to that address family (None: the system's order)."""
    headers = {"User-Agent": "generic-client/1.0"}
    token = _token() if url.startswith(GH) else None
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    if family is None:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    with urllib.request.build_opener(_OneFamilyHTTPSHandler(family)).open(req, timeout=30) as r:
        return json.load(r)


def get(url):
    """The JSON document at `url`, read again over IPv4 when the connection is cut.

    An answer (404, 429, 500) is not retried: the caller reports it as it is. Three cuts in a
    row raise ONE OSError naming the three, which `main` reports `ERR`: exit 2, never "same".
    """
    global _retries_used
    cuts = []
    for attempt, family in enumerate((None, *RETRIES)):
        if attempt:
            time.sleep(BACKOFF[attempt - 1])
        try:
            return _fetch(url, family)
        except urllib.error.HTTPError:            # a subclass of URLError: an answer, not a cut
            raise
        except RETRYABLE as e:
            cuts.append(f"{type(e).__name__}: {e}")
            if attempt < len(RETRIES):
                _retries_used += 1
                print(f"RETRY {url.split('/')[2]}  {cuts[-1]}  — read again over IPv4 "
                      f"({attempt + 1}/{len(RETRIES)})")
    raise OSError(" | ".join(cuts))


def key_change(expr, live, old):
    """(changed, line) for one watched key against its baseline value.

    `ids` and `numbers` are compared as SETS: the Hub answers a `sort=createdAt` query with ties
    in an order that moves between two passes (21/12: a WAKE with no new id), and that is not a
    change. An id added or removed is one.
    """
    if expr.split(" ")[0] in ("ids", "numbers"):
        new, was = set(str(live).split()), set(str(old or "").split())
        added, removed = sorted(new - was), sorted(was - new)
        if not (added or removed):
            return False, ""
        return True, "+%d %s -%d %s" % (len(added), " ".join(added[:6]), len(removed),
                                        " ".join(removed[:6]))
    if live != old:
        return True, f"{old} -> {live}"
    return False, ""


def window_slid(art, listed, live):
    """True when the only change is ids pushed out of a full `limit=N` window, none added.

    A list sorted by creation date and cut at N loses its oldest id each time any repo enters it,
    also a repo that `skip` hides (GGUF): that says nothing of the id that left, and it woke four
    passes in a day (28-29/12), each with its re-freeze PR. A list shorter than its limit is the
    whole list: an id that leaves it was withdrawn, and stays a wake.
    """
    limit = re.search(r"[?&]limit=(\d+)", art["url"])
    if "ids" not in art["keys"] or not limit or listed < int(limit.group(1)):
        return False
    return not set(str(live["ids"]).split()) - set(str(art["baseline"].get("ids", "")).split())


def read(doc, expr):
    """`a.b[0].c` | `? a.b` (missing -> "-") | `ids` | `numbers` | `max a.b` | `has a.b TEXT` | `reviews`."""
    head, _, rest = expr.partition(" ")
    if head == "ids":
        return " ".join(m["id"] for m in doc)
    if head == "numbers":
        return " ".join(str(p["number"]) for p in doc)
    if head == "max":
        return max((read(x, rest) for x in doc), default="-")
    if head == "?":
        try:
            return read(doc, rest)
        except (KeyError, IndexError, TypeError):
            return "-"
    if head == "has":
        path, text = rest.split(" ", 1)
        return text in str(read(doc, path) or "")
    if head == "reviews":
        last = {}
        for r in doc:
            last[r["user"]["login"]] = r["state"]
        return " ".join(f"{u}:{s}" for u, s in sorted(last.items())) or "-"
    for part in expr.split("."):
        for i in filter(None, part.replace("]", "").split("[")):
            doc = doc[int(i)] if i.isdigit() else doc[i]
    return doc


def qualify(ids):
    for i in ids:
        try:
            info = get(HF + "models/" + i)
            cfg = get("https://huggingface.co/" + i + "/raw/main/config.json")
        except (OSError, KeyError, ValueError) as e:
            print(f"NEW  {i} | config unreadable: {e}")
            continue
        q = cfg.get("quantization_config") or {}
        total = (info.get("safetensors") or {}).get("total")
        print("NEW  {} | arch={} | quant={}/{}/{}/{} | params={} | repo={:.1f} GB | "
              "tag vllm={} | created={} | modified={}".format(
                  i, ",".join(cfg.get("architectures") or ["-"]), q.get("quant_method", "-"),
                  q.get("bits", "-"), q.get("group_size", "-"), q.get("scheme", "-"),
                  f"{total / 1e9:.1f}B" if total else "-",
                  (info.get("usedStorage") or 0) / 1e9, "vllm" in (info.get("tags") or []),
                  (info.get("createdAt") or "-")[:10], (info.get("lastModified") or "-")[:16]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--qualify", action="store_true")
    ap.add_argument("--manifest", default=MANIFEST)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(a.manifest, encoding="utf-8") as f:
        data = json.load(f)
    arts = data["artefacts"]
    errors = wakes = 0
    frozen_keys = frozen_arts = 0
    for art in arts:
        base = GH if art["url"].startswith("repos/") else HF
        try:
            doc = get(base + art["url"])
            listed = len(doc)
            if art.get("skip"):
                doc = [m for m in doc if art["skip"] not in m["id"]]
            live = {k: "-" if (v := read(doc, e)) is None else v for k, e in art["keys"].items()}
        except (OSError, KeyError, IndexError, TypeError, ValueError) as e:   # OSError covers a timeout
            errors += 1
            print(f"ERR  {art['id']}  {type(e).__name__}: {e}")
            continue
        if a.write_baseline:
            # The write reads live: a change that landed after the nominal pass is frozen here
            # for good and will never be a WAKE again -> it is named, one line per frozen key.
            old = art.get("baseline") or {}
            changes = {k: key_change(e, live[k], old.get(k)) for k, e in art["keys"].items()}
            frozen = [k for k, (changed, _) in changes.items() if changed and k in old]
            frozen_keys += len(frozen)
            frozen_arts += bool(frozen)
            for k in frozen:
                print(f"FROZEN {art['id']}  {k}: {changes[k][1]}")
            art["baseline"], art["measured"] = live, time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
            print(f"BASE {art['id']}  {live}")
            continue
        diff = []
        slid = window_slid(art, listed, live)
        for k, e in art["keys"].items():
            changed, line = key_change(e, live[k], art["baseline"].get(k))
            if changed and slid:
                print(f"SLID {art['id']}  {k}: {line}")
            elif changed:
                diff.append(k)
                print(f"WAKE {art['id']}  {k}: {line}")
        wakes += bool(diff)
        if not diff:
            print(f"SAME {art['id']}")
        if a.qualify and diff and "ids" in art["keys"].values():
            old = set(str(art["baseline"].get("ids", "")).split())
            qualify([i for i in str(live.get("ids", "")).split() if i not in old])
    if a.write_baseline:
        if errors:
            print("baseline NOT written: read error above")
            return 2
        with open(a.manifest, "w", encoding="utf-8", newline="\n") as f:
            data.setdefault("_doc", DOC)   # a manifest's own _doc (a seat's, a newer one) is kept
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        if frozen_keys:
            print(f"baseline written; FROZEN {frozen_keys} key(s) on {frozen_arts} artefact(s): "
                  "a WAKE the next passes will not report — qualify each one before committing")
        return 0
    if _retries_used:
        print(f"retries={_retries_used}  (retries over IPv4, one line each above; "
              "every extra attempt counts, the one that fails too)")
    return 2 if errors else 1 if wakes else 0


DOC = ("Closed list of the upstream artefacts the Qwen4 move depends on. Watched by "
       "myia-po-2028:vllm (releve + reveil), acted on by myia-ai-01:vllm. A criterion is "
       "literal: every key of `keys` is compared with `baseline`; any difference is a wake. "
       "To add an artefact: ask myia-ai-01:vllm, then `--write-baseline`.")

if __name__ == "__main__":
    sys.exit(main())
