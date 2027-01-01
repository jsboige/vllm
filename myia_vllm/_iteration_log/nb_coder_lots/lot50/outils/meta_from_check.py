"""meta_from_check -- lecture seule : le donneur de noyau (kernelspec, language_info) sur origin/main.

usage : python meta_from_check.py <repo git> <sha ou ref> <chemin repo-relatif du carnet>
"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
repo, rev, path = sys.argv[1], sys.argv[2], sys.argv[3]
raw = subprocess.run(["git", "-C", repo, "show", f"{rev}:{path}"], capture_output=True)
if raw.returncode != 0:
    print("ABSENT", path, "on", rev, "|", raw.stderr.decode("utf-8", "replace").strip()[:200])
    sys.exit(2)
nb = json.loads(raw.stdout.decode("utf-8"))
meta = nb.get("metadata", {})
print("PRESENT", path, "on", rev, "| bytes", len(raw.stdout))
print("  kernelspec      ", json.dumps(meta.get("kernelspec"), ensure_ascii=False))
print("  language_info   ", json.dumps({k: v for k, v in (meta.get("language_info") or {}).items()
                                        if k in ("name", "version", "mimetype")}, ensure_ascii=False))
print("  cells           ", len(nb.get("cells", [])))
