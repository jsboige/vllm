"""lot43_dump.py -- dump the cells and committed outputs of the two GameTheory pages (read-only clone)."""
import io, json, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
CLONE = "D:/Production/nbcoder/coursia-tapis"
PAGES = {
    "15g": "MyIA.AI.Notebooks/GameTheory/GameTheory-15g-Capstone-Coalitions-Python.ipynb",
    "16e": "MyIA.AI.Notebooks/GameTheory/GameTheory-16e-Populations-Othman-Sandholm-Python.ipynb",
}


def git_blob(path):
    p = subprocess.run(["git", "-C", CLONE, "cat-file", "blob", "origin/main:" + path],
                       capture_output=True)
    return p.stdout.decode("utf-8", "replace")


for tag, path in PAGES.items():
    raw = git_blob(path)
    nb = json.loads(raw)
    cells = nb["cells"]
    print("=== %s : %s" % (tag, path))
    print("cells:", len(cells), "| kernel:", (nb.get("metadata") or {}).get("kernelspec", {}))
    body = io.open("D:/vllm/.tmp/cyc2347/lot40/lot43_%s.txt" % tag, "w", encoding="utf-8", newline="\n")
    for i, c in enumerate(cells):
        src = "".join(c["source"])
        outs = c.get("outputs", []) or []
        body.write("\n" + "=" * 78 + "\nCELL %d [%s]\n" % (i, c["cell_type"]) + "=" * 78 + "\n")
        body.write(src + "\n")
        body.write("-" * 30 + " OUTPUTS (%d) " % len(outs) + "-" * 30 + "\n")
        for o in outs:
            ot = o.get("output_type")
            if ot == "stream":
                txt = "".join(o.get("text", []))
                body.write("[stream %s]\n%s\n" % (o.get("name", ""), txt))
            elif ot in ("execute_result", "display_data"):
                d = o.get("data", {}) or {}
                body.write("[%s] keys=%s\n" % (ot, sorted(d.keys())))
                for k, v in sorted(d.items()):
                    if k == "text/plain":
                        body.write("  text/plain: %s\n" % "".join(v)[:2000])
                    elif k == "image/png":
                        body.write("  image/png: %s bytes (base64)\n" % len("".join(v)))
                    elif k == "text/html":
                        body.write("  text/html: %d chars\n" % len("".join(v)))
                    else:
                        body.write("  %s: %d chars\n" % (k, len("".join(v))))
            elif ot == "error":
                body.write("[error] %s: %s\n" % (o.get("ename"), "".join(o.get("traceback", []))[-800:]))
            else:
                body.write("[%s]\n" % ot)
    body.close()
    print("dumped:", "D:/vllm/.tmp/cyc2347/lot40/lot43_%s.txt" % tag)
