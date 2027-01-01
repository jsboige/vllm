"""coursia_prs.py -- lecture seule : l'etat de PR CoursIA de la lane (ouverte ou fusionnee, revues, checks).
usage : python coursia_prs.py <stamp> <n> [<n> ...]
"""
import json
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GH_AS = "D:/roo-extensions/scripts/github/gh-as.sh"


def api(path):
    r = subprocess.run([GIT_BASH, GH_AS, "jsboige", "api", path], capture_output=True, text=True, encoding="utf-8")
    t = "\n".join(l for l in r.stdout.splitlines() if not l.startswith("[gh-as]")).strip()
    return r.returncode, (json.loads(t) if t[:1] in "{[" else None)


for n in sys.argv[2:]:
    rc, p = api(f"repos/jsboige/CoursIA/pulls/{n}")
    if rc != 0 or not p:
        print("#%s : illisible" % n)
        continue
    line = "#%s %s | %s | fusionnee=%s | fusibilite=%s | %d fichiers | branche %s | %s" % (
        n, p["state"], p["title"][:84], (p.get("merged_at") or "-")[:19], p.get("mergeable_state"),
        p.get("changed_files") or 0, p["head"]["ref"][:40], p["updated_at"][:16])
    rc, rv = api(f"repos/jsboige/CoursIA/pulls/{n}/reviews?per_page=100")
    if rc == 0 and isinstance(rv, list):
        last = {}
        for r in rv:
            last[r["user"]["login"]] = r["state"]
        line += " | revues " + ", ".join("%s:%s" % (k[:14], v) for k, v in last.items())
    rc, cr = api(f"repos/jsboige/CoursIA/commits/{p['head']['sha']}/check-runs?per_page=100")
    if rc == 0 and isinstance(cr, dict):
        by = {}
        for c in cr.get("check_runs", []):
            k = (c.get("status"), c.get("conclusion"))
            by[k] = by.get(k, 0) + 1
        line += " | checks " + ", ".join("%s/%s:%d" % (k[0], k[1], v) for k, v in sorted(by.items(), key=lambda kv: str(kv[0])))
    print(line)
    time.sleep(0.2)
print("lu a", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
