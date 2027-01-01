"""pyrun.py — rejoue les cellules de code d'un carnet Python (noyau `python3`) dans un noyau
neuf, avec une entrée changée sur option, et compare les sorties à celles commitées (lot Rust n°46).

usage :
  python pyrun.py --src <Source-Python.ipynb> --out <rapport.txt> [--patch <idx>:< ancien>::<nouveau> ...]
                  [--kernel python3] [--cwd <dossier>] [--timeout 300]

--patch remplace, dans la cellule <idx>, la chaîne <ancien> par <nouvelle> (elle doit s'y trouver
une fois exactement). Le rapport liste, par cellule, la sortie rejouée ; la ligne de synthèse dit
quelles cellules bougent par rapport aux sorties commitées.
"""
import argparse, json, os, sys, time

sys.stdout.reconfigure(encoding="utf-8")


def text(outputs):
    out = []
    for o in outputs:
        t = o.get("output_type")
        if t == "stream":
            out.append("".join(o.get("text", "")))
        elif t in ("display_data", "execute_result"):
            d = o.get("data", {})
            if "text/plain" in d:
                s = "".join(d["text/plain"])
                out.append(s if s.endswith("\n") else s + "\n")
            else:
                out.append("<%s:%s>\n" % (t, ",".join(sorted(d))))
        elif t == "error":
            out.append("<ERREUR %s: %s>\n" % (o.get("ename"), o.get("evalue")))
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--patch", action="append", default=[])
    ap.add_argument("--kernel", default="python3")
    ap.add_argument("--cwd", default=None)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--json", default=None, help="écrit aussi les sorties brutes par cellule (comparaison exacte)")
    a = ap.parse_args()

    from jupyter_client.manager import start_new_kernel

    src = json.load(open(a.src, encoding="utf-8"))
    nb = json.loads(json.dumps(src))
    patches = {}
    for p in a.patch:
        idx, rest = p.split(":", 1)
        old, new = rest.split("::", 1)
        patches.setdefault(int(idx), []).append((old, new))
    for idx, reps in patches.items():
        s = "".join(nb["cells"][idx]["source"])
        for old, new in reps:
            if s.count(old) != 1:
                raise SystemExit("patch : %d occurrence(s) de %r dans la cellule %d (attendu 1)" % (s.count(old), old[:60], idx))
            s = s.replace(old, new)
        nb["cells"][idx]["source"] = s.splitlines(keepends=True)

    km, kc = start_new_kernel(kernel_name=a.kernel, cwd=a.cwd or os.path.dirname(os.path.abspath(a.src)))
    rep, moved, still = [], [], []
    raws = {}
    t0 = time.time()
    try:
        for i, c in enumerate(nb["cells"]):
            if c["cell_type"] != "code":
                continue
            outs = []
            msg_id = kc.execute("".join(c["source"]))
            while True:
                msg = kc.get_iopub_msg(timeout=a.timeout)
                t, ct = msg.get("msg_type"), msg.get("content", {})
                if t == "stream":
                    outs.append({"output_type": "stream", "name": ct.get("name", "stdout"), "text": ct.get("text", "")})
                elif t in ("display_data", "execute_result"):
                    outs.append({"output_type": t, "data": ct.get("data", {})})
                elif t == "error":
                    outs.append({"output_type": "error", "ename": ct.get("ename", ""), "evalue": ct.get("evalue", "")})
                elif t == "status" and ct.get("execution_state") == "idle":
                    break
            got, ref = text(outs), text(src["cells"][i].get("outputs", []))
            same = got.rstrip("\n") == ref.rstrip("\n")
            (still if same else moved).append(i)
            raws[i] = outs
            if i in patches:
                same = "ENTREE CHANGEE"
            rep.append("=== cellule %d (%s) ===\n%s" % (i, "identique a la sortie commitée" if same is True else
                                                       "DIFFERE de la sortie commitée" if same is False else same, got))
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
    rep.append("SYNTHESE : cellules identiques %s | cellules qui bougent %s | patches %s | %.1fs | %s"
               % (still, moved, sorted(patches), time.time() - t0, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    open(a.out, "w", encoding="utf-8", newline="").write("\n".join(rep))
    if a.json:
        open(a.json, "w", encoding="utf-8", newline="").write(json.dumps(raws, ensure_ascii=False))
    print(rep[-1])
    raise SystemExit(0)


if __name__ == "__main__":
    main()
