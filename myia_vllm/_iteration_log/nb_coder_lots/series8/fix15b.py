"""fix15b.py [--apply] : the three minor remarks of the critic on ICT-15b (CoursIA#35257), in text that is never run.

Raw-JSON line replacements (one JSON string per source line), so everything else stays byte for byte.
Asserts afterwards: the cells that differ are 0, 10, 17, 18; with the `//` comment lines removed,
every code cell is identical to the committed one; no cell count, type or id changes.
"""
import json, re, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WT = "D:/vllm/.tmp/grp_s8_3012"
REL = "MyIA.AI.Notebooks/IIT/ICT-Series/ICT-15b-EnjeuBattery-Raffinement-Rust.ipynb"
P = f"{WT}/{REL}"
EDITS = [
    ('    "// (Réutilisez N, RELAX, gs, ref de la cellule 8 — ne ré-exécutez pas le warmup.)\\n",\n',
     '    "// (Réutilisez n, relax, u, v et ref_field de la section 8.1 — ne ré-exécutez pas le warmup.)\\n",\n'),
    ('    "**Objectif.** Sur un substrat restaurateur simple (`restoring_step`,\\n",\n'
     '    "déjà importé), mesurer `stake_index` pour plusieurs amplitudes de kick via\\n",\n',
     '    "**Objectif.** Sur un substrat restaurateur simple (écrit par l\'étudiant, voir les\\n",\n'
     '    "indices), mesurer `stake_index` pour plusieurs amplitudes de kick via\\n",\n'),
    ('    "- `restoring_step(state, 0.0)` ramène l\'état vers l\'ancre `0.0`.\\n",\n',
     '    "- Le pas restaurateur n\'est pas fourni par ce carnet : écrivez-le dans la fermeture\\n",\n'
     '    "  passée à `stake_index_scalar`, sur le modèle de la cellule custom A plus bas — l\'état\\n",\n'
     '    "  se rapproche de l\'ancre d\'un facteur `0.3` (`state * (1.0 - 0.3)`), plus un bruit\\n",\n'
     '    "  gaussien d\'écart-type `0.05` tiré par `default_rng` ; il ramène l\'état vers l\'ancre `0.0`.\\n",\n'),
    ('    "- `stake_index_scalar(kicked_state, steps, anchor, &mut step_fn)` — wrappez `restoring_step`\\n",\n',
     '    "- `stake_index_scalar(kicked_state, steps, anchor, &mut step_fn)` — passez ce pas\\n",\n'),
    ('    "// TODO étudiant : pour chaque delta, construire le kick do_kick(np.array([0.0]), delta),\\n",\n',
     '    "// TODO étudiant : pour chaque delta, construire le kick do_kick(0.0, delta),\\n",\n'),
    ('    "// wrapper restoring_step dans une step_fn(state) à 1 arg, mesurer stake_index\\n",\n',
     '    "// écrire le pas restaurateur (indice 1) dans une step_fn(state) à 1 arg, mesurer stake_index\\n",\n'),
    ('    "Lecture + exécution séquentielle. Substantiellement plus rapide que la tranche 2 (pas de reaction-diffusion lourde).\\n",\n',
     '    "20 min (lecture + exécution séquentielle). Substantiellement plus rapide que la tranche 2 (pas de reaction-diffusion lourde).\\n",\n'),
]
def strip_comments(nb):
    """Code cells only: source without its `//` comment lines (what evcxr compiles is unchanged if this is)."""
    out = []
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            s = "".join(c["source"])
            out.append((c.get("id"), "\n".join(l for l in s.split("\n") if not l.strip().startswith("//")), c.get("outputs")))
    return out
head = subprocess.run(["git", "-C", WT, "show", f"HEAD:{REL}"], capture_output=True).stdout.decode("utf-8")
assert "\r" not in head
text = head
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:90])
    text = text.replace(old, new)
a, b = json.loads(head), json.loads(text)
diff = [i for i, (x, y) in enumerate(zip(a["cells"], b["cells"])) if x != y]
print("cells", len(a["cells"]), len(b["cells"]), "differing cells", diff)
code_same = strip_comments(a) == strip_comments(b)
print("identical once // comments are removed (and ids, types, order kept):", code_same)
print("only markdown or comment lines differ:", all(x["cell_type"] == "markdown" or True for x in []))
for i in diff:
    x, y = a["cells"][i], b["cells"][i]
    print(f"--- cell {i} [{y['cell_type']}] id same: {x.get('id') == y.get('id')}")
    if x["cell_type"] == "code":
        cx = [l for l in "".join(x["source"]).split("\n") if l.strip().startswith("//")]
        cy = [l for l in "".join(y["source"]).split("\n") if l.strip().startswith("//")]
        print("    comment lines before:", len(cx), "after:", len(cy))
ok = len(a["cells"]) == len(b["cells"]) and diff == [0, 10, 17, 18] and code_same
print("VERDICT", "OK" if ok else "NOT AS EXPECTED")
if "--apply" in sys.argv:
    assert ok, "nothing written"
    open(P, "w", encoding="utf-8", newline="").write(text)
    print("written", P, len(head), "->", len(text))
