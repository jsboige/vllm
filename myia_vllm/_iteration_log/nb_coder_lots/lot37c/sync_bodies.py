"""sync_bodies.py : porter les corrections MESUREES (fix_bodies.py) dans les recettes conservees.

- corps du lot 37 : .tmp/lot37c_pub_0100/lot37c_body.md ET lot37c.json (le champ `body` du cfg :
  un appel `leaf` ultérieur de pubx37c.py remplace le corps du parent par celui du cfg) ;
- corps du lot 36 : la recette du depot myia_vllm/_iteration_log/nb_coder_lots/lot36c/lot36c_body.md
  (meme correction que sur l'issue #35740).
Chaque ancienne chaine doit apparaitre EXACTEMENT une fois dans chaque fichier.
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "D:/vllm/.tmp/lot37c_pub_0100")
import fix_bodies  # noqa: E402  (import sans --apply : essai a sec, deux GET seulement)

ROOT = Path("D:/vllm/.tmp/lot37c_pub_0100")
REPO36 = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot36c/lot36c_body.md")


def patch(text, edits, what):
    t = text.replace("\r\n", "\n")
    for old, rep in edits:
        c = t.count(old)
        assert c == 1, (what, c, old[:70])
        t = t.replace(old, rep)
    return t


# 1. lot 37 : corps du brouillon + cfg
b = (ROOT / "lot37c_body.md").read_text(encoding="utf-8")
nb = patch(b, fix_bodies.EDITS[35751], "lot37c_body.md")
(ROOT / "lot37c_body.md").write_text(nb, encoding="utf-8", newline="")
cfg = json.loads((ROOT / "lot37c.json").read_text(encoding="utf-8"))
cfg["body"] = patch(cfg["body"], fix_bodies.EDITS[35751], "lot37c.json")
(ROOT / "lot37c.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
print("lot 37 : corps et cfg corriges")

# 2. lot 36 : recette du depot
r = REPO36.read_text(encoding="utf-8")
nr = patch(r, fix_bodies.EDITS[35740], str(REPO36))
REPO36.write_text(nr, encoding="utf-8", newline="")
print("lot 36 : recette du depot corrigee", len(r.encode()), "->", len(nr.encode()), "octets")
