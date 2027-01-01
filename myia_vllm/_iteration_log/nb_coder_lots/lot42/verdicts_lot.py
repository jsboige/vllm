"""Verdicts du critique sur les grains d'un lot (lecture seule) : verify-<issue>.json de chaque dossier de run.

Usage : python -I verdicts_lot.py <issue>
"""
import json
import pathlib
import sys

ISSUE = int(sys.argv[1]) if len(sys.argv) > 1 else 36371
LIVE = pathlib.Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live")
runs = sorted(LIVE.glob("runs/issue-%d-*" % ISSUE), key=lambda d: d.stat().st_mtime)
for d in runs:
    v = d / ("verify-%d.json" % ISSUE)
    f = d / ("facts-%d.json" % ISSUE)
    name = "-"
    try:
        name = json.loads(f.read_text(encoding="utf-8")).get("notebook", "-").split("/")[-1]
    except Exception:  # noqa: BLE001
        pass
    print("=== %s | %s" % (d.name, name))
    if not v.exists():
        print("   pas de verdict (grain en cours)")
        continue
    try:
        j = json.loads(v.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print("   JSON illisible :", e)
        continue
    if isinstance(j, dict):
        print("   cles :", sorted(j.keys())[:30])
        for k in ("verdict", "decision", "status", "approved", "ok", "findings_count", "checked_count", "score"):
            if k in j:
                print("   %s = %s" % (k, json.dumps(j[k], ensure_ascii=False)[:400]))
        for k in ("findings", "constats", "issues", "blockers"):
            if k in j and j[k]:
                val = j[k]
                print("   %s : %d" % (k, len(val) if hasattr(val, "__len__") else 1))
                if isinstance(val, list):
                    for item in val[:6]:
                        print("      -", json.dumps(item, ensure_ascii=False)[:420])
                else:
                    print("      ", json.dumps(val, ensure_ascii=False)[:600])
        print("   extrait :", json.dumps(j, ensure_ascii=False)[:700])
    else:
        print("   type :", type(j).__name__, json.dumps(j, ensure_ascii=False)[:500])
