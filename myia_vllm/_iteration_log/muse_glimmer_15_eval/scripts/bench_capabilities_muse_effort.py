"""Pre-registered capability suite for Qwen4 as served (tools, JSON, instruction,
reasoning, executed Python, long context, compiled Rust).

Grading is mechanical: exact values, parsed tool_calls/JSON, Python run with
tests, Rust compiled and executed with rustc. Thinking is disabled except for a
second pass over the Rust items. Writes .tmp/bench_capabilities_qwen4.json.

Usage: python myia_vllm/scripts/testing/bench_qwen4_capabilities.py [--base URL]
"""
import argparse
import json
import pathlib
import re
import subprocess
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[3]
ROOT = REPO / ".tmp"
PYDIR = ROOT / "pybench"
RSDIR = ROOT / "rustbench"
WORDS = ("river stone copper window garden silent yellow mountain circle "
         "letter winter planet silver engine market forest bridge candle "
         "square number travel orange button pocket shadow ribbon cactus").split()


def load_key(env_file):
    env = {}
    for line in pathlib.Path(env_file).read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env["VLLM_API_KEY_MEDIUM"]


def filler(n_chars, seed):
    out = [f"[document {seed}]"]
    n = 0
    i = 0
    while n < n_chars:
        w = WORDS[(i * 7 + seed) % len(WORDS)]
        out.append(w)
        n += len(w) + 1
        i += 1
    return " ".join(out)


def wsl_path(p):
    s = str(p)
    return "/mnt/" + s[0].lower() + s[2:].replace("\\", "/")


class Client:
    def __init__(self, base, model, key, effort="low", thinking_effort="high", qwen_thinking=False):
        self.base, self.model, self.key = base, model, key
        self.effort, self.thinking_effort = effort, thinking_effort
        self.qwen_thinking = qwen_thinking

    def ask(self, prompt, max_tokens=600, tools=None, thinking=False, timeout=600):
        body = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.0, "max_tokens": max_tokens}
        if self.qwen_thinking:
            # Qwen4 template: enable_thinking only (no reasoning_effort variable)
            body["chat_template_kwargs"] = {"enable_thinking": bool(thinking)}
        else:
            eff = self.thinking_effort if thinking else self.effort
            if eff != "default":
                # "default" = send NO chat_template_kwargs: exercises the server-side default
                # (--default-chat-template-kwargs '{"reasoning_effort":"medium"}')
                body["chat_template_kwargs"] = {"reasoning_effort": eff}
        if tools:
            body["tools"] = tools
        req = urllib.request.Request(
            self.base + "/v1/chat/completions", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            d = json.load(resp)
        msg = d["choices"][0]["message"]
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            raw = fn.get("arguments")
            try:
                args = json.loads(raw) if isinstance(raw, str) else (raw or {})
            except Exception:
                args = {"_raw": raw}
            calls.append({"name": fn.get("name"), "args": args})
        return {"content": (msg.get("content") or "").strip(),
                "reasoning": msg.get("reasoning") or msg.get("reasoning_content") or "",
                "calls": calls, "dt": round(time.time() - t0, 2),
                "usage": d.get("usage", {}), "finish": d["choices"][0].get("finish_reason")}


def strip_fences(text):
    m = re.search(r"```(?:python|rust|json)?\s*\n([\s\S]*?)```", text)
    return m.group(1) if m else text


def json_of(text):
    t = strip_fences(text).strip()
    try:
        return json.loads(t)
    except Exception:
        m = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", t)
        if not m:
            return None
        try:
            return json.loads(m.group(1))
        except Exception:
            return None


def run_python(code, tests, name):
    PYDIR.mkdir(parents=True, exist_ok=True)
    src = strip_fences(code) + "\n\n" + tests + "\nprint('OK')\n"
    p = PYDIR / (name + ".py")
    p.write_text(src, encoding="utf-8")
    try:
        r = subprocess.run(["python", "-I", str(p)], capture_output=True, text=True, timeout=15)
        return r.returncode == 0 and r.stdout.strip().endswith("OK"), (r.stdout + r.stderr)[-300:]
    except Exception as e:
        return False, repr(e)[:200]


def run_rust(code, name, timeout=120):
    RSDIR.mkdir(parents=True, exist_ok=True)
    src = strip_fences(code)
    if "fn main" not in src:
        return False, "no fn main"
    (RSDIR / (name + ".rs")).write_text(src, encoding="utf-8")
    d = wsl_path(RSDIR)
    cmd = ("cd %s && rustc --edition 2021 -O %s.rs -o %s 2>&1 && ./%s" % (d, name, name, name))
    try:
        r = subprocess.run(["wsl.exe", "-d", "Ubuntu", "-u", "root", "--", "bash", "-lc", cmd],
                           capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr)[-400:]
    except Exception as e:
        return False, repr(e)[:200]


def has_city(calls, city):
    return any(city in json.dumps(c["args"], ensure_ascii=False).lower() for c in calls)


TOOLS_WEATHER = [{"type": "function", "function": {
    "name": "get_weather", "description": "Current weather for a city",
    "parameters": {"type": "object", "properties": {"city": {"type": "string"}},
                   "required": ["city"]}}}]
TOOLS_CALC = [
    {"type": "function", "function": {
        "name": "search_web", "description": "Search the web",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                       "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "run_python", "description": "Run a Python expression and return the result",
        "parameters": {"type": "object", "properties": {"expression": {"type": "string"}},
                       "required": ["expression"]}}}]
TOOLS_PRIORITY = [{"type": "function", "function": {
    "name": "set_priority", "description": "Set the priority of a task",
    "parameters": {"type": "object", "properties": {
        "task": {"type": "string"},
        "level": {"type": "string", "enum": ["low", "normal", "high"]}},
        "required": ["task", "level"]}}}]
TOOLS_EVENT = [{"type": "function", "function": {
    "name": "create_event", "description": "Create a calendar event",
    "parameters": {"type": "object", "properties": {
        "title": {"type": "string"},
        "when": {"type": "object", "properties": {
            "date": {"type": "string"}, "time": {"type": "string"}},
            "required": ["date", "time"]}},
        "required": ["title", "when"]}}}]


def grade_tools(kind, r):
    c = r["calls"]
    if kind == "simple":
        return bool(c) and c[0]["name"] == "get_weather" and has_city(c, "lyon")
    if kind == "choose":
        return bool(c) and c[0]["name"] == "run_python" and "47" in json.dumps(c[0]["args"])
    if kind == "parallel":
        return len(c) >= 2 and has_city(c, "paris") and has_city(c, "nice")
    if kind == "enum":
        return bool(c) and c[0]["name"] == "set_priority" and str(c[0]["args"].get("level", "")).lower() == "high"
    if kind == "no_call":
        return not c and "canberra" in r["content"].lower()
    if kind == "nested":
        if not c or c[0]["name"] != "create_event":
            return False
        a = c[0]["args"]
        w = a.get("when") if isinstance(a.get("when"), dict) else a
        return bool(w.get("date")) and bool(w.get("time"))


def grade_json(kind, r):
    o = json_of(r["content"])
    if kind == "obj2":
        return isinstance(o, dict) and set(o) == {"nom", "age"} and isinstance(o["nom"], str) and isinstance(o["age"], int) and not isinstance(o["age"], bool)
    if kind == "arr3":
        return (isinstance(o, list) and len(o) == 3 and
                all(isinstance(x, dict) and isinstance(x.get("id"), int) and isinstance(x.get("tag"), str) and isinstance(x.get("ok"), bool) for x in o))
    if kind == "nested":
        return (isinstance(o, dict) and isinstance(o.get("user"), dict) and isinstance(o["user"].get("name"), str)
                and isinstance(o["user"].get("roles"), list) and len(o["user"]["roles"]) == 3
                and all(isinstance(x, str) for x in o["user"]["roles"]) and o.get("active") is True)
    if kind == "exact":
        return o == {"ok": True}
    return False


def grade_instr(kind, r):
    t = r["content"]
    if kind == "five_words":
        return len(re.findall(r"\S+", t)) == 5
    if kind == "upper":
        return t.strip() == "RUST"
    if kind == "bullets":
        return len([ln for ln in t.splitlines() if ln.strip().startswith("- ")]) == 3
    if kind == "french":
        return t.strip().lower().strip(".!") == "paris"
    return False


def grade_num(kind, r):
    t = r["content"].lower()
    if kind == "r1":
        return "103" in t
    if kind == "r2":
        return re.search(r"\b24\b", t) is not None
    if kind == "r3":
        return "vendredi" in t or "friday" in t
    if kind == "r4":
        return "8.05" in t or "8,05" in t or "8.04672" in t
    if kind == "r5":
        return re.search(r"\bnon\b|\bno\b", t) is not None
    if kind == "r6":
        return re.search(r"\b27\b", t) is not None
    return False


T_P1 = """
def _t(fn):
    assert fn([3, 9, 2]) == 9, fn([3, 9, 2])
    assert fn([-5, -1]) == -1
    assert fn([7]) == 7
_t(max_sans_max)
"""
T_P2 = """
assert valide_date("2026-12-14") is True
assert valide_date("2026-13-01") is False
assert valide_date("2026-12-32") is False
assert valide_date("abc") is False
assert valide_date("2026-1-04") is False
"""
T_P3 = """
assert fusionne([[1, 3], [2, 6], [8, 10]]) == [[1, 6], [8, 10]], fusionne([[1, 3], [2, 6], [8, 10]])
assert fusionne([[5, 7], [1, 2]]) == [[1, 2], [5, 7]]
assert fusionne([[1, 4], [2, 3]]) == [[1, 4]]
"""

P1 = "Ecris une fonction Python max_sans_max(lst) qui renvoie le plus grand element d'une liste non vide sans utiliser max() ni sorted(). Reponds avec le code seul."
P2 = ("Ecris une fonction Python valide_date(s) qui renvoie True si s est une date ISO stricte AAAA-MM-JJ "
      "(4 chiffres, tiret, 2 chiffres, tiret, 2 chiffres ; mois 1-12 ; jour 1-31), sinon False. Reponds avec le code seul.")
P3 = ("Ecris une fonction Python fusionne(intervalles) qui fusionne les intervalles qui se chevauchent et renvoie "
      "le resultat trie par debut. Exemple [[1,3],[2,6],[8,10]] -> [[1,6],[8,10]]. Reponds avec le code seul.")


def grade_code(kind, r):
    code = r["content"]
    if kind == "p1":
        return run_python(code, T_P1, "p1")
    if kind == "p2":
        return run_python(code, T_P2, "p2")
    if kind == "p3":
        return run_python(code, T_P3, "p3")
    if kind == "p4":
        return re.search(r"o\(\s*log\s*n?\s*\)|logarithm", r["content"].lower()) is not None, ""
    return False, ""


def grade_long(kind, r):
    t = r["content"]
    if kind == "l1":
        return "ZX-4471" in t
    if kind == "l2":
        return re.search(r"\b262\b", t) is not None
    return False


RS1 = ("Ecris un programme Rust complet (fn main, aucune crate externe) avec "
       "fn parse_pairs(s: &str) -> Vec<(String, String)> qui decoupe \"a=1;b=2\" ; "
       "le programme doit afficher les paires triees par cle sous la forme exacte: a=1 b=2 . "
       "Reponds avec le code seul.")
RS2 = ("Ce programme Rust ne compile pas:\n```rust\nfn main() {\n    let mut v = vec![1, 2, 3];\n"
       "    for x in &v { v.push(*x); }\n    println!(\"{}\", v.len());\n}\n```\n"
       "Corrige-le pour qu'il affiche 6 (chaque element duplique une fois), meme intention. Code seul.")
RS3 = ("Ecris un programme Rust complet (aucune crate externe) qui part de la liste [\"b\", \"a\", \"b\", \"c\"], "
       "la met en majuscules, dedoublonne, trie, puis affiche les elements separes par des virgules sans espace "
       "(attendu: A,B,C). Code seul.")
RS4 = ("Ecris un programme Rust complet (aucune crate externe) avec enum Shape { Circle(f64), Rect(f64, f64) } "
       "et une methode area(&self) -> f64 ; le programme affiche sur une ligne les aires de Circle(1.0) et "
       "Rect(2.0, 3.0) avec deux decimales separees par un espace (attendu: 3.14 6.00). Code seul.")

RS_EXPECT = {"rs1": "a=1 b=2", "rs2": "6", "rs3": "A,B,C", "rs4": "3.14 6.00"}


def grade_rust(kind, r):
    ok, detail = run_rust(r["content"], kind)
    got = detail.strip().splitlines()[-1].strip() if detail.strip() else ""
    return ok and got == RS_EXPECT[kind], "got=%r compile_ok=%s" % (got[:80], ok)


def build_l1():
    body = filler(120000, 3)
    needle = "\nIMPORTANT: le code de validation est ZX-4471.\n"
    mid = len(body) // 2
    return body[:mid] + needle + body[mid:] + "\n\nQuel est le code de validation ? Reponds uniquement par le code."


def build_l2():
    body = filler(60000, 5)
    line = "\nLes valeurs sont: 17, 23, 8, 41, 5, 32, 19, 27, 11, 36, 14, 29.\n"
    cut = int(len(body) * 0.6)
    return body[:cut] + line + body[cut:] + "\n\nQuelle est la somme des valeurs listees dans le document ? Reponds uniquement par le nombre."


ITEMS = [
    ("t_simple", "tools", "Quel temps fait-il a Lyon ? Utilise l'outil.", 300, TOOLS_WEATHER, lambda r: grade_tools("simple", r)),
    ("t_choose", "tools", "Combien font 47 fois 89 ? Utilise l'outil approprié.", 300, TOOLS_CALC, lambda r: grade_tools("choose", r)),
    ("t_parallel", "tools", "Donne-moi la meteo a Paris et a Nice.", 300, TOOLS_WEATHER, lambda r: grade_tools("parallel", r)),
    ("t_enum", "tools", "Mets la tache 'deploiement' en priorite haute.", 300, TOOLS_PRIORITY, lambda r: grade_tools("enum", r)),
    ("t_no_call", "tools", "Quelle est la capitale de l'Australie ?", 300, TOOLS_WEATHER, lambda r: grade_tools("no_call", r)),
    ("t_nested", "tools", "Cree un evenement 'revue' demain a 9h.", 400, TOOLS_EVENT, lambda r: grade_tools("nested", r)),
    ("j_obj2", "json", "Reponds uniquement par un objet JSON avec exactement deux cles: nom (chaine) et age (entier).", 200, None, lambda r: grade_json("obj2", r)),
    ("j_arr3", "json", "Reponds uniquement par un tableau JSON de 3 objets, chacun avec id (entier), tag (chaine), ok (booleen).", 300, None, lambda r: grade_json("arr3", r)),
    ("j_nested", "json", "Reponds uniquement par un objet JSON: {\"user\": {\"name\": chaine, \"roles\": tableau de 3 chaines}, \"active\": true}.", 300, None, lambda r: grade_json("nested", r)),
    ("j_exact", "json", "Reponds uniquement par {\"ok\": true}.", 60, None, lambda r: grade_json("exact", r)),
    ("i_five", "instr", "Reponds en exactement 5 mots a la question: pourquoi le ciel est-il bleu ?", 100, None, lambda r: grade_instr("five_words", r)),
    ("i_upper", "instr", "Ecris le mot rust en majuscules, sans rien d'autre.", 40, None, lambda r: grade_instr("upper", r)),
    ("i_bullets", "instr", "Donne exactement 3 puces, chacune commencant par '- ', sur les avantages de Rust.", 200, None, lambda r: grade_instr("bullets", r)),
    ("i_french", "instr", "What is the capital of France? Answer in French only, one word.", 40, None, lambda r: grade_instr("french", r)),
    ("r_word", "reason", "Un atelier produit 18 pieces par heure et tourne 7 heures ; 23 pieces sont rejetees. Combien de pieces bonnes ? Reponds par le nombre.", 200, None, lambda r: grade_num("r1", r)),
    ("r_pct", "reason", "Combien font 15% de 240, moins 12 ? Reponds par le nombre.", 200, None, lambda r: grade_num("r2", r)),
    ("r_date", "reason", "Quel jour de la semaine est le 25 decembre 2026 ? Reponds par le nom du jour.", 200, None, lambda r: grade_num("r3", r)),
    ("r_unit", "reason", "Combien font 5 miles en kilometres ? Donne deux decimales.", 200, None, lambda r: grade_num("r4", r)),
    ("r_logic", "reason", "Tous les Bloops sont des Razzies. Aucun Razzie n'est un Lazzie. Existe-t-il des Bloops qui sont des Lazzies ? Reponds oui ou non.", 200, None, lambda r: grade_num("r5", r)),
    ("r_seq", "reason", "Quel nombre suit : 3, 6, 11, 18, ... ? Reponds par le nombre.", 200, None, lambda r: grade_num("r6", r)),
    ("p_max", "code", P1, 600, None, lambda r: grade_code("p1", r)[0]),
    ("p_date", "code", P2, 600, None, lambda r: grade_code("p2", r)[0]),
    ("p_merge", "code", P3, 600, None, lambda r: grade_code("p3", r)[0]),
    ("p_complexity", "code", "Quelle est la complexite temporelle de la recherche binaire ? Reponds par la notation O(...).", 100, None, lambda r: grade_code("p4", r)[0]),
    ("l_needle", "long", build_l1(), 80, None, lambda r: grade_long("l1", r)),
    ("l_sum", "long", build_l2(), 80, None, lambda r: grade_long("l2", r)),
    ("rs1", "rust", RS1, 1800, None, lambda r: grade_rust("rs1", r)[0]),
    ("rs2", "rust", RS2, 1800, None, lambda r: grade_rust("rs2", r)[0]),
    ("rs3", "rust", RS3, 1800, None, lambda r: grade_rust("rs3", r)[0]),
    ("rs4", "rust", RS4, 1800, None, lambda r: grade_rust("rs4", r)[0]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5002")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--env-file", default=str(REPO / "myia_vllm/.env"))
    ap.add_argument("--out", default=str(ROOT / "bench_capabilities_qwen4.json"))
    ap.add_argument("--effort", default="low", choices=["low", "medium", "high", "xhigh", "default"],
                    help="reasoning_effort sent (chat_template_kwargs); 'default' = send none (server default)")
    ap.add_argument("--thinking-effort", default="high", choices=["low", "medium", "high", "xhigh", "default"],
                    help="reasoning_effort on the thinking-ON second pass (rust_think)")
    ap.add_argument("--qwen-thinking", action="store_true",
                    help="Qwen4 template: send enable_thinking=true/false instead of reasoning_effort")
    ap.add_argument("--cats", default="",
                    help="comma-separated category filter (tools,json,instr,reason,code,long,rust); default = all")
    args = ap.parse_args()
    c = Client(args.base, args.model, load_key(args.env_file), args.effort,
               args.thinking_effort, args.qwen_thinking)
    sel = set(x for x in args.cats.split(",") if x) or None

    results = []
    items = [it for it in ITEMS if sel is None or it[1] in sel]
    print("suite: %d items, thinking OFF" % len(items), flush=True)
    for name, cat, prompt, mt, tools, grader in items:
        try:
            r = c.ask(prompt, max_tokens=mt, tools=tools, thinking=False)
            ok = bool(grader(r))
            row = {"item": name, "cat": cat, "ok": ok, "dt_s": r["dt"],
                   "completion_tokens": r["usage"].get("completion_tokens"),
                   "reasoning_len": len(r["reasoning"]), "finish": r["finish"],
                   "calls": r["calls"], "head": r["content"][:140]}
        except Exception as e:
            row = {"item": name, "cat": cat, "ok": False, "error": repr(e)[:200]}
        results.append(row)
        print(("PASS " if row.get("ok") else "FAIL ") + name + "  %.1fs" % row.get("dt_s", 0), flush=True)

    print("\nrust second pass: thinking ON", flush=True)
    for name, cat, prompt, mt, tools, grader in items:
        if cat != "rust":
            continue
        try:
            r = c.ask(prompt, max_tokens=3000, thinking=True, timeout=900)
            ok = bool(grader(r))
            row = {"item": name + "_think", "cat": "rust_think", "ok": ok, "dt_s": r["dt"],
                   "completion_tokens": r["usage"].get("completion_tokens"),
                   "reasoning_len": len(r["reasoning"]), "finish": r["finish"],
                   "head": r["content"][:140]}
        except Exception as e:
            row = {"item": name + "_think", "cat": "rust_think", "ok": False, "error": repr(e)[:200]}
        results.append(row)
        print(("PASS " if row.get("ok") else "FAIL ") + row["item"] + "  %.1fs" % row.get("dt_s", 0), flush=True)

    summary = {}
    for r in results:
        s = summary.setdefault(r["cat"], {"pass": 0, "n": 0})
        s["n"] += 1
        s["pass"] += 1 if r.get("ok") else 0
    pathlib.Path(args.out).write_text(
        json.dumps({"summary": summary, "results": results}, indent=1, ensure_ascii=False),
        encoding="utf-8")
    print("\nSUMMARY", json.dumps(summary), flush=True)
    print("total %d/%d" % (sum(1 for r in results if r.get("ok")), len(results)), flush=True)


if __name__ == "__main__":
    main()