"""dry36.py : valide les cinq brouillons par la fonction spec() de pubx36c, sans aucune ecriture GitHub,
et cherche les issues ouvertes qui nomment deja chaque cible (lecture seule)."""
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("D:/vllm/.tmp/lot36c_pub_3000")
CFG = ROOT / "lot36c.json"
sys.argv = ["pubx36c.py", str(CFG), "show"]
spec_ = importlib.util.spec_from_file_location("pubx36c", ROOT / "pubx36c.py")
P = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(P)

cfg = json.loads(CFG.read_text(encoding="utf-8"))
KEYS = ["s02", "s09", "s21", "s25", "s26"]
ok = True
for k, x in zip(KEYS, cfg["leaves"]):
    md = ROOT / f"draft/{k}.md"
    try:
        L, src, tgt = P.spec(str(md))
        print("OK  ", k, md.name, len(L.encode()), "octets |", tgt.split("/")[-1])
    except (AssertionError, AttributeError) as e:
        ok = False
        print("FAIL", k, md.name, "->", repr(e)[:300])
    time.sleep(2.5)
    r = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f",
                        'q=repo:jsboige/CoursIA is:open "' + x["target"].split("/")[-1] + '" in:body,comments',
                        "--jq", '.total_count as $n | "total=\\($n)", (.items[]|"\\(.number) \\(.title[0:100])")'],
                       capture_output=True, text=True, encoding="utf-8")
    print("     search:", (r.stdout.strip().replace("\n", " || ") or r.stderr.strip()[:200]))
print("ALL OK" if ok else "SOME FAIL")
