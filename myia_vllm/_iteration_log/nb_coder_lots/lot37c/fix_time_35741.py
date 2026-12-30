"""fix_time_35741.py [--apply] : corrige l'heure citee dans la puce ajoutee a #35741.
La puce disait « regle mesuree le 30/12 02:15Z » ; le PATCH a eu lieu a 02:02:52Z. Une heure
citee dans un corps publie est l'heure du geste, pas une prevision."""
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
APPLY = "--apply" in sys.argv
ROOT = Path("D:/vllm/.tmp/cyc30a")
REPO = "repos/jsboige/CoursIA"
ISSUE = 35741
OLD, NEW = "règle mesurée le 30/12 02:15Z", "règle mesurée le 30/12 02:03Z"


def get_body(n):
    r = subprocess.run(["gh", "api", "-X", "GET", f"{REPO}/issues/{n}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"GET {n}: {r.stderr[:300]}")
    return json.loads(r.stdout)["body"].replace("\r\n", "\n")


body = get_body(ISSUE)
c = body.count(OLD)
print("occurrences", c)
if c == 0 and NEW in body:
    print("deja corrige")
    sys.exit(0)
assert c == 1, c
new = body.replace(OLD, NEW)
if APPLY:
    p = ROOT / f"_spec_{ISSUE}_t.json"
    p.write_text(json.dumps({"body": new}, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(["gh", "api", "-X", "PATCH", f"{REPO}/issues/{ISSUE}", "--input", str(p),
                        "--jq", "{number,html_url}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"PATCH {ISSUE}: {r.stderr[:300]}")
    back = get_body(ISSUE)
    assert back == new, "corps relu different"
    (ROOT / f"spec_{ISSUE}_after.md").write_text(new, encoding="utf-8", newline="")
    print("PATCH relu, corps identique")
