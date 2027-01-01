"""Publication du lot C# n°43 (issue CoursIA #36390) -- etapes separees, chacune relue.

Usage : python -I publish43_20270101.py <etape> [tags...]
  targets    <tags...>      lit les specs finales, rend les cibles, ecrit targets45.json et claim45.md
  census     <tags...>      absence d'un jumeau C# sur main (API contents), sur le moment
  scan       <tags...>      recherche de revendication sur le NOM EXACT de la cible (corps + commentaires)
  post-specs [--apply] <tags...>   un commentaire [SPEC-DRAFT] par spec, texte du fichier verbatim
  post-claim [--apply]              le commentaire [CLAIMED] de la lane
  patch-claim [--apply]             complete sur place le [CLAIMED] de la lane (jamais de cible perdue)
  verify                    relie chaque commentaire poste et le compare au fichier local

Rien ne se poste sans --apply. Le texte d'une spec n'est poste que si son rapport de relecture
proof_<tag>.out existe (relance rc=0, arbre du pied OK, aucune ligne « !! »).
"""
import importlib.util
import io
import json
import pathlib
import re
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ISSUE = 36404
REPO = "jsboige/CoursIA"
LANE = "myia-ai-01:vllm"
TAPIS = pathlib.Path("D:/Production/nbcoder/coursia-tapis")
BASH = "C:/Program Files/Git/bin/bash.exe"
GH_AS = "d:/roo-extensions/scripts/github/gh-as.sh"
SCAN_MOD = pathlib.Path("D:/vllm/.tmp/mcps-lot41/servers/sk-agent/harness/nb_coder/nb_coder_claim_scan.py")

SPECS = {
    "analyse16": "spec_analyse16.md",
    "echelles08": "spec_echelles08.md",
    "verif10": "spec_verif10.md",
}
STATE = HERE / "posted45.json"
TARGETS = HERE / "targets45.json"
CLAIM = HERE / "claim45.md"
COMMENT_MAX = 65536


def gh(*args):
    p = subprocess.run([BASH, GH_AS, "jsboige", "api", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise SystemExit("gh api %s : rc=%s %s" % (list(args)[:4], p.returncode, p.stderr[-400:]))
    return json.loads(p.stdout) if p.stdout.strip() else {}


def read_spec(tag):
    path = HERE / SPECS[tag]
    raw = path.read_text(encoding="utf-8")
    text = raw.replace("\r\n", "\n")
    lines = text.split("\n")
    if len(lines) < 8:
        raise SystemExit("%s : %d lignes, en-tete incomplet" % (path.name, len(lines)))
    m1 = re.match(r"^\[SPEC-DRAFT\] (\S+) : portage C# \(jumeau `\.net-csharp`, BCL seule\)$", lines[0])
    m3 = re.match(r"^Cible : `([^`]+\.ipynb)`$", lines[2])
    if not m1 or not m3 or lines[1] != "" or lines[3] != "":
        raise SystemExit("%s : en-tete lignes 1-4 non conformes :\n%r" % (path.name, lines[:4]))
    nom, target = m1.group(1), m3.group(1)
    if not target.endswith("-CSharp.ipynb"):
        raise SystemExit("%s : cible sans suffixe -CSharp.ipynb : %s" % (path.name, target))
    if not lines[4].startswith("Spec portage C# -- %s — " % nom):
        raise SystemExit("%s : ligne 5 sans le nom %s : %r" % (path.name, nom, lines[4][:90]))
    if lines[5] != "Grain: MED/notebook-dotnet -- lane %s -- prev: MED/notebook-dotnet #35362" % LANE:
        raise SystemExit("%s : ligne 6 non conforme : %r" % (path.name, lines[5]))
    if lines[7] != "Parent : #%d" % ISSUE:
        raise SystemExit("%s : ligne 8 non conforme : %r" % (path.name, lines[7]))
    source = target[: -len("-CSharp.ipynb")] + "-Python.ipynb"
    if not (TAPIS / source).exists():
        raise SystemExit("%s : source absente du tapis : %s" % (path.name, source))
    if len(text) > COMMENT_MAX:
        raise SystemExit("%s : %d caracteres, limite d'un commentaire %d" % (path.name, len(text), COMMENT_MAX))
    if "\r" in raw:
        print("   note : %s contient des CR, normalises en LF avant postage" % path.name)
    return {"tag": tag, "nom": nom, "target": target, "source": source, "text": text,
            "spec": SPECS[tag], "chars": len(text)}


def proof_summary(tag):
    rep = HERE / ("proof45_%s.out" % tag)
    if not rep.exists():
        return {"present": False}
    out = {"present": True, "rc": None, "alire": None, "arbre": None, "alerte": False}
    for line in rep.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^A\. relance : rc=(\d+)", line)
        if m:
            out["rc"] = int(m.group(1))
        m = re.match(r"^   parmi les differentes : .*a lire=(\d+)", line)
        if m:
            out["alire"] = int(m.group(1))
        if line.startswith("D. pied de spec"):
            out["arbre"] = "OK" if "arbre OK" in line else line.strip()
        if line.strip().startswith("!!"):
            out["alerte"] = True
    return out


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"specs": {}, "claim": None}


def save_state(st):
    STATE.write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")


def issue_comments():
    found, page = [], 1
    while True:
        chunk = gh("-X", "GET", "repos/%s/issues/%d/comments" % (REPO, ISSUE),
                   "-f", "per_page=100", "-f", "page=%d" % page)
        if not isinstance(chunk, list) or not chunk:
            break
        found.extend(chunk)
        if len(chunk) < 100:
            break
        page += 1
        time.sleep(2.1)
    return found


def tags_of(argv):
    return [a for a in argv if not a.startswith("--")]


def main():
    argv = sys.argv[1:]
    if not argv:
        raise SystemExit(__doc__)
    step, rest = argv[0], argv[1:]
    apply = "--apply" in rest
    tags = tags_of(rest)
    for t in tags:
        if t not in SPECS:
            raise SystemExit("tag inconnu : %s (connus : %s)" % (t, ", ".join(SPECS)))

    if step == "targets":
        rows = []
        for t in tags:
            r = read_spec(t)
            rows.append(r)
            print("%-11s | %-52s | spec %5d car." % (t, r["nom"], r["chars"]))
            print("            cible  : %s" % r["target"])
            print("            source : %s" % r["source"])
        if len({r["target"] for r in rows}) != len(rows):
            raise SystemExit("cible en double dans le lot")
        TARGETS.write_text(json.dumps([{k: r[k] for k in ("tag", "nom", "target", "source")} for r in rows],
                                      indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
        claim = ("[CLAIMED] lane %s -- lot C# n°45 (approvisionnement de la lane vllm, route de parité C#) : "
                 "portage C# des carnets de ce lot -- paths: %s\n"
                 % (LANE, ", ".join(r["target"] for r in rows)))
        CLAIM.write_text(claim, encoding="utf-8", newline="\n")
        print("ecrits : %s (%d cibles) et %s (%d car.)" % (TARGETS.name, len(rows), CLAIM.name, len(claim)))
        return

    if step == "census":
        dirs = {}
        for t in tags:
            r = read_spec(t)
            dirs.setdefault(pathlib.PurePosixPath(r["target"]).parent.as_posix(), []).append(r["nom"])
        for d, noms in dirs.items():
            lst = gh("-X", "GET", "repos/%s/contents/%s" % (REPO, d), "-f", "ref=main")
            names = [e.get("name", "") for e in lst] if isinstance(lst, list) else []
            for nom in noms:
                cs = [n for n in names if n.startswith(nom) and "CSharp" in n]
                print("%-52s | %s | jumeau C# sur main : %s" % (nom, "py=%s" % (nom + "-Python.ipynb" in names), cs or "AUCUN"))
            time.sleep(2.1)
        return

    if step == "scan":
        spec = importlib.util.spec_from_file_location("nb_coder_claim_scan", SCAN_MOD)
        S = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(S)
        out = []
        for t in tags:
            r = read_spec(t)
            name = pathlib.PurePosixPath(r["target"]).name
            try:
                res = S.scan_target(gh, name, repo=REPO, lane=LANE)
                verdict = res["verdict"]
                holders = ";".join(sorted({h.get("holder") or "-" for h in res["hits"] if h["state"] == "open"})) or "-"
            except Exception as e:  # noqa: BLE001
                verdict, holders = "REFUS: %s" % str(e)[:90], "-"
            out.append("%-52s | %s | %s" % (name, verdict, holders))
            time.sleep(2.1)
        text = "\n".join(out) + "\n"
        (HERE / "claim_scan45.out").write_text(text, encoding="utf-8", newline="\n")
        sys.stdout.write(text)
        return

    if step == "post-specs":
        st = load_state()
        comments = issue_comments()
        by_first = {}
        for c in comments:
            by_first.setdefault((c.get("body") or "").split("\n")[0].strip(), []).append(c)
        for t in tags:
            r = read_spec(t)
            ps = proof_summary(t)
            print("%-11s | %5d car. | relecture : %s" % (t, r["chars"], ps))
            first = r["text"].split("\n")[0]
            if first in by_first:
                c = by_first[first][0]
                st["specs"][t] = c["id"]
                print("            DEJA POSTE : id %s %s" % (c["id"], c.get("html_url", "")))
                continue
            if str(t) in st["specs"]:
                print("            etat local : id %s, introuvable sur l'issue -- ARRET" % st["specs"][t])
                save_state(st)
                raise SystemExit(2)
            if not (ps.get("present") and ps.get("rc") == 0 and ps.get("arbre") == "OK" and not ps.get("alerte")):
                print("            REFUSE : relecture absente ou non verte (rc, arbre, ligne !!)")
                continue
            if not apply:
                print("            A SEC : posterais ce commentaire (%d car., a lire=%s)" % (r["chars"], ps.get("alire")))
                continue
            jf = HERE / ("post45_%s.json" % t)
            jf.write_text(json.dumps({"body": r["text"]}, ensure_ascii=False), encoding="utf-8", newline="\n")
            res = gh("-X", "POST", "repos/%s/issues/%d/comments" % (REPO, ISSUE), "--input", jf.as_posix())
            st["specs"][t] = res["id"]
            save_state(st)
            (HERE / ("posted45_%s.json" % t)).write_text(json.dumps(res, indent=1, ensure_ascii=False),
                                                         encoding="utf-8", newline="\n")
            print("            POSTE : id %s %s" % (res["id"], res.get("html_url", "")))
            time.sleep(2.1)
        save_state(st)
        return

    if step == "post-claim":
        if not CLAIM.exists():
            raise SystemExit("%s absent : lancer d'abord targets" % CLAIM.name)
        st = load_state()
        body = CLAIM.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
        comments = issue_comments()
        mine = [c for c in comments if (c.get("body") or "").startswith("[CLAIMED] lane %s" % LANE)]
        if mine:
            st["claim"] = mine[0]["id"]
            save_state(st)
            print("DEJA POSTE : id %s %s" % (mine[0]["id"], mine[0].get("html_url", "")))
            return
        print("commentaires [SPEC-DRAFT] attendus : %d | postes (etat local) : %d"
              % (len([c for c in comments if (c.get("body") or "").startswith("[SPEC-DRAFT]")]), len(st["specs"])))
        if not apply:
            print("A SEC : posterais le [CLAIMED] (%d car.) :\n%s" % (len(body), body))
            return
        jf = HERE / "post43_claim.json"
        jf.write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8", newline="\n")
        res = gh("-X", "POST", "repos/%s/issues/%d/comments" % (REPO, ISSUE), "--input", jf.as_posix())
        st["claim"] = res["id"]
        save_state(st)
        print("POSTE : id %s %s" % (res["id"], res.get("html_url", "")))
        return

    if step == "patch-body":
        # Remplace les parametres fictifs <id-tag> du corps de l'issue par les identifiants reels des specs.
        st = load_state()
        cur = gh("-X", "GET", "repos/%s/issues/%d" % (REPO, ISSUE))
        body = cur.get("body") or ""
        new = body
        missing = []
        for t, cid in sorted(st["specs"].items()):
            token = "<id-%s>" % t
            if token not in body:
                continue
            new = new.replace(token, str(cid))
        fx = HERE / "body_fixes44.json"
        if fx.exists():
            fixes = json.loads(fx.read_text(encoding="utf-8"))
            for old, rep in fixes:
                if new.count(old) != 1:
                    raise SystemExit("correction du corps : motif trouve %d fois (attendu 1) : %r -- ARRET"
                                     % (new.count(old), old[:90]))
                new = new.replace(old, rep)
            print("corrections de prose appliquees : %d" % len(fixes))
        left = re.findall(r"<id-[a-z0-9]+>", new)
        print("corps %d -> %d car. | parametres restants : %s | cibles du [CLAIMED] : %d"
              % (len(body), len(new), left or "aucun", len((CLAIM.read_text(encoding="utf-8") if CLAIM.exists() else "").split("paths: ")[-1].split(", "))))
        if left:
            raise SystemExit("des parametres <id-…> n'ont pas de spec postee : ARRET")
        if new == body:
            print("rien a changer")
            return
        if not apply:
            print("A SEC : remplacerait le corps de l'issue")
            return
        jf = HERE / "patch45_body.json"
        jf.write_text(json.dumps({"body": new}, ensure_ascii=False), encoding="utf-8", newline="\n")
        res = gh("-X", "PATCH", "repos/%s/issues/%d" % (REPO, ISSUE), "--input", jf.as_posix())
        (HERE / "patched45_body.json").write_text(json.dumps(res, indent=1, ensure_ascii=False),
                                                  encoding="utf-8", newline="\n")
        print("REMPLACE : corps de l'issue %d -> %d car. | %s" % (len(body), len(res.get("body", "")), res.get("html_url", "")))
        return

    if step == "patch-claim":
        # Remplace sur place le corps du [CLAIMED] de la lane par claim45.md (le lot s'est complete).
        st = load_state()
        if not st.get("claim") or not CLAIM.exists():
            raise SystemExit("pas de [CLAIMED] en etat local, ou %s absent" % CLAIM.name)
        cid = st["claim"]
        cur = gh("-X", "GET", "repos/%s/issues/comments/%s" % (REPO, cid))
        if not (cur.get("body") or "").startswith("[CLAIMED] lane %s" % LANE):
            raise SystemExit("le commentaire %s n'est pas le [CLAIMED] de la lane : ARRET" % cid)
        body = CLAIM.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
        old_paths = (cur.get("body") or "").split("paths: ")[-1].split(", ")
        new_paths = body.split("paths: ")[-1].split(", ")
        if not set(old_paths) <= set(new_paths):
            raise SystemExit("le nouveau corps perdrait une cible du [CLAIMED] actuel : ARRET")
        print("cibles actuelles %d -> nouvelles %d" % (len(old_paths), len(new_paths)))
        if not apply:
            print("A SEC : remplacerait le corps du commentaire %s par :\n%s" % (cid, body))
            return
        jf = HERE / "patch45_claim.json"
        jf.write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8", newline="\n")
        res = gh("-X", "PATCH", "repos/%s/issues/comments/%s" % (REPO, cid), "--input", jf.as_posix())
        (HERE / "patched45_claim.json").write_text(json.dumps(res, indent=1, ensure_ascii=False),
                                                   encoding="utf-8", newline="\n")
        print("REMPLACE : id %s %s | corps %d car." % (cid, res.get("html_url", ""), len(res.get("body", ""))))
        return

    if step == "verify":
        st = load_state()
        for t, cid in sorted(st["specs"].items()):
            local = (HERE / SPECS[t]).read_text(encoding="utf-8").replace("\r\n", "\n")
            c = gh("-X", "GET", "repos/%s/issues/comments/%s" % (REPO, cid))
            body = c.get("body", "")
            print("%-11s | id %s | identique au fichier local : %s | LF seulement : %s | %d car. | %s"
                  % (t, cid, body == local, "\r" not in body, len(body), c.get("html_url", "")))
            time.sleep(2.1)
        if st.get("claim"):
            c = gh("-X", "GET", "repos/%s/issues/comments/%s" % (REPO, st["claim"]))
            local = CLAIM.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
            print("%-11s | id %s | identique au fichier local : %s | %s"
                  % ("claim", st["claim"], c.get("body", "") == local, c.get("html_url", "")))
        return

    raise SystemExit("etape inconnue : %s\n%s" % (step, __doc__))


if __name__ == "__main__":
    main()
