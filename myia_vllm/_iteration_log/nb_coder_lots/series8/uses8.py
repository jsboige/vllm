import json, re, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
W = "D:/vllm/.tmp/grp_s8_3012/MyIA.AI.Notebooks/IIT/ICT-Series/"
for n in ("ICT-10-FreeEnergySurprise", "ICT-15b-EnjeuBattery-Raffinement", "ICT-11-Capstone-PhiFK/ICT-15l-IndependanceGenerateur"):
    code = "\n".join("".join(c["source"]) for c in json.load(open(W + n + "-Rust.ipynb", encoding="utf-8"))["cells"] if c["cell_type"] == "code")
    uses = collections.Counter(re.findall(r"\bmyia_nb::[A-Za-z_:]+", code))
    uses2 = collections.Counter(m.group(1) for m in re.finditer(r"^\s*use (myia_nb::[A-Za-z_:]+)", code, re.M))
    todo = sorted(set(re.findall(r"// TODO[^\n:]*", code)))
    print(n.split("/")[-1], "| myia_nb:: paths:", dict(uses), "| use lines:", dict(uses2), "| TODO forms:", [t.strip()[:40] for t in todo])
