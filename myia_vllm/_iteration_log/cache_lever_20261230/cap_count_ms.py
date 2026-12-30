"""Count the PR merges by account on the two harness repos over the last 24 h (REST only).

The seat's cap: 24 merges by `myia-ai-01` on 24 h, shared by every lane of the seat.
`merged_by` is not in the list payload, so each merged PR is read once.
"""
import collections
import datetime
import json
import subprocess

REPOS = ("jsboige/jsboige-mcp-servers", "jsboige/roo-extensions")
CAP = 24


def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"gh api failed on {path}: {r.stderr.decode('utf-8', 'replace')[:300]}")
    return json.loads(r.stdout.decode("utf-8"))


now = datetime.datetime.now(datetime.timezone.utc)
since = (now - datetime.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
total = collections.Counter()
print("window:", since, "->", now.strftime("%Y-%m-%dT%H:%M:%SZ"))
for repo in REPOS:
    merged = []
    pages = 0
    for page in range(1, 9):
        items = gh(f"repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page={page}")
        pages += 1
        if not items:
            break
        for it in items:
            if it.get("merged_at") and it["merged_at"] >= since:
                merged.append(it["number"])
        if items[-1]["updated_at"] < since:
            break
    else:
        print(f"WARN {repo}: 8 pages read without leaving the window -> count is a FLOOR")
    c = collections.Counter()
    rows = []
    for n in merged:
        p = gh(f"repos/{repo}/pulls/{n}")
        by = (p.get("merged_by") or {}).get("login")
        c[by] += 1
        if by == "myia-ai-01":
            rows.append((n, p["merged_at"]))
    total.update(c)
    print(f"{repo}: merged in window = {len(merged)} ({pages} list page(s)) -> by account {dict(c)}")
    for n, at in sorted(rows, key=lambda x: x[1]):
        print(f"    #{n} merged_at {at}")
print("TOTAL by account:", dict(total))
print(f"myia-ai-01: {total.get('myia-ai-01', 0)} / {CAP}")
