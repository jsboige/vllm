import io, json
P = "D:/vllm/.tmp/nbcoder/feeder/pending.jsonl"
META = "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/Automata-04-MachinesDeTuring-CSharp.ipynb"
targets = [
    ("MyIA.AI.Notebooks/GenAI/HumorDetection/Humor-01-humor-intro-CSharp.ipynb",
     "MyIA.AI.Notebooks/GenAI/HumorDetection/Humor-01-humor-intro-Python.ipynb"),
    ("MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-05-Coherence-et-Temoin-CSharp.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/VERIF-05-Coherence-et-Temoin-Python.ipynb"),
    ("MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/03-Functional/03-2-Forms/AIEngine-03b-Auditer-un-formulaire-conditionnel-CSharp.ipynb",
     "MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/03-Functional/03-2-Forms/AIEngine-03b-Auditer-un-formulaire-conditionnel-Python.ipynb"),
]
lines = []
for nb, src in targets:
    lines.append({"issue": 36118, "notebook": nb, "source_nb": src, "meta_from": META,
                  "claim": True, "max_stage": 5, "hold_pr": True, "repair_rounds": 3,
                  "timeout": 5400, "claim_late": True})
with io.open(P, "a", encoding="utf-8", newline="\n") as fh:
    for l in lines:
        fh.write(json.dumps(l, ensure_ascii=False) + "\n")
print("ecrit", len(lines), "lignes dans", P)
for l in io.open(P, encoding="utf-8").read().splitlines():
    d = json.loads(l)
    print("  #%s %s <- %s" % (d["issue"], d["notebook"], d["source_nb"]))
