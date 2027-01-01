"""post_v4.py -- republie les huit specs corrigees (quatrieme passage, 01/01 18:28Z) comme commentaires
`[SPEC-DRAFT]` sur les deux issues de lot, puis verifie que le harnais epingle y lit bien la revision
la plus recente (la regle du lot : « la revision la plus recente gagne »).

Copie d'abord chaque spec dans le scratch (le payload du POST y reste aussi) : rien n'est ecrit dans
le depot par cet outil.

Usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B post_v4.py [--dry]
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LOTS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots")
SCRATCH = Path("D:/vllm/.tmp/cyc0730")
COPIES = SCRATCH / "payloads_v4"
COPIES.mkdir(parents=True, exist_ok=True)
POST = SCRATCH / "post_comment.py"
# (issue, lot, nom)
CIBLES = [(36458, "lot47", "SERRE-01"), (36458, "lot47", "Echelles-01"), (36458, "lot47", "RAG-04b"),
          (36458, "lot47", "Infer-07b"), (36499, "lot48", "GROTH-09"), (36499, "lot48", "GROTH-10"),
          (36499, "lot48", "GROTH-12"), (36499, "lot48", "LANGLANDS-03")]
dry = "--dry" in sys.argv
for issue, lot, nom in CIBLES:
    src = LOTS / lot / "specs" / (nom + ".md")
    dst = COPIES / (nom + ".md")
    shutil.copy2(src, dst)
    cmd = [sys.executable, "-I", "-B", str(POST), str(issue), str(dst)] + (["--dry"] if dry else [])
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("--- %s (issue #%d) rc=%d" % (nom, issue, r.returncode))
    print(r.stdout.strip()[-500:])
    if r.stderr.strip():
        print("   stderr :", r.stderr.strip()[-300:])
    time.sleep(1.5)
