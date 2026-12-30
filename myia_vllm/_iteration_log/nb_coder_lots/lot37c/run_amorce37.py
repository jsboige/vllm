"""run_amorce37.py : exécuter les amorces C# du lot 37 UNE fois sous le noyau `.net-csharp` du siège.

Usage : python run_amorce37.py <dossier des .csx> <dossier des sorties .json> <cle>...
Chaque fichier <cle>.csx est lu, exécuté dans un noyau neuf, et sa sortie observée (flux texte,
erreurs, sorties riches) est écrite dans <cle>.json. Zéro jeton de modèle.
"""
import json
import queue
import sys
import time
from pathlib import Path

from jupyter_client.manager import KernelManager

src, out = Path(sys.argv[1]), Path(sys.argv[2])
for key in sys.argv[3:]:
    path = src / f"{key}.csx"
    code = path.read_text(encoding="utf-8")
    km = KernelManager(kernel_name=".net-csharp")
    km.start_kernel()
    kc = km.client()
    kc.start_channels()
    kc.wait_for_ready(timeout=180)
    msg_id = kc.execute(code)
    streams, errors, rich = [], [], []
    deadline = time.time() + 240
    while time.time() < deadline:
        try:
            msg = kc.get_iopub_msg(timeout=10)
        except queue.Empty:
            if kc.is_alive() is False:
                break
            continue
        t = msg["msg_type"]
        c = msg["content"]
        if t == "stream":
            streams.append({"name": c.get("name"), "text": c.get("text", "")})
        elif t == "error":
            errors.append({"ename": c.get("ename"), "evalue": c.get("evalue"),
                           "traceback": [str(x)[:600] for x in (c.get("traceback") or [])][:6]})
        elif t in ("display_data", "execute_result"):
            rich.append({"mime": sorted((c.get("data") or {}).keys()),
                         "text": "".join((c.get("data") or {}).get("text/plain", []))[:400]})
        elif t == "status" and c.get("execution_state") == "idle" \
                and msg["parent_header"].get("msg_id") == msg_id:
            break
    kc.stop_channels()
    km.shutdown_kernel(now=True)
    res = {"file": path.name, "kernel": ".net-csharp",
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "streams": streams, "errors": errors, "rich": rich}
    (out / f"{key}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(key, "| erreurs:", len(errors), "| texte:", repr("".join(s["text"] for s in streams))[:300],
          "| riche:", [r["mime"] for r in rich], flush=True)
