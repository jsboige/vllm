"""rsrun.py — exécute des cellules Rust (noyau `rust`, evcxr) dans un noyau neuf et compare
leurs sorties à celles de la source Python (lot Rust n°46).

usage :
  python rsrun.py --src <Source-Python.ipynb> --cells <dossier de cell_<idx>.rs> --out <exec.ipynb>
                  [--cwd <dossier>] [--kernel rust] [--timeout 600] [--upto <idx>] [--tag <nom>]

Le carnet provisoire est la source dont chaque cellule de code prend pour source le fichier
`cell_<idx>.rs` du dossier (une cellule sans fichier garde un commentaire « // non porte »),
sans aucune sortie. Exécution de TOUTES les cellules de code depuis la première (la ligne
`:dep` doit rester dans la première), sauf --upto.

Comparaison par cellule : le texte stdout (stream stdout + text/plain des résultats affichés),
le texte stderr, les erreurs. « IDENTIQUE » = stdout égal caractère pour caractère.
"""
import argparse, json, os, shutil, sys, time

sys.stdout.reconfigure(encoding="utf-8")


def parts(outputs):
    """(stdout, stderr, erreurs) d'une liste de sorties, en texte."""
    out, err, errs = [], [], []
    for o in outputs:
        t = o.get("output_type")
        if t == "stream":
            (out if o.get("name") != "stderr" else err).append("".join(o.get("text", "")))
        elif t in ("display_data", "execute_result"):
            d = o.get("data", {})
            if "text/plain" in d:
                out.append("".join(d["text/plain"]) + ("\n" if t == "execute_result" and not "".join(d["text/plain"]).endswith("\n") else ""))
            else:
                err.append("<%s:%s>" % (t, ",".join(sorted(d))))
        elif t == "error":
            errs.append("%s: %s" % (o.get("ename"), o.get("evalue")))
    return "".join(out), "".join(err), errs


def first_diff(a, b):
    la, lb = a.split("\n"), b.split("\n")
    for i in range(max(len(la), len(lb))):
        x = la[i] if i < len(la) else "<fin>"
        y = lb[i] if i < len(lb) else "<fin>"
        if x != y:
            return i + 1, x, y
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--cells", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cwd", default=None)
    ap.add_argument("--kernel", default="rust")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--upto", type=int, default=None)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()

    from jupyter_client.manager import start_new_kernel

    src = json.load(open(a.src, encoding="utf-8"))
    nb = json.loads(json.dumps(src))
    nb["metadata"]["kernelspec"] = {"display_name": "Rust", "language": "rust", "name": a.kernel}
    plan = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        f = os.path.join(a.cells, "cell_%d.rs" % i)
        if os.path.exists(f):
            c["source"] = open(f, encoding="utf-8").read().replace("\r\n", "\n").splitlines(keepends=True)
            if not c["source"]:
                c["source"] = ["// (vide)\n"]
            elif not c["source"][-1].endswith("\n"):
                c["source"][-1] += "\n"
        else:
            c["source"] = ["// non porte\n"]
        c["outputs"] = []
        c["execution_count"] = None
        plan.append(i)
    if a.upto is not None:
        plan = [i for i in plan if i <= a.upto]
    shutil.copyfile(a.src, a.out)

    km, kc = start_new_kernel(kernel_name=a.kernel, cwd=a.cwd or a.cells)
    n_id, n_diff, n_empty = 0, 0, 0
    t_all = time.time()
    try:
        for i in plan:
            cell = nb["cells"][i]
            s = "".join(cell["source"])
            outs, t0 = [], time.time()
            msg_id = kc.execute(s)
            while True:
                msg = kc.get_iopub_msg(timeout=a.timeout)
                t, c = msg.get("msg_type"), msg.get("content", {})
                if t == "stream":
                    outs.append({"output_type": "stream", "name": c.get("name", "stdout"), "text": c.get("text", "")})
                elif t == "display_data":
                    outs.append({"output_type": "display_data", "data": c.get("data", {}), "metadata": c.get("metadata", {})})
                elif t == "execute_result":
                    outs.append({"output_type": "execute_result", "data": c.get("data", {}),
                                 "metadata": c.get("metadata", {}), "execution_count": c.get("execution_count")})
                elif t == "error":
                    outs.append({"output_type": "error", "ename": c.get("ename", ""), "evalue": c.get("evalue", ""),
                                 "traceback": c.get("traceback", [])})
                elif t == "status" and c.get("execution_state") == "idle":
                    break
            cell["outputs"] = outs
            po, pe, pe2 = parts(src["cells"][i].get("outputs", []))
            ro, re_, re2 = parts(outs)
            ported = os.path.exists(os.path.join(a.cells, "cell_%d.rs" % i))
            if not ported:
                verdict = "NON PORTE"
            elif re2:
                verdict = "ERREUR"
            elif ro == po:
                verdict = "IDENTIQUE" if ro.strip() else "IDENTIQUE (vide)"
            elif ro.rstrip("\n") == po.rstrip("\n"):
                verdict = "IDENTIQUE hors retouche finale (%d / %d car.)" % (len(ro), len(po))
            else:
                verdict = "DIFF"
            n_id += verdict.startswith("IDENTIQUE")
            n_diff += verdict in ("DIFF", "ERREUR")
            print("cell %2d : %-34s %5.1fs | rust %4d car. / source %4d car. | %d ligne(s)"
                  % (i, verdict, time.time() - t0, len(ro), len(po), po.count("\n")), flush=True)
            if verdict == "DIFF":
                fd = first_diff(po, ro)
                print("     ligne %d\n     SOURCE | %s\n     RUST   | %s" % (fd[0], fd[1][:200], fd[2][:200]), flush=True)
            for e in re2:
                print("     ERREUR : %s" % e[:400], flush=True)
                tb = [o for o in outs if o.get("output_type") == "error"]
                for line in (tb[0].get("traceback") or [])[:12] if tb else []:
                    print("        " + str(line)[:240], flush=True)
            if re_.strip():
                print("     stderr : %s" % re_.strip()[:600], flush=True)
            if verdict == "NON PORTE":
                print("     (sortie source : %d car.)" % len(po), flush=True)
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("TOTAL %s : %d cellules portees identiques, %d en DIFF/ERREUR, %d non portees | %.1fs | %s"
          % (a.tag, n_id, n_diff, len(plan) - n_id - n_diff, time.time() - t_all, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())), flush=True)
    raise SystemExit(1 if n_diff else 0)


if __name__ == "__main__":
    main()
