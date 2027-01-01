import json, io, subprocess, re

REPO = r"D:/Production/nbcoder/coursia-tapis"
REL = "MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Python.ipynb"
raw = subprocess.run(["git", "-C", REPO, "show", "origin/main:" + REL],
                     capture_output=True)
if raw.returncode != 0:
    print("cannot read:", raw.stderr.decode("utf-8", "replace")[:200])
    raise SystemExit(1)
nb = json.loads(raw.stdout.decode("utf-8"))
cells = nb["cells"]
print("cells:", len(cells))
for i, c in enumerate(cells):
    src = c["source"]
    if isinstance(src, list):
        src = "".join(src)
    head = src.strip().split("\n")[0][:88]
    mark = "SK" if re.search(r"sklearn|scikit|CountVectorizer|MultinomialNB|indépendam", src, re.I) else "  "
    print(f"{i:3d} {c['cell_type'][:4]} {mark} | {head}")
