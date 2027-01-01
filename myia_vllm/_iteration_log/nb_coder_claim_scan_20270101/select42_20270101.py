"""Selection du lot C# n°42 (01/01) — lecture seule.

Pour chaque candidate : source Python + jumeau Rust presents dans le clone du tapis, absence de
jumeau C# sur `main` (API contents, une lecture par dossier), profil (cellules, code, imports,
alarms), puis verdict de revendication par nb_coder_claim_scan (PR ms#2585) sur le nom exact de
la cible `<base>-CSharp.ipynb`.
"""
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import time

TAPIS = pathlib.Path("D:/Production/nbcoder/coursia-tapis")
MOD = pathlib.Path("D:/vllm/.tmp/mcps-lot41/servers/sk-agent/harness/nb_coder/nb_coder_claim_scan.py")
BASH = "C:/Program Files/Git/bin/bash.exe"
GH_AS = "d:/roo-extensions/scripts/github/gh-as.sh"
REPO = "jsboige/CoursIA"
LANE = "myia-ai-01:vllm"
OUT = pathlib.Path(__file__).with_name("select42.out")

CANDS = [
    ("ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/"),
    ("InformationTheory-04-Codes-Correcteurs-Modernes", "MyIA.AI.Notebooks/SciencesCalcul/Informatique/InformationTheory/"),
    ("Argumentation-06g-Evidences-Residuelles", "MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/"),
    ("Echelles-09-Horizons-Cosmologiques", "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/"),
    ("Lean-47-Ultrafiltres-Tao-Sheydvasser", "MyIA.AI.Notebooks/SymbolicAI/Lean/"),
    ("Complexity-03q-Strassen-Dualite-Conique-Tripode", "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/"),
    ("GOL-10-Fractran", "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/"),
    ("LANGLANDS-07-chabauty-kim-iwasawa", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/"),
    ("Audio-06-3-Diffusion-Comparison-A-vs-B", "MyIA.AI.Notebooks/GenAI/Audio/06-Diffusion-SOTA/"),
    ("NOMBRES-01-Divisibilite-Pgcd-Euclide-Primalite", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Nombres/"),
    ("QC-Py-Cloud-04-MeanReversion", "MyIA.AI.Notebooks/QuantConnect/Python/"),
    ("QC-Py-Cloud-14-DualMomentum", "MyIA.AI.Notebooks/QuantConnect/Python/"),
]

FLAGS = {
    "figure": r"matplotlib|plotly|seaborn|plt\.|\.plot\(|canvas|svg",
    "alea": r"\brandom\b|np\.random|numpy\.random|randint|shuffle|choice\(",
    "horloge": r"time\.|datetime|perf_counter|monotonic",
    "disque": r"open\(|Path\(|os\.listdir|read_csv|glob\(",
    "reseau": r"requests|urllib|http|socket|download",
}

_spec = importlib.util.spec_from_file_location("nb_coder_claim_scan", MOD)
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)


def gh(*args):
    p = subprocess.run([BASH, GH_AS, "jsboige", "api", *args],
                       capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise S.LiveDataUnavailable(f"gh api {list(args)[:3]}: rc={p.returncode} {p.stderr[-300:]}")
    return json.loads(p.stdout) if p.stdout.strip() else {}


def git(*a):
    return subprocess.run(["git", "-C", str(TAPIS), *a], capture_output=True, text=True).stdout.strip()


lines = []
rows = []
lines.append("tapis HEAD %s | origin/main (ref locale) %s" % (git("rev-parse", "--short=10", "HEAD"), git("rev-parse", "--short=10", "origin/main")))
for base, d in CANDS:
    py = TAPIS / d / (base + "-Python.ipynb")
    rs = TAPIS / d / (base + "-Rust.ipynb")
    prof = "-"
    if py.exists():
        nb = json.loads(py.read_text(encoding="utf-8", errors="replace"))
        cells = nb.get("cells", [])
        code = [c for c in cells if c.get("cell_type") == "code"]
        src = "\n".join("".join(c.get("source", [])) for c in code)
        fl = [k for k, rx in FLAGS.items() if re.search(rx, src)]
        imp = sorted({m.group(1) for m in re.finditer(r"^\s*(?:import|from)\s+([A-Za-z_]\w*)", src, re.M)})
        prof = "%2d cell. %2d code | %-26s | %s | src=%d" % (len(cells), len(code), ",".join(imp)[:26], ",".join(fl) or "-", len(src))
    try:
        lst = gh("-X", "GET", f"repos/jsboige/CoursIA/contents/{d.rstrip('/')}", "-f", "ref=main")
        names = [e.get("name", "") for e in lst] if isinstance(lst, list) else []
        on_main = "py=%s rs=%s cs=%s" % (base + "-Python.ipynb" in names, base + "-Rust.ipynb" in names,
                                          any(n.startswith(base) and "CSharp" in n for n in names))
        cs_names = [n for n in names if n.startswith(base) and "CSharp" in n]
    except Exception as e:  # noqa: BLE001
        on_main, cs_names = "LECTURE ÉCHOUÉE: %s" % e, []
    verdict = holder = "-"
    if on_main == "py=True rs=True cs=False":
        try:
            r = S.scan_target(gh, base + "-CSharp.ipynb", repo=REPO, lane=LANE)
            verdict = r["verdict"]
            holder = ";".join(sorted({h.get("holder") or "-" for h in r["hits"] if h["state"] == "open"})) or "-"
        except Exception as e:  # noqa: BLE001
            verdict = "REFUS: %s" % str(e)[:80]
        time.sleep(2.1)
    rows.append((base, prof, on_main, verdict, holder))
    lines.append("%-52s %s | %s | %-9s | %s %s" % (base, prof, on_main, verdict, holder, cs_names or ""))

text = "\n".join(lines) + "\n"
OUT.write_text(text, encoding="utf-8")
sys.stdout.write(text)
