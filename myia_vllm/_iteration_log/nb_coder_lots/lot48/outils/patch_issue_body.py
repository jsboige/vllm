"""patch_issue_body.py <issue> <corps.md> [--dry] — remplace le corps d'une issue de CoursIA
avec le jeton de la lane (ghapp.sh), via Git Bash (depuis Python, « bash » = WSL, qui ne voit pas D:).

Usage : patch_issue_body.py 36499 D:/vllm/.tmp/cyc0730/lot47v/lot48_body_v2.md [--dry]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GHAPP = "D:/Production/nbcoder/operator-kit-20261223/cyc/ghapp.sh"
issue = sys.argv[1]
body = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip() + "\n"
payload = Path(sys.argv[2]).with_name("issue_patch_payload.json")
payload.write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8", newline="\n")
print("issue", issue, "| corps : %d car., %d lignes | 1re ligne : %s"
      % (len(body), body.count("\n"), body.splitlines()[0][:100]))
if "--dry" in sys.argv:
    raise SystemExit(0)
r = subprocess.run([GIT_BASH, GHAPP, "gh", "api", "-X", "PATCH",
                    f"repos/jsboige/CoursIA/issues/{issue}",
                    "--input", payload.as_posix(), "--jq", ".number, .updated_at"],
                   capture_output=True, encoding="utf-8", errors="replace")
print("PATCH rc=%d\n%s%s" % (r.returncode, r.stdout.strip(), r.stderr.strip()[-400:]))
print("heure UTC :", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
