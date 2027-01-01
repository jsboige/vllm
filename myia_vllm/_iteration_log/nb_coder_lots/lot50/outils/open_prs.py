"""open_prs.py -- lecture seule : l'etat des PR ouvertes du depot (titre, brouillon, fusibilite, decision de revue,
checks, taille du diff, corps et commentaires comptees). Sortie : une ligne par PR + un JSON dans le scratch.
usage : python open_prs.py <stamp>
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GH_AS = "D:/roo-extensions/scripts/github/gh-as.sh"
OUT = Path("D:/vllm/.tmp/cyc0730")
stamp = sys.argv[1]


def api(path, *flags):
    r = subprocess.run([GIT_BASH, GH_AS, "jsboige", "api", path, *flags],
                       capture_output=True, text=True, encoding="utf-8")
    t = r.stdout
    cut = t.find("{") if not t.lstrip().startswith("[") else t.find("[")
    if cut and cut > 0:
        t = t[cut:]
    return r.returncode, (json.loads(t) if t.strip() else None), r.stderr


rc, prs, err = api("repos/jsboige/vllm/pulls?state=open&per_page=100&sort=created&direction=desc")
if rc != 0 or prs is None:
    print("ECHEC", err[:300])
    sys.exit(2)
rows = []
for p in prs:
    n = p["number"]
    head = p["head"]["sha"]
    rc2, cr, _ = api(f"repos/jsboige/vllm/commits/{head}/check-runs?per_page=100")
    runs = (cr or {}).get("check_runs", []) if rc2 == 0 and isinstance(cr, dict) else []
    by = {}
    for c in runs:
        key = (c.get("status"), c.get("conclusion"))
        by[key] = by.get(key, 0) + 1
    checks = ", ".join("%s/%s:%d" % (k[0], k[1], v) for k, v in sorted(by.items(), key=lambda kv: str(kv[0])))
    rows.append({
        "n": n, "title": p["title"][:110], "draft": p["draft"], "author": p["user"]["login"],
        "branch": p["head"]["ref"], "mergeable": p.get("mergeable"), "state": p.get("mergeable_state"),
        "decision": (p.get("auto_merge") is not None), "review_comments": p.get("review_comments"),
        "comments": p.get("comments"), "commits": p.get("commits"), "files": p.get("changed_files"),
        "+": p.get("additions"), "-": p.get("deletions"), "created": p["created_at"], "updated": p["updated_at"],
        "checks": checks, "head": head[:10], "body_len": len(p.get("body") or ""),
        "base": p["base"]["ref"],
    })
    print("#%d %s | %s | draft=%s mergeable=%s state=%s | %d fichiers +%s -%s | revues %d, commentaires %d | checks %s | MAJ %s" % (
        n, p["created_at"][:16], p["title"][:90], p["draft"], p.get("mergeable"), p.get("mergeable_state"),
        p.get("changed_files") or 0, p.get("additions"), p.get("deletions"), p.get("review_comments") or 0,
        p.get("comments") or 0, checks or "aucun", p["updated_at"][:16]))
    time.sleep(0.2)
(OUT / f"open_prs_{stamp}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print("lu a", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "|", len(rows), "PR ouverte(s)")
