"""lot_comments -- lecture seule : les commentaires d'une issue CoursIA (id, heure, premiere ligne).

usage : python lot_comments.py <issue>
"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
issue = sys.argv[1]
url = f"repos/jsboige/CoursIA/issues/{issue}/comments?per_page=100"
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GH_AS = "D:/roo-extensions/scripts/github/gh-as.sh"
raw = subprocess.run([GIT_BASH, GH_AS, "jsboige", "api", url],
                     capture_output=True, text=True, encoding="utf-8")
txt = raw.stdout
cut = txt.find("[")
if cut > 0:
    txt = txt[cut:]
if raw.returncode != 0:
    print("ECHEC", issue, raw.stderr[:300])
    sys.exit(1)
data = json.loads(txt)
for c in data:
    body = c.get("body", "")
    first = body.strip().splitlines()[0][:150] if body.strip() else "(vide)"
    print("%s  %s  %-22s | %s" % (c.get("id"), c.get("created_at"), c.get("user", {}).get("login"), first))
