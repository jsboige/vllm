"""pr_threads.py -- lecture seule : revues et commentaires d'une PR CoursIA, corps complet pour ceux des autres.
usage : python pr_threads.py <n> [<n> ...]
"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GH_AS = "D:/roo-extensions/scripts/github/gh-as.sh"
MINE = ("jsboige", "coursia-lane-ai-01[bot]", "myia-ai-01")


def api(path):
    r = subprocess.run([GIT_BASH, GH_AS, "jsboige", "api", path], capture_output=True, text=True, encoding="utf-8")
    t = "\n".join(l for l in r.stdout.splitlines() if not l.startswith("[gh-as]")).strip()
    return json.loads(t) if t[:1] in "{[" else None


for n in sys.argv[1:]:
    print("=" * 100)
    print("PR #%s" % n)
    for r in api(f"repos/jsboige/CoursIA/pulls/{n}/reviews?per_page=100") or []:
        who = r["user"]["login"]
        body = (r.get("body") or "").strip()
        keep = 4000 if who not in MINE else 300
        print("--- REVUE %s %s %s%s | %s" % (r["state"], r["submitted_at"][:19], who,
                                              " (a repondu)" if r.get("user") and False else "", body[:keep].replace("\n", " ⏎ ")))
    for c in api(f"repos/jsboige/CoursIA/issues/{n}/comments?per_page=100") or []:
        who = c["user"]["login"]
        body = (c.get("body") or "").strip()
        keep = 4000 if who not in MINE else 260
        print("--- COMMENTAIRE %s %s | %s" % (c["created_at"][:19], who, body[:keep].replace("\n", " ⏎ ")))
