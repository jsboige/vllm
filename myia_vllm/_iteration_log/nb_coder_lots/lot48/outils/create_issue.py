"""create_issue.py <titre.txt> <corps.md> [--dry] — ouvre l'issue de lot sur jsboige/CoursIA
avec le jeton de la lane (ghapp.sh), via Git Bash (depuis Python, « bash » = WSL, qui ne voit pas D:).

Affiche le numero et l'URL de l'issue creee.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GHAPP = "D:/Production/nbcoder/operator-kit-20261223/cyc/ghapp.sh"
title = Path(sys.argv[1]).read_text(encoding="utf-8").strip()
body = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip() + "\n"
payload = Path(sys.argv[2]).with_name("issue_payload.json")
payload.write_text(json.dumps({"title": title, "body": body}, ensure_ascii=False), encoding="utf-8", newline="\n")
print("titre : %d car. | corps : %d car." % (len(title), len(body)))
print("1re ligne du corps :", body.splitlines()[0][:110])
if "--dry" in sys.argv:
    raise SystemExit(0)
r = subprocess.run([GIT_BASH, GHAPP, "gh", "api", "-X", "POST", "repos/jsboige/CoursIA/issues",
                    "--input", payload.as_posix(), "--jq", ".number, .html_url"],
                   capture_output=True, encoding="utf-8", errors="replace")
print("POST rc=%d\n%s%s" % (r.returncode, r.stdout.strip(), r.stderr.strip()[-400:]))
print("heure UTC :", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
