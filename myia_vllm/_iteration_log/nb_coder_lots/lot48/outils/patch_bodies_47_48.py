"""patch_bodies_47_48.py — met a jour les corps des deux lots avec les identifiants
reels des dernieres specs (le pilote prend la DERNIERE spec d'une cible ; le corps
doit donc nommer les bons commentaires).

Usage : patch_bodies_47_48.py
"""
import re
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GIT_BASH = "C:/Program Files/Git/bin/bash.exe"
GHAPP = "D:/Production/nbcoder/operator-kit-20261223/cyc/ghapp.sh"
RACINE = Path("D:/vllm/.tmp/cyc0730/lot47v")

REMPLACEMENTS = {
    36499: {
        "8285024498": "8285130885",   # NLP-10
        "8285026113": "8285132574",   # GROTH-09
        "8285027831": "8285134446",   # GROTH-10
        "8285029577": "8285136294",   # GROTH-12
        "8285031204": "8285137971",   # LANGLANDS-03
    },
    36458: {
        "8278655219": "8285121935",   # SERRE-01
        "8278655697": "8285120356",   # Echelles-01
        "8278656643": "8285123585",   # RAG-04
        "8278657118": "8285125170",   # RAG-04b
    },
}

for issue, table in REMPLACEMENTS.items():
    r = subprocess.run([GIT_BASH, GHAPP, "gh", "api", f"repos/jsboige/CoursIA/issues/{issue}",
                        "--jq", ".body"], capture_output=True, encoding="utf-8", errors="replace")
    out = r.stdout
    i = out.find("\n")
    body = out[i + 1:] if i >= 0 else out
    avant = body
    for ancien, nouveau in table.items():
        body = body.replace(ancien, nouveau)
    if body == avant:
        print(issue, ": rien a remplacer (ids deja a jour) ?")
        continue
    # une ligne de note sur la revision, apres la liste des cibles
    note = ("\n**Specs révisées (second passage, 01/01 16:07Z)** : les quatre specs "
            "ci-dessus ont été republiées après la lecture des constats du critique "
            "(tableau `## Tolerances` réécrit avec le vocabulaire reconnu par la porte, "
            "section « Rectifications exigées » ajoutée). Le pilote prend la dernière spec "
            "d'une cible : ce sont ces quatre-là qui font foi.\n")
    if "Specs révisées" not in body:
        marqueur = "\n**Ce que portent les cinq specs**"
        if marqueur in body:
            body = body.replace(marqueur, note + marqueur, 1)
        else:
            body += note
    payload = RACINE / f"body_{issue}_patched.json"
    import json
    payload.write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8", newline="\n")
    r2 = subprocess.run([GIT_BASH, GHAPP, "gh", "api", "-X", "PATCH",
                         f"repos/jsboige/CoursIA/issues/{issue}",
                         "--input", payload.as_posix(), "--jq", ".number, .updated_at"],
                        capture_output=True, encoding="utf-8", errors="replace")
    print(issue, "PATCH rc=%d %s %s" % (r2.returncode, r2.stdout.strip(), r2.stderr.strip()[-200:]))
print("heure UTC :", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
