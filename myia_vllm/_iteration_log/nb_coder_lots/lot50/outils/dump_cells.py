"""dump_cells.py — lecture seule : cellules (code, markdown, sorties) d'un carnet source a origin/main.

Usage : dump_cells.py <chemin source> <spec> [<spec> ...]   avec spec = <index>[:code|md|out|all][:<n lignes>]
"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
src = sys.argv[1]
raw = subprocess.run(["git", "-C", "D:/CoursIA", "show", f"origin/main:{src}"], capture_output=True).stdout
nb = json.loads(raw.decode("utf-8"))


def text_of(part):
    return "".join(part) if isinstance(part, list) else str(part or "")


def out_text(cell):
    out = []
    for o in cell.get("outputs") or []:
        if o.get("output_type") == "stream":
            out.append(text_of(o.get("text")))
        elif o.get("output_type") == "error":
            out.append("<error %s>" % o.get("ename"))
        else:
            d = o.get("data") or {}
            if "text/plain" in d:
                out.append(text_of(d["text/plain"]))
            else:
                out.append("<%s>" % ", ".join(sorted(d.keys()))[:80])
    return "".join(out)


for spec in sys.argv[2:]:
    head, _, lim = spec.partition(":")
    kinds, _, n = lim.partition(":")
    n = int(n) if n else 40
    i = int(head)
    c = nb["cells"][i]
    kinds = kinds or "all"
    print("=" * 100)
    print("CELLULE %d (%s) — %s" % (i, c.get("cell_type"), src.split("/")[-1]))
    if c.get("cell_type") == "markdown" and kinds in ("all", "md", "code"):
        print(text_of(c.get("source")))
    if c.get("cell_type") == "code":
        if kinds in ("all", "code"):
            src_lines = text_of(c.get("source")).splitlines()
            print("--- code (%d lignes)" % len(src_lines))
            for ln in src_lines[:n]:
                print("  " + ln[:200])
        if kinds in ("all", "out"):
            lines = out_text(c).splitlines()
            print("--- sortie (%d lignes)" % len(lines))
            for ln in lines[:n]:
                print("  " + ln[:260])
