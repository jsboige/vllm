"""fix_lot40.py [--apply] : rewrites the lot issue #35849 (title and body) after Lean-19 was refused at its leaf.
The lot was created for two pages; its body then claimed that no open issue named either target, which the leaf's own
search contradicted for Lean-19. The body is rebuilt the way pubx.py builds it (leaf rows from the state file, the
trailer), from the corrected lot40.json. Under ghapp.sh for --apply."""
import json, pathlib, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot40_3012")
APPLY = "--apply" in sys.argv
cfg = json.loads((ROOT / "lot40.json").read_text(encoding="utf-8"))
S = json.loads((ROOT / "lot40.state.json").read_text(encoding="utf-8"))
PN = S["parent"]
BOT = "🤖 Generated with [Claude Code](https://claude.com/claude-code)"
rows = []
for x in cfg["leaves"]:
    v = S["leaves"].get(x["target"])
    rows.append(f"- {'#'+str(v['issue'])+' ' if v else '(fiche en préparation) '}{x['short']} — cible `{x['target']}`")
body = cfg["body"].replace("@@LEAVES@@", "\n".join(rows)) + "\n\n" + BOT + "\n"
assert "@@LEAVES@" not in body and "Lean-19, la" not in body
assert not any("Lean-19" in t for t in S["leaves"]), "a Lean-19 leaf must not be in the state file"
# the state file must not keep a half-written entry for the refused target
print("state : lot", PN, "| leaves", {k.split('/')[-1]: v["issue"] for k, v in S["leaves"].items()})
def gh(*a):
    r = subprocess.run(["gh", "api", *a], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit("gh failed: " + r.stderr[:300])
    return r.stdout
cur = json.loads(gh("repos/jsboige/CoursIA/issues/" + str(PN)))
print("before : title", cur["title"][:90], "| leaves in body", cur["body"].count("cible `"))
(ROOT / "lot40_body_final.md").write_text(body, encoding="utf-8", newline="\n")
if APPLY:
    assert str(cur["number"]) == "35849"
    payload = ROOT / "_patch_lot40.json"
    payload.write_text(json.dumps({"title": cfg["title"], "body": body}, ensure_ascii=False), encoding="utf-8")
    print("PATCHED", gh("--method", "PATCH", f"repos/jsboige/CoursIA/issues/{PN}", "--input", str(payload), "--jq", "{number, updated_at}").strip())
    after = json.loads(gh("repos/jsboige/CoursIA/issues/" + str(PN)))
    print("after : title", after["title"][:90], "| leaves in body", after["body"].count("cible `"), "| body == computed", after["body"] == body)
    assert after["body"] == body and after["title"] == cfg["title"]
else:
    print("DRY : nothing changed")
