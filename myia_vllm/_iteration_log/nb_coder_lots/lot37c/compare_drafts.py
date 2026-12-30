"""compare_drafts.py : le brouillon rendu par le maker et le corps PUBLIE de la feuille doivent
porter la meme phrase de figure (regle d'echelle + verifications `Exige`)."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("D:/vllm/.tmp/lot37c_pub_0100")
PAIRS = {"s07": 35752, "s16": 35753, "s27": 35754, "s30": 35755, "s30b": 35756}


def published(n):
    r = subprocess.run(["gh", "api", "-X", "GET", f"repos/jsboige/CoursIA/issues/{n}"],
                       capture_output=True, text=True, encoding="utf-8")
    assert not r.returncode, r.stderr[:200]
    return json.loads(r.stdout)["body"].replace("\r\n", "\n")


def bullet(text, prefix):
    m = re.search(r"- " + re.escape(prefix) + r"[^\n]*", text)
    return m.group(0) if m else ""


ok = True
for k, n in PAIRS.items():
    d = (ROOT / f"draft/{k}.md").read_text(encoding="utf-8")
    p = published(n)
    bd = bullet(d, "Figure (mesuré sur la source) :")
    bp = bullet(p, "Figure (mesuré sur la source) :")
    a = "ÉCHELLE (règle mesurée le 30/12" in bd and "chacune d'elles est vérifiée par `Exige`" in bd
    b = "ÉCHELLE (règle mesurée le 30/12" in bp and "chacune d'elles est vérifiée par `Exige`" in bp
    same = bd == bp
    print(f"{k} (#{n}) : brouillon={'oui' if a else 'NON'} publie={'oui' if b else 'NON'} "
          f"| paragraphe de figure identique : {same} | {len(bd)} / {len(bp)} car.")
    if bd and bp and not same:
        for i, (x, y) in enumerate(zip(bd, bp)):
            if x != y:
                print("   premier ecart a", i, repr(bd[max(0, i - 60):i + 60]), "||", repr(bp[max(0, i - 60):i + 60]))
                break
    ok = ok and a and b
print("OK" if ok else "ECART")
