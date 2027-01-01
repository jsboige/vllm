"""patch_issue_title.py <issue> <titre> -- corrige le titre d'une issue de CoursIA (ghapp.sh).

Usage : patch_issue_title.py 36499 "[Origami Rust] Lot « Rust · vllm n°48 » — ..."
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
titre = sys.argv[2]
payload = Path("D:/vllm/.tmp/cyc0730/lot47v/issue_title_payload.json")
payload.write_text(json.dumps({"title": titre}, ensure_ascii=False), encoding="utf-8", newline="\n")
print("issue", issue, "| titre :", titre[:120])
r = subprocess.run([GIT_BASH, GHAPP, "gh", "api", "-X", "PATCH",
                    f"repos/jsboige/CoursIA/issues/{issue}",
                    "--input", payload.as_posix(), "--jq", ".number, .title"],
                   capture_output=True, encoding="utf-8", errors="replace")
print("PATCH rc=%d\n%s%s" % (r.returncode, r.stdout.strip(), r.stderr.strip()[-300:]))
print("heure UTC :", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
