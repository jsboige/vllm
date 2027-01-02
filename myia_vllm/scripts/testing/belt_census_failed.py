# -*- coding: utf-8 -*-
"""belt_census_failed.py -- census of the belt's `failed` grains by cause (last verdict); for those
whose integration went red (`pr-integration-red`) or whose relaunch was refused (`refused-branch-held`),
the state of the delivery branch they hold: pushed, local only, or free.

Reading only. Measured 02/01/2027: 121 `failed` grains -- 26 `pr-integration-red` (21 on the
`twin-parity-changed` guard), 21 `verify-reject`, 21 `gates-failed`, 19 claim refusals -- and, among
the branches held, six approved builds with commits outside main (the stock the series PRs deliver).

Exit 0. The branch names come from the harness's own `default_pr_branch` and the preflight's own
`held_branch`, read on the scheduler's state.
"""
import collections
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
DEPOT = "D:/Production/nbcoder/coursia-tapis"
STATE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
TENUES = ("pr-integration-red", "refused-branch-held")
FAMILLES = ("pr-integration-red", "refused-", "gates-failed", "late-claim", "source-drifted")


def main():
    spec = importlib.util.spec_from_file_location("nb_coder_driver", HARNESS / "nb_coder_driver.py")
    drv = importlib.util.module_from_spec(spec)
    sys.modules["nb_coder_driver"] = drv
    spec.loader.exec_module(drv)
    g = json.loads(STATE.read_text(encoding="utf-8"))["grains"]
    print("statuts :", dict(collections.Counter(v.get("status") for v in g.values())))
    echecs = {k: v for k, v in g.items() if v.get("status") == "failed"}
    causes = collections.Counter()
    for v in echecs.values():
        lv = str(v.get("last_verdict") or "(aucun)")
        causes[lv.split(":")[0] if lv.startswith(FAMILLES) else lv[:60]] += 1
    print("\ncauses des %d grains failed :" % len(echecs))
    for c, n in causes.most_common():
        print("  %3d  %s" % (n, c))
    rouges = collections.Counter()
    for v in echecs.values():
        lv = str(v.get("last_verdict") or "")
        if lv.startswith("pr-integration-red:"):
            rouges[lv.split(":", 1)[1][:70]] += 1
    print("\ngardes rouges à l'intégration (%d grains pr-integration-red) :" % sum(rouges.values()))
    for c, n in rouges.most_common():
        print("  %3d  %s" % (n, c))
    tenus = {k: v for k, v in echecs.items() if str(v.get("last_verdict") or "").startswith(TENUES)}
    print("\ngrains failed à branche de livraison tenue : %d" % len(tenus))
    print("  par issue :", dict(collections.Counter(k.split(":")[0] for k in tenus)))
    poussées = locales = libres = 0
    for k in sorted(tenus, key=lambda k: (int(k.split(":")[0].lstrip("#")), k)):
        v = tenus[k]
        issue = int(k.split(":")[0].lstrip("#"))
        nb = k.split(":", 1)[1]
        b = drv.default_pr_branch(issue, nb)
        h = drv.held_branch(Path(DEPOT), b)
        etat = "libre" if h is None else ("poussée" if h.get("pushed") else "locale")
        libres += h is None
        poussées += bool(h and h.get("pushed"))
        locales += bool(h and not h.get("pushed"))
        date = subprocess.run(["git", "-C", DEPOT, "log", "-1", "--format=%cI", "refs/heads/" + b],
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        print("  %-8s %-40s retry=%s | %-7s %-10s %-16s %s commit(s) hors main | %s" % (
            "#" + str(issue), nb.rsplit("/", 1)[-1][:40], v.get("retry"), etat, (h or {}).get("head", "")[:10],
            date[:16], (h or {}).get("commits_ahead", "-"), str(v.get("last_verdict"))[19:70]))
    print("\n  poussées : %d | locales : %d | libres : %d" % (poussées, locales, libres))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
