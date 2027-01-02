# -*- coding: utf-8 -*-
"""belt_set_aside_branch.py -- map, then set aside (nothing is deleted) the delivery branches held by
grains of one lot issue whose relaunch the harness refuses `refused-branch-held`.

Measured in the pinned harness (nb_coder_driver.py l.16078-16175, l.11164-11197, l.10952-10991, 02/01/2027):
- the stage-5 preflight reads the LOCAL branch of deterministic name `default_pr_branch(issue, notebook)`;
  a free local name lets the launch through;
- but a fresh run pushes `-u origin <branch>` WITHOUT a lease: a name origin still holds would make the
  run pay the whole build, then die at the push.
So two gestures, in this order, and nothing else:
  1. local   : `git branch -m <branch> <branch>-kept-<head[:10]>` -- the gesture the refusal advises;
  2. remote  : push the kept name, read its head back, then remove the old name UNDER A LEASE
     (`--force-with-lease=refs/heads/<branch>:<head read>`). Reversible: `git push origin <kept>:<branch>`.
Preconditions (those of `set_aside_own_commits`, l.11200-11211): every commit past origin/main carries
the harness's own author, no PR on the branch, no worktree holds it, the head did not move since the
manifest. Manifest and bundles are written BEFORE any gesture.

usage : belt_set_aside_branch.py --issue <n> --check <target prefix>...        read-only; writes manifest + bundles
        belt_set_aside_branch.py --issue <n> --ecarter <manifest.json>         does the gestures, checks after each

A target prefix is the start of the notebook's file name (`GROTH-09-`): the branch names are computed by
the harness's own `default_pr_branch` from the QUEUE lines, never typed by hand.
"""
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
REPO = "D:/Production/nbcoder/coursia-tapis"
QUEUE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/queue.jsonl")
STATE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
GHAS = "D:/roo-extensions/scripts/github/gh-as.sh"
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"   # a bare `bash` from Python resolves to WSL's (measured 02/01)
OWN_AUTHOR = "nb-coder"


def git(*a, timeout=240):
    r = subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def load_driver():
    spec = importlib.util.spec_from_file_location("nb_coder_driver", HARNESS / "nb_coder_driver.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["nb_coder_driver"] = mod
    spec.loader.exec_module(mod)
    return mod


def pr_count(branch):
    r = subprocess.run([GIT_BASH, GHAS, "jsboige", "api",
                        "repos/jsboige/CoursIA/pulls?state=all&head=jsboige:%s&per_page=5" % branch,
                        "--jq", "length"], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    return r.returncode, r.stdout.strip(), r.stderr.strip()[:200]


def grains_depuis_file(drv, issue, prefixes):
    """(prefix, issue, notebook, branch) read from the queue -- never typed by hand."""
    out = []
    for ligne in QUEUE.read_text(encoding="utf-8-sig").splitlines():
        if not ligne.strip():
            continue
        d = json.loads(ligne)
        nb = d.get("notebook") or ""
        stem = nb.rsplit("/", 1)[-1]
        for pref in prefixes:
            if d.get("issue") == issue and stem.startswith(pref):
                out.append((pref, d["issue"], nb, drv.default_pr_branch(d["issue"], nb)))
    return sorted(set(out))


def lire(drv, pref, issue, nb, branch):
    e = {"grain": pref, "issue": issue, "notebook": nb, "branch": branch}
    rc, head, _ = git("rev-parse", "--verify", "-q", "refs/heads/" + branch)
    e["local_head"] = head if rc == 0 and head else None
    if e["local_head"]:
        rc, up, _ = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", branch + "@{upstream}")
        e["upstream"] = up if rc == 0 and up else None
        rc, aout, _ = git("log", "--format=%H%x09%an%x09%cI%x09%s", branch, "--not", "origin/main")
        e["commits"] = [{"sha": c[0], "author": c[1], "date": c[2], "subject": c[3]}
                        for c in (x.split("\t") for x in aout.splitlines()) if c and c[0]] if rc == 0 else None
        e["authors"] = sorted({c["author"] for c in e["commits"] or []})
        rc, fout, _ = git("diff", "--name-status", "origin/main..." + branch)
        e["files"] = fout.splitlines() if rc == 0 else None
    rc, rm, _ = git("ls-remote", "--heads", "origin", "refs/heads/" + branch, timeout=120)
    e["remote_head"] = (rm.split()[0] if (rc == 0 and rm.split()) else None)
    e["ls_remote_rc"] = rc
    e["kept"] = "%s-kept-%s" % (branch, (e["local_head"] or "0" * 40)[:10])
    rc, kt, _ = git("rev-parse", "--verify", "-q", "refs/heads/" + e["kept"])
    e["kept_local_existe"] = bool(rc == 0 and kt)
    rc, rk, _ = git("ls-remote", "--heads", "origin", "refs/heads/" + e["kept"], timeout=120)
    e["kept_remote_existe"] = bool(rc == 0 and rk.split())
    rc, wt, _ = git("worktree", "list", "--porcelain")
    e["porte_par_worktree"] = ("branch refs/heads/" + branch + "\n") in (wt + "\n")
    rc, n, perr = pr_count(branch)
    e["prs"] = int(n) if (rc == 0 and n.strip().isdigit()) else None
    e["pr_erreur"] = perr if rc != 0 else None
    try:
        e["held"] = drv.held_branch(Path(REPO), branch)
    except Exception as exc:                      # the harness's own preflight
        e["held"] = {"erreur": repr(exc)[:200]}
    return e


def bundle(e, out_dir, stamp):
    f = out_dir / ("bundle_%s-%s.bundle" % (e["branch"][-6:], stamp))
    rc, _, err = git("bundle", "create", str(f), "refs/heads/" + e["branch"], "--not", "origin/main")
    vrc, _, verr = git("bundle", "verify", str(f))
    ok = rc == 0 and vrc == 0
    e["bundle"] = {"fichier": str(f), "octets": f.stat().st_size if f.exists() else None,
                   "sha256": hashlib.sha256(f.read_bytes()).hexdigest()[:12] if f.exists() else None,
                   "ok": ok, "erreur": (err or verr)[:200] if not ok else None}
    return e


def mode_check(args, drv):
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    # absolute: git runs with `-C <delivery repo>`, a relative path would land inside it (measured 02/01)
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    g = json.loads(STATE.read_text(encoding="utf-8"))["grains"]
    rc, head, _ = git("rev-parse", "HEAD")
    _, om, _ = git("rev-parse", "origin/main")
    man = {"heure": stamp, "depot": REPO, "HEAD": head, "origin_main": om,
           "auteur_harnais": OWN_AUTHOR, "branches": []}
    print("dépôt %s : HEAD %s, origin/main %s" % (REPO, head[:10], om[:10]))
    for pref, issue, nb, branch in grains_depuis_file(drv, args.issue, args.prefixes):
        s = g.get("#%d:%s" % (issue, nb)) or {}
        e = lire(drv, pref, issue, nb, branch)
        e["statut_grain"] = {k: s.get(k) for k in ("status", "retry", "attempts", "reason")}
        if e["local_head"]:
            e = bundle(e, out_dir, stamp)
        man["branches"].append(e)
        print("\n%s  branche %s" % (pref, branch))
        print("  grain   : status=%s retry=%s attempts=%s" % (s.get("status"), s.get("retry"), s.get("attempts")))
        print("  local   : %s%s" % (e["local_head"], "" if e["local_head"] else "  (ABSENTE)"))
        print("  distant : %s (ls-remote rc=%d)%s" % (
            e["remote_head"], e["ls_remote_rc"], "  upstream=" + e["upstream"] if e.get("upstream") else ""))
        print("  commits : %d hors origin/main, auteurs %s" % (len(e.get("commits") or []), e.get("authors")))
        for c in e.get("commits") or []:
            print("    %s %s %s" % (c["sha"][:10], c["date"], c["subject"][:90]))
        print("  fichiers: %d" % len(e.get("files") or []))
        print("  PR      : %s%s" % (e["prs"], "  erreur=" + e["pr_erreur"] if e["pr_erreur"] else ""))
        print("  worktree: %s" % ("OUI" if e["porte_par_worktree"] else "aucun"))
        print("  gardé   : …%s  local_existe=%s distant_existe=%s" % (
            e["kept"][-30:], e["kept_local_existe"], e["kept_remote_existe"]))
        print("  held()  : %s" % (e["held"]))
        print("  bundle  : %s" % (e.get("bundle") or "aucun (pas de branche locale)"))
    f = out_dir / ("manifeste_branches_tenues_%s.json" % stamp)
    f.write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("\nmanifeste : %s (%d octets, sha256=%s)" % (
        f, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()[:12]))
    return 0


def mode_ecarter(args, drv):
    f = Path(args.ecarter)
    man = json.loads(f.read_text(encoding="utf-8"))
    res = {"manifeste": str(f), "heure": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()), "branches": []}
    for e in man["branches"]:
        r = {"grain": e["grain"], "branch": e["branch"], "gestes": [], "ok": False}
        b, k, h = e["branch"], e["kept"], e["local_head"]
        # -- preconditions, all read again now
        rc, tete, _ = git("rev-parse", "--verify", "-q", "refs/heads/" + b)
        rc2, _, _ = git("rev-parse", "--verify", "-q", "refs/heads/" + k)
        _, wt, _ = git("worktree", "list", "--porcelain")
        prc, pn, perr = pr_count(b)
        _, aut, _ = git("log", "--format=%an", b, "--not", "origin/main")
        auteurs = sorted({a for a in aut.splitlines() if a.strip()})
        pre = {
            "tete_inchangée": rc == 0 and tete == h,
            "garde_inexistant_en_local": rc2 != 0,
            "aucun_worktree": ("branch refs/heads/" + b + "\n") not in (wt + "\n"),
            "aucune_PR": prc == 0 and pn.strip() == "0",
            "auteur_harnais_seul": auteurs == [OWN_AUTHOR],
            "nom_distant_deja_garde": not e["kept_remote_existe"],
        }
        r["préconditions"] = pre
        r["auteurs"] = auteurs
        r["prs"] = pn.strip() if prc == 0 else ("erreur: " + perr)
        if not all(pre.values()):
            r["refus"] = [a for a, v in pre.items() if not v]
            res["branches"].append(r)
            print("%s REFUSÉ : %s" % (e["grain"], r["refus"]))
            continue
        # -- 1. local
        rc, _, err = git("branch", "-m", b, k)
        r["gestes"].append({"local_rename": rc == 0, "erreur": err[:200] if rc else None})
        rc, kt, _ = git("rev-parse", "--verify", "-q", "refs/heads/" + k)
        r["garde_local_tete"] = kt if rc == 0 else None
        r["local_ok"] = rc == 0 and kt == h
        if not r["local_ok"]:
            res["branches"].append(r)
            print("%s : échec du renommage local, on s'arrête pour ce grain" % e["grain"])
            continue
        # -- 2. remote (only while origin still holds the name)
        if e["remote_head"]:
            rc, _, err = git("push", "-u", "origin", "%s:refs/heads/%s" % (k, k))
            r["gestes"].append({"push_garde": rc == 0, "erreur": err[-300:] if rc else None})
            rc, rk, _ = git("ls-remote", "--heads", "origin", "refs/heads/" + k, timeout=120)
            r["garde_distant_tete"] = rk.split()[0] if (rc == 0 and rk.split()) else None
            r["push_garde_ok"] = r["garde_distant_tete"] == h
            if r["push_garde_ok"]:
                rc, rb, _ = git("ls-remote", "--heads", "origin", "refs/heads/" + b, timeout=120)
                tete_d = rb.split()[0] if (rc == 0 and rb.split()) else None
                if tete_d == e["remote_head"]:
                    rc, _, err = git("push", "origin", "--force-with-lease=refs/heads/%s:%s" % (b, tete_d),
                                     ":refs/heads/" + b)
                    r["gestes"].append({"retrait_distant_sous_bail": rc == 0,
                                        "erreur": err[-300:] if rc else None})
                else:
                    r["gestes"].append({"retrait_distant_sous_bail": False,
                                        "erreur": "tête distante changée : %s" % tete_d})
            rc, rb, _ = git("ls-remote", "--heads", "origin", "refs/heads/" + b, timeout=120)
            rc2, rk, _ = git("ls-remote", "--heads", "origin", "refs/heads/" + k, timeout=120)
            r["nom_distant_libre"] = rc == 0 and not rb.split()
            r["garde_distant_toujours_la"] = rc2 == 0 and bool(rk.split()) and rk.split()[0] == h
            r["distant_ok"] = bool(r["nom_distant_libre"] and r["garde_distant_toujours_la"])
        else:
            r["distant_ok"] = True
            r["nom_distant"] = "jamais porté par origin"
        # -- 3. after: the harness's own preflight
        try:
            r["held_après"] = drv.held_branch(Path(REPO), b)
        except Exception as exc:
            r["held_après"] = {"erreur": repr(exc)[:200]}
        r["ok"] = bool(r["local_ok"] and r["distant_ok"] and r["held_après"] is None)
        res["branches"].append(r)
        print("%s : ok=%s | local %s | distant %s | held() après = %s" % (
            e["grain"], r["ok"], r["local_ok"], r["distant_ok"], r["held_après"]))
        for gste in r["gestes"]:
            print("    %s" % gste)
    fo = f.parent / ("ecarter_branches_%s.resultat.json" % res["heure"])
    fo.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("\nrésultat : %s" % fo)
    return 0 if all(x["ok"] for x in res["branches"]) else 3


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--issue", type=int, required=True)
    ap.add_argument("prefixes", nargs="+")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--ecarter", metavar="MANIFESTE")
    ap.add_argument("--out-dir", default="D:/vllm/.tmp/belt-set-aside")
    a = ap.parse_args()
    if bool(a.check) == bool(a.ecarter):
        ap.error("--check ou --ecarter <manifeste>, l'un des deux")
    drv = load_driver()
    return mode_check(a, drv) if a.check else mode_ecarter(a, drv)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
