"""idioms.py <notebook.ipynb>... : count Python idioms left in the CODE cells of a notebook (read-only)."""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")
M = [("def ", r"^\s*def\s+\w+\s*\("), ("import", r"^\s*(import|from)\s+\w+"), ("lambda", r"\blambda\b"), ("np.", r"\bnp\."),
     ("plt.", r"\bplt\."), ("print(", r"(?<![\w:!])print\("), ("comprehension", r"\[\s*\w+\s+for\s+\w+\s+in\s"),
     ("elif", r"^\s*elif\b"), ("argsort", r"argsort"), ("# Étape", r"#\s*Étape"), ("self.", r"\bself\."),
     ("range(", r"(?<![\w:.])range\("), ("len(", r"(?<![\w:.])len\("), ("None", r"\bNone\b"), ("True/False", r"\b(True|False)\b"),
     ("dict(", r"(?<![\w:.])dict\("), ("docstring", r'"""'), ("yield", r"\byield\b"), ("lambda-colon", r"^\s*\w+\s*:\s*\w+\s*=.*\bself\b")]
for p in sys.argv[1:]:
    nb = json.load(open(p, encoding="utf-8"))
    print("==", p.replace("\\", "/").split("/")[-1], "cells", len(nb["cells"]), "code", sum(c["cell_type"] == "code" for c in nb["cells"]))
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        for i, line in enumerate("".join(c["source"]).split("\n")):
            for name, rx in M:
                if re.search(rx, line):
                    print(f"   [{name}] {line.strip()[:150]}")
                    break
