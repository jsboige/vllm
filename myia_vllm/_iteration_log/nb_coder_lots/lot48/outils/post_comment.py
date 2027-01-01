"""post_comment.py <issue> <fichier.md> [--dry] -- poste un commentaire sur une issue de CoursIA
avec le jeton de la lane (ghapp.sh), via Git Bash (depuis Python, « bash » = WSL, qui ne voit pas D:).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GHAPP = "D:/Production/nbcoder/operator-kit-20261223/cyc/ghapp.sh"
issue, md = sys.argv[1], Path(sys.argv[2])
body = md.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip() + "\n"
if not body.lstrip().startswith("["):
    raise SystemExit("un commentaire de lane commence par son marqueur […]")
payload = md.with_suffix(".payload.json")
payload.write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8", newline="\n")
print("corps : %d caractères, %d lignes, première ligne : %s" % (len(body), body.count("\n"), body.splitlines()[0][:90]))
if "--dry" in sys.argv:
    raise SystemExit(0)
r = subprocess.run([GIT_BASH, GHAPP, "gh", "api", "-X", "POST",
                    f"repos/jsboige/CoursIA/issues/{issue}/comments",
                    "--input", payload.as_posix(), "--jq", ".html_url"],
                   capture_output=True, encoding="utf-8", errors="replace")
print("POST rc=%d %s %s" % (r.returncode, r.stdout.strip(), r.stderr.strip()[-400:]))
print("heure UTC :", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
