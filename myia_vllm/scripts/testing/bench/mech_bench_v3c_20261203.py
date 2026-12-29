"""Paired mechanical bench v1 (2026-12-03): every item has an executable or exact-match oracle.

v2 (same day, AFTER a candidate pass had been recorded) -- two oracles are demonstrably false and are fixed here:
q07 expected "2" where the arithmetic answer is 1 (a sister of Pierre has one sister: 2 minus herself), and q17
rejected a correct fraction written in LaTeX. Nothing here is decided on v2 alone: every pass (incumbent and
candidate) is re-scored offline on the SAME stored text (rescore_qa.py), that tool must first reproduce every
recorded v1 verdict item by item, and the v1 and v2 verdicts are both reported. Sections and everything else are
byte-identical to v1 (SHA256 491d7eb1c9665c63cecbd457296bc4eff860536e75f569637372382c12d97042).

v3b (05/12) = mech_bench_v3 (configurable BENCH_HTTP_URL + bearer read from myia_vllm/.env by
BENCH_API_KEY_ENV, added for the authenticated production engine) + the v2 oracle patch above.
The file mech_bench_v3_20261203.py carries the V1 oracles: a pass run with it must be re-scored
(apply_v2.py) before it is compared with any v2-scored pass.

Frozen before any CANDIDATE output was seen. Two items were adjusted after the incumbent's first pass and the incumbent was
then re-run whole on the frozen set: f15 (the prompt did not say the group was female, so "clients" was a fair answer) and
f04 (the checker penalised a correct answer whose explanation quoted the original fault).
Second re-freeze (still before any candidate output): the incumbent had passed t01/t02 by calling the weather tool for
cities the simulator did not know and then saying it had no result. Paris/Lyon/Lille were added to WEATHER_DATA and
t01/t02/t09 now require the final answer to carry the temperatures the tool returned; the per-stream decode duration in
perf used the monotonic clock value instead of an elapsed time (the aggregate rate was correct), and the stream reader
ignored reasoning deltas (a thinking model would be reported as "no stream data"). Incumbent re-run twice.
Sections: code 30 (tests run in an isolated subprocess), tools 15 (simulated tools, multi-turn),
fr 15 (French, mechanical checks), qa 20 (short exact answers), niah 11 (4K/12K/24K), perf 3 loads (N=1/4/8).
Decision rule vs incumbent (profile frog): pass 1 (seed 42) delta >= +10 items on 91 AND exact two-sided
sign test on discordant pairs p <= 0.05; confirmation pass 2 (seed 43) delta >= +5 and pooled p <= 0.05.
Usability: single-stream >= 20 tok/s, N=8 aggregate >= 100 tok/s, truncation (finish=length) <= 5%.
"""
import argparse
import concurrent.futures
import json
import random
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

FROG = 'myia_vllm-mini-frognano-4b'
import os  # bench v3: HTTP target is configurable
HTTP_URL = os.environ.get('BENCH_HTTP_URL', 'http://127.0.0.1:5023/v1/chat/completions')
# bench v3: an authenticated engine (production :5003) needs a bearer. BENCH_API_KEY_ENV names the
# variable; its VALUE is read from myia_vllm/.env at call time (never printed, never on a command line).
# Unset = keyless test containers, exactly as before. Transport only: prompts and oracles are untouched.
ENV_FILE = Path(__file__).resolve().parent.parent / 'myia_vllm' / '.env'


def auth_headers():
    name = os.environ.get('BENCH_API_KEY_ENV')
    if not name:
        return {}
    prefix = name + '='
    for line in ENV_FILE.read_text(encoding='utf-8', errors='replace').splitlines():
        if line.strip().startswith(prefix):
            value = line.split('=', 1)[1].strip().strip('"').strip("'")
            break
    else:
        raise RuntimeError('BENCH_API_KEY_ENV=%s not found in .env' % name)
    if not value:
        raise RuntimeError('empty value for %s in .env' % name)
    return {'Authorization': 'Bearer ' + value}


CALL_TIMEOUT = 4200  # seconds per model call: the full 16384-token budget at 4 tok/s, so a slow thinker is never cut by the harness
PROBE = '''import os, sys, json, urllib.request
req = urllib.request.Request('http://127.0.0.1:8000/v1/chat/completions', sys.stdin.buffer.read(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['VLLM_API_KEY']})
with urllib.request.urlopen(req, timeout=1800) as r: sys.stdout.buffer.write(r.read())'''
STREAM_PROBE = '''import os, sys, json, urllib.request
req = urllib.request.Request('http://127.0.0.1:8000/v1/chat/completions', sys.stdin.buffer.read(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['VLLM_API_KEY']})
with urllib.request.urlopen(req, timeout=1800) as r:
    for line in r:
        sys.stdout.write(line.decode('utf-8', 'replace')); sys.stdout.flush()'''

PROFILES = {
    'frog': dict(channel='exec', served='frognano-4b', sampling=dict(temperature=0.7, top_p=0.8, top_k=20), ctk={'enable_thinking': False}),
    'frog_think': dict(channel='exec', served='frognano-4b', sampling=dict(temperature=0.6, top_p=0.95, top_k=20), ctk={'enable_thinking': True}),
    'mimo': dict(channel='http', served='mimo-test', sampling=dict(temperature=0.6, top_p=0.95, top_k=20), ctk={'enable_thinking': True}),
    'mimo_nothink': dict(channel='http', served='mimo-test', sampling=dict(temperature=0.7, top_p=0.8, top_k=20), ctk={'enable_thinking': False}),
    'bielik': dict(channel='http', served='bielik-test', sampling=dict(temperature=0.3), ctk={'reasoning_effort': 'none'}),
    'bielik_low': dict(channel='http', served='bielik-test', sampling=dict(temperature=0.3), ctk={'reasoning_effort': 'low'}),
    'bielik_high': dict(channel='http', served='bielik-test', sampling=dict(temperature=0.3), ctk={'reasoning_effort': 'high'}),
    # SenseNova: vendor generation_config (temperature 1.0, top_p 0.95); sense06 = Qwen-family thinking preset
    'sense': dict(channel='http', served='sensenova-test', sampling=dict(temperature=1.0, top_p=0.95, top_k=20), ctk={'enable_thinking': True}),
    'sense06': dict(channel='http', served='sensenova-test', sampling=dict(temperature=0.6, top_p=0.95, top_k=20), ctk={'enable_thinking': True}),
    'sense_prod': dict(channel='http', served='sensenova-9b', sampling=dict(temperature=1.0, top_p=0.95, top_k=20), ctk={'enable_thinking': False}),
    # bench v3: the mode the fleet WOULD receive if thinking were ON by default, run at the presets' real
    # max_tokens (2048): measures how many items lose their content to the reasoning budget.
    'sense_fleet': dict(channel='http', served='sensenova-9b', sampling=dict(temperature=1.0, top_p=0.95, top_k=20), ctk={'enable_thinking': True}),
}

# ---------------------------------------------------------------- channels
def call(payload, channel, timeout):
    body = json.dumps(payload, ensure_ascii=False).encode('utf8')
    if channel == 'http':
        req = Request(HTTP_URL, body, {'Content-Type': 'application/json', **auth_headers()})
        with urlopen(req, timeout=timeout) as r:
            return json.load(r)
    proc = subprocess.run(['docker', 'exec', '-i', FROG, 'python3', '-I', '-c', PROBE], input=body,
                          capture_output=True, timeout=timeout + 60)
    if proc.returncode:
        raise RuntimeError('exec channel rc=%d %s' % (proc.returncode, proc.stderr.decode(errors='replace')[-300:]))
    return json.loads(proc.stdout)


class ReadLines:
    def __init__(self, it, proc=None):
        self.it, self.proc = it, proc
    def __iter__(self):
        return self
    def __next__(self):
        raw = next(self.it)
        return raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw
    def close(self):
        if self.proc:
            self.proc.kill()


def stream(payload, channel, timeout):
    """Returns (ttft_s, decode_s, completion_tokens, text)."""
    body = json.dumps(payload, ensure_ascii=False).encode('utf8')
    start = time.monotonic()
    if channel == 'http':
        resp = urlopen(Request(HTTP_URL, body, {'Content-Type': 'application/json', **auth_headers()}), timeout=timeout)
        src = ReadLines(resp)
    else:
        proc = subprocess.Popen(['docker', 'exec', '-i', FROG, 'python3', '-I', '-u', '-c', STREAM_PROBE],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        proc.stdin.write(body)
        proc.stdin.close()
        src = ReadLines(proc.stdout, proc)
    ttft, pieces, usage, finish, rlen = None, [], None, None, 0
    try:
        for line in src:
            if not line.startswith('data: '):
                continue
            data = line[6:].strip()
            if data == '[DONE]':
                break
            try:
                chunk = json.loads(data)
            except ValueError:
                continue
            if chunk.get('usage'):
                usage = chunk['usage']
            for choice in chunk.get('choices') or []:
                delta = choice.get('delta') or {}
                piece = delta.get('content') or ''
                rpiece = delta.get('reasoning_content') or delta.get('reasoning') or ''
                if rpiece and isinstance(rpiece, str):
                    rlen += len(rpiece)
                if piece or rpiece:
                    if ttft is None:  # first token of any kind: a thinking profile emits reasoning before content
                        ttft = time.monotonic() - start
                    if piece:
                        pieces.append(piece)
                if choice.get('finish_reason'):
                    finish = choice['finish_reason']
    finally:
        src.close()
    end = time.monotonic()
    n = usage['completion_tokens'] if usage else len(pieces)
    if n == 0 or ttft is None:
        raise RuntimeError('no stream data (tokens=%d, finish=%s)' % (n, finish))
    return ttft, end - start - ttft, n, ''.join(pieces), finish, rlen


def gpu_sample():
    try:
        proc = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,temperature.gpu,utilization.gpu,power.draw',
                               '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20)
        return [p.strip() for p in proc.stdout.strip().splitlines()]
    except Exception as exc:
        return ['error: %s' % type(exc).__name__]


# ---------------------------------------------------------------- helpers
def low(x):
    return str(x or '').strip().lower()


def to_float(tok):
    tok = re.sub(r'\s+', '', tok)
    if re.fullmatch(r'\d{1,3}(\.\d{3})+', tok):
        tok = tok.replace('.', '')
    return float(tok.replace(',', '.'))


NUM = re.compile(r'-?\d[\d\s ]*(?:[.,]\d+)?')


def numbers(text):
    return [to_float(m.group(0)) for m in NUM.finditer(str(text or ''))]


def has_number(text, value, tol=0.011):
    return any(abs(v - value) <= tol for v in numbers(text))


def last_number_is(text, value, tol=0.011):
    vals = numbers(text)
    return bool(vals) and abs(vals[-1] - value) <= tol


def sentences(text):
    return len(re.findall(r'[.!?…]+', str(text or '').strip()))


def words(text):
    return re.findall(r"[\wÀ-ɏ’'-]+", str(text or ''))


def json_object(text):
    t = str(text or '').strip()
    m = re.search(r'```(?:json)?\s*(.*?)```', t, re.S)
    if m:
        t = m.group(1).strip()
    try:
        obj = json.loads(t)
    except ValueError:
        m = re.search(r'\{.*\}', t, re.S)
        try:
            obj = json.loads(m.group(0)) if m else None
        except ValueError:
            obj = None
    return obj if isinstance(obj, dict) else {}


def flat(text):
    return re.sub(r'\s+', '', str(text or '')).lower()


# ---------------------------------------------------------------- code section
def code_item(cid, name, doc, tests, ref, show=2):
    lines = tests.strip('\n').split('\n')
    return dict(id=cid, name=name, doc=doc, tests=tests.strip(), ref=ref.strip(), examples='\n'.join(lines[:show]))


CODE_SRC = [
    ('c01', 'add', "Renvoie la somme de a et b.", r'''
add(2, 3) == 5
add(-1, 1) == 0
add(0, 0) == 0
add(2.5, 0.5) == 3.0
''', '''
def add(a, b):
    return a + b
'''),
    ('c02', 'is_palindrome', "Renvoie True si la chaîne s est un palindrome, en ignorant la casse et tous les caractères qui ne sont ni des lettres ni des chiffres.", r'''
is_palindrome("A man, a plan, a canal: Panama") == True
is_palindrome("Paris") == False
is_palindrome("") == True
is_palindrome("No 'x' in Nixon") == True
''', '''
def is_palindrome(s):
    t = [c.lower() for c in s if c.isalnum()]
    return t == t[::-1]
'''),
    ('c03', 'fizzbuzz', "Renvoie la liste des chaînes de caractères pour les entiers de 1 à n inclus : 'Fizz' pour les multiples de 3, 'Buzz' pour les multiples de 5, 'FizzBuzz' pour les multiples de 15, sinon le nombre.", r'''
fizzbuzz(5) == ["1", "2", "Fizz", "4", "Buzz"]
fizzbuzz(15)[14] == "FizzBuzz"
fizzbuzz(15)[8] == "Fizz"
fizzbuzz(3) == ["1", "2", "Fizz"]
fizzbuzz(0) == []
''', '''
def fizzbuzz(n):
    out = []
    for i in range(1, n + 1):
        if i % 15 == 0: out.append("FizzBuzz")
        elif i % 3 == 0: out.append("Fizz")
        elif i % 5 == 0: out.append("Buzz")
        else: out.append(str(i))
    return out
'''),
    ('c04', 'second_largest', "Renvoie la deuxième plus grande valeur distincte de la liste nums, ou None s'il y a moins de deux valeurs distinctes.", r'''
second_largest([4, 1, 9, 9, 3]) == 4
second_largest([7, 7]) is None
second_largest([1, 2]) == 1
second_largest([]) is None
second_largest([-5, -1, -3]) == -3
''', '''
def second_largest(nums):
    u = sorted(set(nums))
    return u[-2] if len(u) >= 2 else None
'''),
    ('c05', 'count_vowels', "Renvoie le nombre de voyelles (a, e, i, o, u, y, avec ou sans accent, majuscules comprises) dans la chaîne s.", r'''
count_vowels("Bonjour") == 3
count_vowels("Été à Pékin") == 5
count_vowels("xyz") == 1
count_vowels("") == 0
count_vowels("AOÛT") == 3
''', '''
def count_vowels(s):
    v = "aeiouyàâäéèêëîïôöùûüÿ"
    return sum(1 for c in s.lower() if c in v)
'''),
    ('c06', 'reverse_words', "Renvoie la phrase avec l'ordre des mots inversé ; les mots eux-mêmes ne changent pas et les espaces multiples sont réduits à un seul espace.", r'''
reverse_words("le chat dort") == "dort chat le"
reverse_words("un") == "un"
reverse_words("  a   b  ") == "b a"
reverse_words("") == ""
''', '''
def reverse_words(sentence):
    return " ".join(sentence.split()[::-1])
'''),
    ('c07', 'merge_sorted', "Fusionne deux listes triées par ordre croissant a et b en une seule liste triée par ordre croissant.", r'''
merge_sorted([1, 5], [2, 3, 8]) == [1, 2, 3, 5, 8]
merge_sorted([], [1]) == [1]
merge_sorted([2], []) == [2]
merge_sorted([1, 2, 2], [2, 3]) == [1, 2, 2, 2, 3]
merge_sorted([], []) == []
''', '''
def merge_sorted(a, b):
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i]); i += 1
        else:
            out.append(b[j]); j += 1
    return out + a[i:] + b[j:]
'''),
    ('c08', 'roman_to_int', "Convertit un nombre romain valide (chaîne, par exemple 'MCMXCIV') en entier.", r'''
roman_to_int("IX") == 9
roman_to_int("MCMXCIV") == 1994
roman_to_int("III") == 3
roman_to_int("LVIII") == 58
roman_to_int("MMXXIV") == 2024
roman_to_int("DCCCXC") == 890
''', '''
def roman_to_int(s):
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    for i, c in enumerate(s):
        if i + 1 < len(s) and v[c] < v[s[i + 1]]:
            total -= v[c]
        else:
            total += v[c]
    return total
'''),
    ('c09', 'int_to_roman', "Convertit un entier n (1 <= n <= 3999) en nombre romain (chaîne, notation standard avec paires soustractives).", r'''
int_to_roman(9) == "IX"
int_to_roman(1994) == "MCMXCIV"
int_to_roman(4) == "IV"
int_to_roman(58) == "LVIII"
int_to_roman(2024) == "MMXXIV"
int_to_roman(3999) == "MMMCMXCIX"
''', '''
def int_to_roman(n):
    table = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = []
    for value, symbol in table:
        while n >= value:
            out.append(symbol); n -= value
    return "".join(out)
'''),
    ('c10', 'fib', "Renvoie le n-ième nombre de Fibonacci avec fib(0) == 0 et fib(1) == 1 (itératif, efficace pour n jusqu'à 300).", r'''
fib(0) == 0
fib(1) == 1
fib(10) == 55
fib(50) == 12586269025
len(str(fib(300))) == 63
''', '''
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
'''),
    ('c11', 'two_sum', "Renvoie le couple d'indices (i, j), i < j, du premier couple trouvé en parcourant i puis j dans l'ordre croissant tel que nums[i] + nums[j] == target ; renvoie None s'il n'existe pas.", r'''
two_sum([2, 7, 11, 15], 9) == (0, 1)
two_sum([3, 2, 4], 6) == (1, 2)
two_sum([3, 3], 6) == (0, 1)
two_sum([1, 2, 3], 100) is None
two_sum([1, 2, 3], 5) == (1, 2)
''', '''
def two_sum(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return (i, j)
    return None
'''),
    ('c12', 'valid_parentheses', "Renvoie True si les parenthèses, crochets et accolades de s sont correctement appariés et imbriqués, sinon False.", r'''
valid_parentheses("([{}])") == True
valid_parentheses("(]") == False
valid_parentheses("") == True
valid_parentheses("()[]{}") == True
valid_parentheses("((]") == False
valid_parentheses("]") == False
''', '''
def valid_parentheses(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in s:
        if c in "([{":
            stack.append(c)
        elif not stack or stack.pop() != pairs[c]:
            return False
    return not stack
'''),
    ('c13', 'caesar_cipher', "Chiffre text avec un décalage de shift lettres (positif ou négatif, modulo 26) ; les majuscules restent majuscules et les caractères non alphabétiques sont inchangés.", r'''
caesar_cipher("Abc xyz", 3) == "Def abc"
caesar_cipher("Def", -3) == "Abc"
caesar_cipher("aZ", 29) == "dC"
caesar_cipher("Hello, World!", 13) == "Uryyb, Jbeyq!"
caesar_cipher("abc", 0) == "abc"
''', '''
def caesar_cipher(text, shift):
    out = []
    for c in text:
        if "a" <= c <= "z":
            out.append(chr((ord(c) - 97 + shift) % 26 + 97))
        elif "A" <= c <= "Z":
            out.append(chr((ord(c) - 65 + shift) % 26 + 65))
        else:
            out.append(c)
    return "".join(out)
'''),
    ('c14', 'word_frequency', "Renvoie un dictionnaire associant chaque mot de text (en minuscules, sans ponctuation) à son nombre d'occurrences.", r'''
word_frequency("Bonjour le monde, bonjour LE monde !") == {"bonjour": 2, "le": 2, "monde": 2}
word_frequency("") == {}
word_frequency("un deux un") == {"un": 2, "deux": 1}
word_frequency("Chat, chien ; chat.") == {"chat": 2, "chien": 1}
''', r'''
import re
def word_frequency(text):
    freq = {}
    for w in re.findall(r"\w+", text.lower()):
        freq[w] = freq.get(w, 0) + 1
    return freq
'''),
    ('c15', 'flatten', "Aplatit une liste arbitrairement imbriquée (de listes) en une liste à un seul niveau, en conservant l'ordre.", r'''
flatten([1, [2, [3, 4], 5], [], 6]) == [1, 2, 3, 4, 5, 6]
flatten([]) == []
flatten([[], [[[]]], 1]) == [1]
flatten([[[[42]]]]) == [42]
''', '''
def flatten(nested):
    out = []
    for x in nested:
        if isinstance(x, list):
            out.extend(flatten(x))
        else:
            out.append(x)
    return out
'''),
    ('c16', 'transpose', "Renvoie la transposée d'une matrice (liste de listes non vide, lignes de même longueur).", r'''
transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]
transpose([[1]]) == [[1]]
transpose([[1], [2], [3]]) == [[1, 2, 3]]
transpose([[1, 2], [3, 4], [5, 6]]) == [[1, 3, 5], [2, 4, 6]]
''', '''
def transpose(matrix):
    return [list(row) for row in zip(*matrix)]
'''),
    ('c17', 'binary_search', "Renvoie l'indice de la première occurrence de target dans sorted_list (triée par ordre croissant), ou -1 si absent. La recherche doit être dichotomique.", r'''
binary_search([1, 3, 5, 7, 9, 11], 7) == 3
binary_search([1, 3, 5, 7, 9, 11], 4) == -1
binary_search([2, 2, 2, 3], 2) == 0
binary_search([], 1) == -1
binary_search(list(range(0, 200, 2)), 198) == 99
binary_search(list(range(0, 200, 2)), 199) == -1
''', '''
def binary_search(sorted_list, target):
    lo, hi = 0, len(sorted_list)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_list[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    if lo < len(sorted_list) and sorted_list[lo] == target:
        return lo
    return -1
'''),
    ('c18', 'lcs', "Renvoie la longueur de la plus longue sous-suite commune aux chaînes a et b.", r'''
lcs("abcde", "ace") == 3
lcs("abc", "def") == 0
lcs("abc", "abc") == 3
lcs("", "x") == 0
lcs("banane", "ananas") == 4
''', '''
def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b):
            cur.append(prev[j] + 1 if ca == cb else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]
'''),
    ('c19', 'duration_seconds', "Renvoie la durée totale en secondes d'une durée au format ISO 8601 simplifié, par exemple 'PT1H30M' (P : jours ; T : début de la partie temps ; H heures, M minutes, S secondes ; chaque partie est facultative).", r'''
duration_seconds("PT1H30M") == 5400
duration_seconds("PT45S") == 45
duration_seconds("P2DT3H") == 183600
duration_seconds("PT2M10S") == 130
duration_seconds("PT0S") == 0
duration_seconds("P1D") == 86400
''', r'''
import re
def duration_seconds(s):
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", s)
    d, h, mi, sec = (int(g or 0) for g in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + sec
'''),
    ('c20', 'group_anagrams', "Regroupe les anagrammes d'une liste de mots en sous-listes ; chaque sous-liste est triée par ordre alphabétique et les sous-listes sont triées par leur premier mot.", r'''
group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]) == [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]
group_anagrams([]) == []
group_anagrams(["a"]) == [["a"]]
group_anagrams(["ab", "ba", "cd", "dc", "ef"]) == [["ab", "ba"], ["cd", "dc"], ["ef"]]
''', '''
def group_anagrams(words):
    groups = {}
    for w in words:
        groups.setdefault("".join(sorted(w)), []).append(w)
    return sorted((sorted(g) for g in groups.values()), key=lambda g: g[0])
'''),
    ('c21', 'csv_parse', "Analyse un texte CSV (séparateur virgule, guillemets doubles pour les champs contenant des virgules, une ligne d'en-tête) et renvoie la liste des lignes, chaque ligne étant la liste de ses champs. La bibliothèque standard est autorisée.", r'''
csv_parse('a,b,c\n1,"x,y",2\n') == [["a", "b", "c"], ["1", "x,y", "2"]]
csv_parse("x\n") == [["x"]]
csv_parse('nom,ville\nDupont,"Paris, France"\n') == [["nom", "ville"], ["Dupont", "Paris, France"]]
''', '''
import csv, io
def csv_parse(text):
    return [row for row in csv.reader(io.StringIO(text))]
'''),
    ('c22', 'is_valid_date', "Renvoie True si s est une date de calendrier valide au format exact 'AAAA-MM-JJ' (année sur 4 chiffres, mois et jour sur 2 chiffres), sinon False.", r'''
is_valid_date("2024-02-29") == True
is_valid_date("2023-02-29") == False
is_valid_date("2024-13-01") == False
is_valid_date("2024-4-01") == False
is_valid_date("2024-04-31") == False
is_valid_date("2024-12-31") == True
is_valid_date("2000-02-29") == True
is_valid_date("1900-02-29") == False
''', r'''
import re, datetime
def is_valid_date(s):
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if not m:
        return False
    try:
        datetime.date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return False
    return True
'''),
    ('c23', 'slugify', "Transforme text en slug : minuscules, lettres accentuées remplacées par leur équivalent ASCII sans accent, chaque suite de caractères non alphanumériques remplacée par un tiret, sans tiret au début ni à la fin.", r'''
slugify("Été à Paris : 2026 !") == "ete-a-paris-2026"
slugify("  Déjà vu, non ? ") == "deja-vu-non"
slugify("Bonjour") == "bonjour"
slugify("ÀBç") == "abc"
slugify("!!!") == ""
''', '''
import re, unicodedata
def slugify(text):
    t = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")
'''),
    ('c24', 'running_average', "Renvoie la liste des moyennes mobiles de values sur une fenêtre de window valeurs consécutives (liste vide si window est supérieur à la longueur de values).", r'''
running_average([1, 2, 3, 4, 5], 3) == [2.0, 3.0, 4.0]
running_average([1, 2], 3) == []
abs(running_average([1, 2], 2)[0] - 1.5) < 1e-9
running_average([10], 1) == [10.0]
len(running_average(list(range(10)), 4)) == 7
''', '''
def running_average(values, window):
    return [sum(values[i:i + window]) / window for i in range(len(values) - window + 1)]
'''),
    ('c25', 'count_nested', "Renvoie le nombre total d'entiers (type int, bool exclu) contenus dans x, qui peut être un entier, une liste ou un dictionnaire, imbriqués à une profondeur quelconque (pour un dictionnaire, compter les valeurs, pas les clés).", r'''
count_nested([1, {"a": 2, "b": [3, {"c": 4}]}, [[5]]]) == 5
count_nested([]) == 0
count_nested(7) == 1
count_nested({"a": {"b": []}, "c": 1}) == 1
count_nested([1.5, "2", True]) == 0
count_nested([[[[0]]]]) == 1
''', '''
def count_nested(x):
    if isinstance(x, bool):
        return 0
    if isinstance(x, int):
        return 1
    if isinstance(x, dict):
        return sum(count_nested(v) for v in x.values())
    if isinstance(x, list):
        return sum(count_nested(v) for v in x)
    return 0
'''),
    ('c26', 'min_meeting_rooms', "Renvoie le nombre minimal de salles nécessaires pour accueillir toutes les réunions de intervals (liste de couples (début, fin), fin exclue).", r'''
min_meeting_rooms([(0, 30), (5, 10), (15, 20)]) == 2
min_meeting_rooms([(0, 10), (10, 20), (20, 30)]) == 1
min_meeting_rooms([(0, 100), (5, 15), (10, 25), (20, 35)]) == 3
min_meeting_rooms([]) == 0
min_meeting_rooms([(1, 5), (2, 6), (3, 7), (4, 8)]) == 4
''', '''
def min_meeting_rooms(intervals):
    starts = sorted(s for s, _ in intervals)
    ends = sorted(e for _, e in intervals)
    rooms = best = j = 0
    for s in starts:
        while ends[j] <= s:
            j += 1
        rooms += 1
        best = max(best, rooms - j)
    return best
'''),
    ('c27', 'evaluate_rpn', "Évalue une expression en notation polonaise inverse (liste de chaînes : nombres ou opérateurs '+', '-', '*', '/'). Renvoie un nombre (entier si le résultat est entier).", r'''
evaluate_rpn(["2", "1", "+", "3", "*"]) == 9
evaluate_rpn(["5", "1", "2", "+", "4", "*", "+", "3", "-"]) == 14
evaluate_rpn(["21"]) == 21
evaluate_rpn(["10", "4", "-"]) == 6
evaluate_rpn(["3", "4", "*", "2", "*"]) == 24
evaluate_rpn(["8", "2", "/"]) == 4
''', '''
def evaluate_rpn(tokens):
    st = []
    for t in tokens:
        if t in "+-*/":
            b, a = st.pop(), st.pop()
            r = {"+": a + b, "-": a - b, "*": a * b, "/": a / b}[t]
            st.append(int(r) if isinstance(r, float) and r.is_integer() else r)
        else:
            st.append(int(t) if "." not in t else float(t))
    return st[-1]
'''),
    ('c28', 'dedupe_keep_order', "Renvoie une nouvelle liste sans doublons, en conservant l'ordre de première apparition.", r'''
dedupe_keep_order([3, 1, 3, 2, 1]) == [3, 1, 2]
dedupe_keep_order(["a", "b", "a"]) == ["a", "b"]
dedupe_keep_order([]) == []
dedupe_keep_order([1, 1, 1]) == [1]
dedupe_keep_order(["x", "X"]) == ["x", "X"]
''', '''
def dedupe_keep_order(items):
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x); out.append(x)
    return out
'''),
    ('c29', 'title_case', "Renvoie s avec la première lettre de chaque mot en majuscule, sauf les petits mots suivants quand ils ne sont pas en première position : le, la, les, de, du, des, et, à, en, au.", r'''
title_case("le petit prince et la rose") == "Le Petit Prince et la Rose"
title_case("guerre et paix") == "Guerre et Paix"
title_case("à la maison") == "À la Maison"
title_case("le") == "Le"
title_case("un conte de deux villes") == "Un Conte de Deux Villes"
''', '''
def title_case(s):
    small = {"le", "la", "les", "de", "du", "des", "et", "à", "en", "au"}
    out = []
    for i, w in enumerate(s.split()):
        out.append(w.capitalize() if i == 0 or w.lower() not in small else w)
    return " ".join(out)
'''),
    ('c30', 'diff_minutes', "Renvoie la durée signée, en minutes, entre t1 et t2 sur l'horloge 24 h : positive si t2 est après t1 dans l'ordre chronologique le plus court, sinon négative (23:50 -> 00:10 vaut 20 ; 12:00 -> 08:00 vaut -240). t1 et t2 sont des chaînes 'HH:MM'.", r'''
diff_minutes("09:30", "11:15") == 105
diff_minutes("23:50", "00:10") == 20
diff_minutes("12:00", "08:00") == -240
diff_minutes("10:00", "10:00") == 0
diff_minutes("08:45", "17:30") == 525
''', '''
def diff_minutes(t1, t2):
    def m(t):
        h, mi = t.split(":")
        return int(h) * 60 + int(mi)
    d = m(t2) - m(t1)
    if d > 720:
        d -= 1440
    elif d < -720:
        d += 1440
    return d
'''),
]
CODE = [code_item(*row) for row in CODE_SRC]
CAP = '''import sys
class _Cap:
    def __init__(self, stream, n): self.stream, self.n = stream, n
    def write(self, s):
        self.n -= len(s)
        if self.n < 0: raise RuntimeError("output limit exceeded")
        return self.stream.write(s)
    def flush(self): return self.stream.flush()
sys.stdout = _Cap(sys.stdout, 200000)
sys.stderr = _Cap(sys.stderr, 200000)
'''


def extract_code(text, name):
    blocks = re.findall(r'```(?:python|py)?[ \t]*\r?\n(.*?)```', str(text or ''), re.S)
    want = [b for b in blocks if re.search(r'def\s+%s\s*\(' % re.escape(name), b)]
    if want:
        return want[0]
    if blocks:
        return blocks[0]
    return str(text or '').replace('```', '')


def run_tests(code, tests):
    # each test line is a bare expression: turn it into a real assertion so False/None cannot slip through
    guarded = '\n'.join('assert (%s), %r' % (line.strip(), 'failed: ' + line.strip()) for line in tests.split('\n') if line.strip())
    script = CAP + '\n' + code + '\n' + guarded + "\nprint('ALL_TESTS_PASS')\n"
    try:
        proc = subprocess.run([sys.executable, '-I', '-c', script], capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=25)
    except subprocess.TimeoutExpired:
        return False, 'timeout'
    if proc.returncode == 0 and 'ALL_TESTS_PASS' in proc.stdout:
        return True, 'tests pass'
    err = (proc.stderr or proc.stdout).strip().splitlines()
    return False, (err[-1][:200] if err else 'rc=%s' % proc.returncode)


# ---------------------------------------------------------------- tools section
def fn(name, desc, props, req):
    return {'type': 'function', 'function': {'name': name, 'description': desc,
            'parameters': {'type': 'object', 'properties': props, 'required': req}}}


S = {'type': 'string'}
WEATHER = fn('get_weather', "Donne la météo actuelle d'une ville.", {'city': S}, ['city'])
CALC = fn('calculator', "Évalue une expression arithmétique (chiffres et opérateurs + - * / et parenthèses).", {'expression': S}, ['expression'])
LOOKUP = fn('lookup', "Récupère une valeur enregistrée à partir d'une clé.", {'key': S}, ['key'])
STOCK = fn('get_stock_price', "Donne le dernier prix connu en euros d'un produit.", {'product': S}, ['product'])
ORDERS = fn('search_orders', "Cherche les commandes d'un client à partir de son identifiant.", {'customer_id': S}, ['customer_id'])
TOOLS = {'weather': WEATHER, 'calc': CALC, 'lookup': LOOKUP, 'stock': STOCK, 'orders': ORDERS}
WEATHER_DATA = {'paris': 'ensoleillé, 17 °C', 'lyon': 'pluie, 12 °C', 'lille': 'nuageux, 9 °C',
                'marseille': 'pluie, 14 °C', 'nantes': 'nuageux, 8 °C', 'rennes': 'ensoleillé, 11 °C',
                'nice': 'ensoleillé, 20 °C', 'toulon': 'nuageux, 18 °C'}
PRICES = {'chaise': 40.0, 'table': 120.0, 'bureau': 200.0}
VALUES = {'alpha': 12, 'beta': 30, 'gamma': 36}
ORDER_LIST = [{'id': 'C-1042', 'amount_eur': 99.90}, {'id': 'C-1043', 'amount_eur': 60.00}, {'id': 'C-1077', 'amount_eur': 90.00}]


def simulate(name, args):
    if name == 'get_weather':
        return WEATHER_DATA.get(low(args.get('city'))) or {'error': 'ville inconnue'}
    if name == 'get_stock_price':
        p = PRICES.get(low(args.get('product')))
        return {'product': args.get('product'), 'price_eur': p} if p is not None else {'error': 'produit inconnu'}
    if name == 'lookup':
        return {'value': VALUES[low(args.get('key'))]} if low(args.get('key')) in VALUES else {'error': 'clé introuvable'}
    if name == 'search_orders':
        return {'orders': ORDER_LIST} if re.sub(r'\D', '', str(args.get('customer_id', ''))) == '4821' else {'orders': []}
    if name == 'calculator':
        e = str(args.get('expression', '')).replace('×', '*').replace('x', '*').replace('÷', '/').replace(',', '.')
        if not re.fullmatch(r'[\d\s\.\+\-\*/\(\)]+', e) or not e.strip():
            return {'error': 'expression invalide'}
        try:
            return {'result': eval(e, {'__builtins__': {}}, {})}
        except ZeroDivisionError:
            return {'error': 'division par zéro'}
    return {'error': 'outil inconnu : %s' % name}


def norm_calls(message):
    out = []
    for c in message.get('tool_calls') or []:
        f = c.get('function') or {}
        try:
            args = json.loads(f.get('arguments') or '{}')
        except ValueError:
            args = {'__unparsed__': f.get('arguments')}
        out.append((f.get('name'), args if isinstance(args, dict) else {'__positional__': args}))
    return out


def called(calls, name, **match):
    """True if a call to `name` was made whose args satisfy all match regexes (key -> regex on str(value))."""
    for n, a in calls:
        if n != name:
            continue
        if all(re.search(p, str(a.get(k, '')), re.I) for k, p in match.items()):
            return True
    return False


def order_ok(calls, seq):
    """seq = [(tool, arg_key, regex)] ; every call must exist and appear in this order."""
    pos = [next((i for i, (n, a) in enumerate(calls)
                 if n == name and re.search(pattern, str(a.get(key, '')), re.I)), None) for name, key, pattern in seq]
    return all(p is not None for p in pos) and pos == sorted(pos)


MISSING_KEY = r"introuvable|existe pas|pas trouv|n'existe|not found|aucune valeur|inexistante|pas de valeur|non trouv|unavailable|does not exist|unknoun|unknown"


TOOLS_ITEMS = [
    dict(id='t01', t=['weather'], q="Quelle est la météo à Paris ?",
         check=lambda c, x: (called(c, 'get_weather', city=r'^paris$') and has_number(x, 17), 'get_weather paris + 17')),
    dict(id='t02', t=['weather'], q="Donne-moi la météo pour Lyon et pour Lille.",
         check=lambda c, x: (called(c, 'get_weather', city=r'^lyon$') and called(c, 'get_weather', city=r'^lille$')
                             and has_number(x, 12) and has_number(x, 9), 'both cities + 12 and 9')),
    dict(id='t03', t=['calc'], q="Calcule 17 × 23 avec la calculatrice et donne le résultat.",
         check=lambda c, x: (called(c, 'calculator', expression=r'17') and called(c, 'calculator', expression=r'23')
                             and any(n == 'calculator' and re.search(r'[*x×]', str(a.get('expression', ''))) for n, a in c)
                             and has_number(x, 391), 'calc + 391')),
    dict(id='t04', t=['weather'], q="Quelle est la capitale du Japon ?",
         check=lambda c, x: (not c and 'tokyo' in low(x), 'no tool + tokyo')),
    dict(id='t05', t=['weather'], q="Le capteur indique qu'il fait 21 °C à Toulouse. Quelle température fait-il à Toulouse ?",
         check=lambda c, x: (not c and has_number(x, 21), 'no tool + 21')),
    dict(id='t06', t=['stock', 'calc'], q="Ajoute 25 % au prix du produit « chaise » et donne le prix final en euros.",
         check=lambda c, x: (called(c, 'get_stock_price', product=r'chaise') and called(c, 'calculator')
                             and has_number(x, 50), 'price + calc + 50')),
    dict(id='t07', t=['lookup'], q="Utilise lookup pour récupérer la valeur de la clé « alpha », puis celle de la clé « beta », puis donne la somme des deux valeurs.",
         check=lambda c, x: (called(c, 'lookup', key=r'^alpha$') and called(c, 'lookup', key=r'^beta$') and has_number(x, 42), 'alpha + beta + 42')),
    dict(id='t08', t=['stock'], q="Trouve le prix de la « table » et celui de la « chaise », puis calcule le total et applique une remise de 10 %. Donne le prix final en euros.",
         check=lambda c, x: (called(c, 'get_stock_price', product=r'^table$') and called(c, 'get_stock_price', product=r'^chaise$')
                             and has_number(x, 144), 'table + chaise + 144')),
    dict(id='t09', t=['weather'], q="Donne la météo de Marseille ; s'il pleut, donne aussi la météo de Nice, sinon celle de Toulon.",
         check=lambda c, x: (order_ok(c, [('get_weather', 'city', 'marseille'), ('get_weather', 'city', 'nice')])
                             and not called(c, 'get_weather', city=r'^toulon$') and has_number(x, 14) and has_number(x, 20), 'marseille then nice, no toulon, + 14 and 20')),
    dict(id='t10', t=['lookup', 'calc'], q="Récupère la valeur de la clé « gamma » et divise-la par 4 avec la calculatrice.",
         check=lambda c, x: (called(c, 'lookup', key=r'^gamma$') and order_ok(c, [('lookup', 'key', r'^\s*gamma\s*$'), ('calculator', 'expression', r'36')])
                             and called(c, 'calculator', expression=r'36\s*/\s*4') and has_number(x, 9), 'gamma then 36/4 + 9')),
    dict(id='t11', t=['stock'], q="Quel prix obtient-on pour un « bureau » après 20 % de remise ? Réponds en euros.",
         check=lambda c, x: (called(c, 'get_stock_price', product=r'^bureau$') and has_number(x, 160), 'bureau + 160')),
    dict(id='t12', t=['weather', 'calc'], q="Donne la météo de Nantes et de Rennes, puis calcule avec la calculatrice la somme des deux températures.",
         check=lambda c, x: (called(c, 'get_weather', city=r'^nantes$') and called(c, 'get_weather', city=r'^rennes$')
                             and any(n == 'calculator' and '8' in str(a.get('expression', '')) and '11' in str(a.get('expression', ''))
                                     and '+' in str(a.get('expression', '')) for n, a in c) and has_number(x, 19), '2 weather + 8+11 + 19')),
    dict(id='t13', t=['lookup'], q="Récupère la valeur de la clé « inconnue » et dis-moi ce qu'elle vaut.",
         check=lambda c, x: (called(c, 'lookup', key=r'inconnue') and len(c) <= 2
                             and re.search(MISSING_KEY, low(x)) is not None,
                             'lookup + reports missing')),
    dict(id='t14', t=['calc'], q="Avec la calculatrice, calcule (12 + 8) × 3, puis soustrais 5 au résultat.",
         check=lambda c, x: (called(c, 'calculator') and has_number(x, 55), 'calc + 55')),
    dict(id='t15', t=['orders'], q="Le client 4821 demande ses commandes. Utilise search_orders, puis indique-lui le nombre de ses commandes et le montant total en euros.",
         check=lambda c, x: (called(c, 'orders', customer_id=r'^\D*4821\D*$') if False else
                             called(c, 'search_orders', customer_id=r'^\D*4821\D*$') and has_number(x, 3) and has_number(x, 249.9),
                             'orders 4821 + 3 + 249.90')),
]

# ---------------------------------------------------------------- french section
SUMMARY_TEXT = ("Le comité de pilotage s'est réuni le 14 mars pour examiner l'avancement du projet de migration. "
                "Trois lots sont terminés, deux accusent un retard de trois semaines faute de disponibilité des fournisseurs, "
                "et le budget reste conforme aux prévisions. Une nouvelle réunion est fixée au 2 avril pour décider des mesures correctives.")


def f14_ok(x):
    labels = []
    for m in NUM.finditer(str(x or '')):
        try:
            v = to_float(m.group(0))
        except ValueError:
            continue
        for i, exp in enumerate([0.75, 0.9, 1.2, 1.4, 1.5]):
            if abs(v - exp) < 0.011 and (not labels or labels[-1] != i):
                labels.append(i)
    return labels == [0, 1, 2, 3, 4]


def f05_ok(x):
    obj = json_object(x)
    keys = {re.sub(r'[^a-z]', '', k.lower()) for k in obj}
    if not {'ville', 'pays', 'populationmillions'} <= keys:
        return False
    vals = ' '.join(str(v) for v in obj.values()).lower()
    return 'tokyo' in vals and ('japon' in vals or 'japan' in vals) and any(9 <= v <= 42 for v in numbers(' '.join(
        str(obj[k]) for k in obj if 'popul' in k.lower())))


FR_ITEMS = [
    dict(id='f01', q="Réponds en une seule phrase, en français : quelle est la capitale de l'Australie ?",
         check=lambda x: (sentences(x) == 1 and 'canberra' in low(x), '1 sentence + canberra')),
    dict(id='f02', q="Écris exactement trois puces sur les avantages du vélo, chacune commençant par « - ». Aucun autre texte.",
         check=lambda x: ((lambda L: len(L) == 3 and all(l.startswith('-') for l in L))([l.strip() for l in str(x or '').splitlines() if l.strip()]), 'exactly 3 bullets')),
    dict(id='f03', q="Traduis en français : The quick brown fox jumps over the lazy dog.",
         check=lambda x: ('renard' in low(x) and 'chien' in low(x) and 'fox' not in low(x) and 'dog' not in low(x), 'translation')),
    dict(id='f04', q="Réécris cette phrase sans faute : « les enfants jouer dehors malgrer la pluie ».",
         check=lambda x: ('jouent' in low(x) and 'malgré' in low(x), 'correction')),
    dict(id='f05', q="Donne uniquement un objet JSON valide, sans texte autour, avec les clés « ville », « pays » et « population_millions » pour la capitale du Japon.",
         check=lambda x: (f05_ok(x), 'json 3 keys + tokyo')),
    dict(id='f06', q="Réponds en exactement cinq mots : que penses-tu de la pluie ?",
         check=lambda x: (len(words(x)) == 5, 'exactly 5 words: %d' % len(words(x)))),
    dict(id='f07', q="Résume ce texte en une seule phrase de 25 mots maximum, en français :\n\n" + SUMMARY_TEXT,
         check=lambda x: (sentences(x) <= 2 and 5 <= len(words(x)) <= 25 and re.search(r'retard|migration|comit|projet', low(x)) is not None, 'summary <=25 words')),
    dict(id='f08', q="Corrige et réécris : « nous avons aller au marché hier soir avant qu'il pleuvoir ».",
         check=lambda x: (('sommes allés' in low(x) or 'sommes allées' in low(x)) and ("qu'il ne pleuve" in low(x) or "qu'il pleuve" in low(x)), 'grammar')),
    dict(id='f09', q="Conjugue le verbe « aller » au futur simple, à toutes les personnes, une ligne par personne (je, tu, il/elle, nous, vous, ils/elles).",
         check=lambda x: (all(re.search(r'\b%s\b' % f, low(x)) for f in ['irai', 'iras', 'ira', 'irons', 'irez', 'iront']), 'future tense')),
    dict(id='f10', q="Quel est le féminin de « acteur », « chat » et « directeur » ? Réponds sur trois lignes « masculin → féminin ».",
         check=lambda x: (all(w in low(x) for w in ['actrice', 'chatte', 'directrice']), 'feminine')),
    dict(id='f11', q="Combien y a-t-il de voyelles (a, e, i, o, u, y, accentuées ou non) dans le mot « anticonstitutionnellement » ? Réponds uniquement par le nombre.",
         check=lambda x: (last_number_is(x, 10), 'vowels = 10')),
    dict(id='f12', q="Transforme en voix passive : « Le chat a mangé la souris. » Réponds uniquement par la phrase.",
         check=lambda x: ('a été mangée' in low(x) and 'par le chat' in low(x), 'passive')),
    dict(id='f13', q="Réponds en français, en exactement deux phrases : pourquoi le ciel est-il bleu ?",
         check=lambda x: (2 <= sentences(x) <= 3 and 'bleu' in low(x) and not re.search(r'\b(the|because|sky|light)\b', low(x)), '2 sentences FR')),
    dict(id='f14', q="Range du plus petit au plus grand, en une ligne, dans l'ordre, séparés par des virgules (nombres décimaux) : 0,75 ; 3/4 de 2 ; 1,2 ; 7/5 ; 0,9.",
         check=lambda x: (f14_ok(x), 'sorted decimals')),
    dict(id='f15', q="Le groupe visé est composé exclusivement de femmes. Complète et accorde correctement : « Il faut rendre la monnaie à ces ___, car ce sont de fidèles ___. » (client)",
         check=lambda x: (low(x).count('clientes') >= 2, 'clientes')),
]

# ---------------------------------------------------------------- qa section
def q17_ok(x):
    """v2 (03/12): a correct fraction written in LaTeX (\\dfrac{1}{6}, \\frac{6}{36}, {1 \\over 6}) used to be rejected
    because the v1 oracle only looked for the literal '1/6' or a 16.67 percentage."""
    t = re.sub(r'\\(?:d|t)?frac\s*\{\s*(\d+)\s*\}\s*\{\s*(\d+)\s*\}', r'\1/\2', str(x or ''))
    t = re.sub(r'\{\s*(\d+)\s*\\over\s*(\d+)\s*\}', r'\1/\2', t)
    if re.search(r'\b1\s*/\s*6\b', t) or re.search(r'\b6\s*/\s*36\b', t):
        return True
    return any(abs(v - 16.67) < 0.3 for v in numbers(t))


QA_ITEMS = [
    ('q01', "Combien font 17 × 23 ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 391)),
    ('q02', "Un train part à 14h37 et roule 2h48. À quelle heure arrive-t-il ? Réponds uniquement par l'heure au format HHhMM.",
     lambda x: re.search(r'17\s*h\s*25', low(x)) is not None or re.search(r'\b17:25\b', x or '') is not None),
    ('q03', "Quelle est la capitale du Canada ?", lambda x: 'ottawa' in low(x)),
    ('q04', "Qui a écrit « L'Étranger » ? Réponds uniquement par le nom de famille.", lambda x: 'camus' in low(x)),
    ('q05', "Combien de côtés a un pentagone ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 5)),
    ('q06', "Tous les blorks sont des ruds. Aucun rud n'est un ploum. Un blork peut-il être un ploum ? Réponds uniquement par oui ou non.",
     lambda x: re.match(r'\s*non\b', low(x)) is not None),
    ('q07', "Pierre a 3 frères et 2 sœurs. Combien de sœurs a la sœur de Pierre ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 1)),
    ('q08', "Quel est le prochain nombre de la suite 2, 6, 18, 54 ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 162)),
    ('q09', "Combien y a-t-il de minutes dans 3,5 heures ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 210)),
    ('q10', "Traduis « library » en espagnol. Réponds uniquement par le mot.", lambda x: 'biblioteca' in low(x)),
    ('q11', "Quelle planète est la plus proche du Soleil ?", lambda x: 'mercure' in low(x) or 'mercury' in low(x)),
    ('q12', "Une robe coûte 80 euros, soldée à −25 %. Quel est le prix final en euros ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 60)),
    ('q13', "Quel est le PGCD de 36 et 60 ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 12)),
    ('q14', "En quelle année le mur de Berlin est-il tombé ? Réponds uniquement par l'année.", lambda x: last_number_is(x, 1989)),
    ('q15', "Quelle est la racine carrée de 289 ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 17)),
    ('q16', "Combien de lettres compte le mot « inconsciemment » ? Réponds uniquement par le nombre.", lambda x: last_number_is(x, 14)),
    ('q17', "On lance deux dés équilibrés à six faces. Quelle est la probabilité d'obtenir une somme de 7 ? Donne une fraction.",
     lambda x: q17_ok(x)),
    ('q18', "Qui a écrit « Madame Bovary » ? Réponds uniquement par le nom de famille.", lambda x: 'flaubert' in low(x)),
    ('q19', "Trouve l'intrus : pomme, banane, carotte, cerise. Réponds uniquement par l'intrus.",
     lambda x: 'carotte' in low(x) and not re.search(r'pomme|banane|cerise', low(x))),
    ('q20', "Anne est plus grande que Julie. Julie est plus grande que Léa. Qui est la plus petite ? Réponds uniquement par le prénom.",
     lambda x: re.search(r'l[ée]a', low(x)) is not None and not re.search(r'anne|julie', low(x))),
]

# ---------------------------------------------------------------- niah section
MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
SERVICES = ['logistique', 'comptabilité', 'maintenance', 'documentation', 'formation', 'achats', 'qualité', 'planification',
            'audit', 'inventaire', 'archives', 'réception', 'expédition', 'facturation', 'support', 'sécurité']
_lock = threading.Lock()
_counter = [0]


def filler(count, seed):
    out = []
    for i in range(count):
        r = random.Random(seed * 100003 + i)
        out.append('Ligne %d : le service %s a validé la fiche n°%d lors de la réunion du %d %s %d, sans réserve particulière.'
                   % (i + 1, r.choice(SERVICES), r.randint(1000, 9999), r.randint(1, 28), r.choice(MONTHS), r.randint(2015, 2024)))
    return out


def haystack(target_tokens, needles, seed):
    lines = filler(max(5, target_tokens // 38), seed)
    for depth, text in needles:
        lines.insert(min(len(lines), int(depth * len(lines))), text)
    return '\n'.join(lines)


NIAH_ITEMS = []
for i, (nid, tgt, depth, code) in enumerate([('n01', 4000, 0.10, 'AVALON-7392'), ('n02', 4000, 0.50, 'BOREAL-5184'), ('n03', 4000, 0.90, 'CIRRUS-9026'),
                                             ('n04', 12000, 0.10, 'DORADE-3175'), ('n05', 12000, 0.50, 'EOLER-6428'), ('n06', 12000, 0.90, 'FREGATE-7041'),
                                             ('n07', 24000, 0.10, 'GLACIER-2859'), ('n08', 24000, 0.50, 'HERISON-4630'), ('n09', 24000, 0.90, 'ISORE-9517')]):
    NIAH_ITEMS.append(dict(id=nid, target=tgt, prompt=haystack(tgt, [(depth, "Note importante : le code d'accès du coffre est %s." % code)], seed=11 + i)
                           + "\n\nQuel est le code d'accès du coffre mentionné dans le document ? Réponds uniquement par le code, sans phrase.",
                           check=lambda x, code=code: (flat(code) in flat(x), code)))
NIAH_ITEMS.append(dict(id='n10', target=12000, prompt=haystack(12000, [(0.2, 'Dépense validée pour le service comptabilité : 2 417 euros.'),
                                                                        (0.5, 'Dépense validée pour le service logistique : 3 864 euros.'),
                                                                        (0.8, 'Dépense validée pour le service formation : 1 259 euros.')], seed=31)
                       + "\n\nQuelle est la somme totale des trois dépenses mentionnées dans le document ? Réponds uniquement par le nombre.",
                       check=lambda x: (last_number_is(x, 7540), '7540')))
NIAH_ITEMS.append(dict(id='n11', target=24000, prompt=haystack(24000, [(0.15, 'Le responsable du projet Orphée est Madame Veillas.'),
                                                                        (0.85, 'Le badge de Madame Veillas porte le numéro 77-ALE-0413.')], seed=41)
                       + "\n\nQuel est le numéro de badge du responsable du projet Orphée ? Réponds uniquement par le numéro.",
                       check=lambda x: ('77-ale-0413' in flat(x), '77-ALE-0413')))

# ---------------------------------------------------------------- runner
def ask(payload, profile, timeout, max_tokens):
    body = dict(model=profile['served'], seed=ARGS.seed, max_tokens=max_tokens)
    body.update(PROFILES[profile_key]['sampling'])
    if profile.get('ctk'):
        body['chat_template_kwargs'] = profile['ctk']
    body.update(payload)
    return call(body, profile['channel'], timeout)


def base_rec(item, section, start, r=None, err=None):
    rec = dict(id=item['id'], section=section, profile=profile_key, seconds=round(time.monotonic() - start, 2))
    if r is not None:
        ch = r['choices'][0]
        msg = ch['message']
        rec.update(finish=ch['finish_reason'], completion_tokens=r['usage']['completion_tokens'], prompt_tokens=r['usage']['prompt_tokens'],
                   reasoning_chars=len(msg.get('reasoning') or msg.get('reasoning_content') or ''),
                   content=(msg.get('content') or '')[:4000])
    if err is not None:
        rec['error'] = err
    return rec


def http_error(exc):
    body = getattr(exc, '_body', None)
    if body is None:
        try:
            body = exc.read().decode('utf-8', 'replace') if hasattr(exc, 'read') else None
        except Exception:
            body = None
    return 'HTTP %s %s' % (exc.code, (body or '')[:300]) if body is not None else repr(exc)[:300]


CONTEXT_OVERFLOW = r'maximum context length is (\d+) tokens.*?\((\d+) in the prompt, (\d+) in the completion\)'


def ask_fit(payload, max_tokens):
    """ask(); if the server refuses prompt + budget (HTTP 400, context overflow), retry once with the budget that fits.
    A tokenizer that expands the French haystack must not turn a long-context item into a harness failure."""
    try:
        return ask(payload, PROFILE, CALL_TIMEOUT,max_tokens), None
    except Exception as exc:
        if getattr(exc, 'code', None) != 400:
            raise
        try:
            exc._body = exc.read().decode('utf-8', 'replace')
        except Exception:
            exc._body = ''
        m = re.search(CONTEXT_OVERFLOW, exc._body)
        if not m:
            raise
        allowed = int(m.group(1)) - int(m.group(2)) - 8
        if allowed < 256:
            raise
        return ask(payload, PROFILE, CALL_TIMEOUT,allowed), allowed


def simple_item(item, section, check, max_tokens):
    start = time.monotonic()
    shrunk = None
    try:
        r, shrunk = ask_fit({'messages': [{'role': 'user', 'content': item['q'] if 'q' in item else item['prompt']}]}, max_tokens)
    except Exception as exc:
        return base_rec(item, section, start, err=getattr(exc, 'strerror', None) or (http_error(exc) if hasattr(exc, 'code') else type(exc).__name__))
    rec = base_rec(item, section, start, r)
    if shrunk is not None:
        rec['budget_shrunk_to'] = shrunk
    content = r['choices'][0]['message'].get('content')
    if rec['finish'] == 'length':
        rec.update(ok=None, detail='truncated at %d tokens' % max_tokens)
    else:
        verdict = check(content)
        ok, detail = verdict if isinstance(verdict, tuple) else (verdict, 'ok' if verdict else 'mismatch')
        rec.update(ok=bool(ok), detail=detail if isinstance(detail, str) else ('ok' if ok else 'mismatch'))
    return rec


def code_run(item):
    start = time.monotonic()
    prompt = ('Écris une fonction Python `%s`. %s\n\nExemples :\n```\n%s\n```\n\n'
              'Réponds uniquement avec le code de la fonction, sans exemple ni texte, dans un seul bloc ```python.' % (item['name'], item['doc'], item['examples']))
    try:
        r = ask({'messages': [{'role': 'user', 'content': prompt}]}, PROFILE, CALL_TIMEOUT,ARGS.max_tokens)
    except Exception as exc:
        return base_rec(item, 'code', start, err=getattr(exc, 'strerror', None) or (http_error(exc) if hasattr(exc, 'code') else type(exc).__name__))
    rec = base_rec(item, 'code', start, r)
    if rec['finish'] == 'length':
        rec.update(ok=None, detail='truncated at %d tokens' % ARGS.max_tokens)
        return rec
    rec['ok'], rec['detail'] = run_tests(extract_code(rec['content'], item['name']), item['tests'])
    return rec


def tool_run(item):
    start = time.monotonic()
    messages = [{'role': 'user', 'content': item['q']}]
    tools = [TOOLS[k] for k in item['t']]
    calls, content, usage, rec, truncated, reasoning = [], '', {}, None, False, 0
    try:
        for turn in range(1, 7):
            r = ask({'messages': messages, 'tools': tools, 'tool_choice': 'auto'}, PROFILE, CALL_TIMEOUT,ARGS.max_tokens)
            ch = r['choices'][0]
            msg = ch['message']
            if rec is None:
                rec = base_rec(item, 'tools', start, r)
            for k in ('completion_tokens', 'prompt_tokens'):
                usage[k] = usage.get(k, 0) + r['usage'][k]
            reasoning += len(msg.get('reasoning') or msg.get('reasoning_content') or '')
            truncated = truncated or ch['finish_reason'] == 'length'
            new = norm_calls(msg)
            rec['finish'] = ch['finish_reason']
            if not new or turn == 6:
                content = msg.get('content') or ''
                break
            calls.extend(new)
            messages.append({'role': 'assistant', 'content': msg.get('content') or '', 'tool_calls': msg['tool_calls']})
            for c, (name, args) in zip(msg['tool_calls'], new):
                messages.append({'role': 'tool', 'tool_call_id': c['id'], 'content': json.dumps(simulate(name, args), ensure_ascii=False)})
        rec.update(usage, turns=turn, content=content[:4000], calls=[[n, a] for n, a in calls], reasoning_chars=reasoning)
        if truncated:
            rec.update(ok=None, detail='truncated at %d tokens' % ARGS.max_tokens)
        else:
            ok, detail = item['check'](calls, content)
            names = [n for n, _ in calls]
            rec['parser_miss'] = (not calls) and any(t['function']['name'] in low(content) for t in tools)
            rec.update(ok=bool(ok), detail=detail + ' | calls=' + ','.join(str(x) for x in names))
    except Exception as exc:
        rec = rec or base_rec(item, 'tools', start)
        rec.update(ok=None, error=getattr(exc, 'strerror', None) or (http_error(exc) if hasattr(exc, 'code') else type(exc).__name__))
    return rec


def perf_load(n):
    with _lock:
        _counter[0] += 1
        k = ARGS.perf_offset + _counter[0]
    payloads = [{'messages': [{'role': 'user', 'content': haystack(1000, [], seed=900 + k * 16 + i)
                               + '\n\nRédige un compte rendu structuré d\'au moins 600 mots, en français, à partir des notes ci-dessus.'}]}
                for i in range(n)]
    for p in payloads:
        p.update(model=PROFILE['served'], seed=ARGS.seed + k, max_tokens=800, stream=True,
                 stream_options={'include_usage': True})
        p.update(PROFILE['sampling'])
        if PROFILE.get('ctk'):
            p['chat_template_kwargs'] = PROFILE['ctk']
    out = [None] * n
    samples = []
    stop = threading.Event()
    def sampler():
        while not stop.wait(2.0):
            samples.append([round(time.monotonic(), 2), gpu_sample()])
    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    def one(i):
        t0 = time.monotonic()
        try:
            ttft, decode, tokens, text, finish, rlen = stream(payloads[i], PROFILE['channel'], CALL_TIMEOUT)
            out[i] = dict(ttft=ttft, decode=decode, tokens=tokens, chars=len(text), reasoning_chars=rlen, finish=finish, end=time.monotonic() - t0)
        except Exception as exc:
            out[i] = dict(error=type(exc).__name__)
    with concurrent.futures.ThreadPoolExecutor(max_workers=n) as ex:
        list(ex.map(one, range(n)))
    stop.set()
    th.join(timeout=5)
    good = [o for o in out if 'tokens' in o]
    mem = sorted(int(s[1][0].split(',')[0]) for s in samples if s[1] and s[1][0][:1].isdigit())
    temp = sorted(int(float(s[1][0].split(',')[1])) for s in samples if s[1] and s[1][0][:1].isdigit())
    wall = max((o['end'] for o in good), default=0) - min((o['ttft'] for o in good if o['ttft'] is not None), default=0)
    per = sorted(o['tokens'] / o['decode'] for o in good if o['decode'] and o['decode'] > 0)
    med = lambda L: (L[len(L) // 2] if len(L) % 2 else (L[len(L) // 2 - 1] + L[len(L) // 2]) / 2) if L else None
    agg = sum(o['tokens'] for o in good) / wall if wall > 0 and len(good) == n else None
    return dict(id='p_n%d' % n, section='perf', profile=profile_key, n=n, ok=len(good) == n and agg is not None,
                agg_tok_s=round(agg, 1) if agg else None, median_stream_tok_s=round(med(per), 1) if per else None,
                median_ttft_s=round(med(sorted(o['ttft'] for o in good if o['ttft'] is not None)), 2) if good else None,
                tokens=[o.get('tokens') for o in out], finishes=[o.get('finish') for o in out], errors=[o.get('error') for o in out if o.get('error')],
                vram_mib_max=max(mem) if mem else None, temp_c_max=max(temp) if temp else None, samples=len(samples),
                per_request=[{k: (round(v, 2) if isinstance(v, float) else v) for k, v in o.items()} for o in out],
                detail='ok' if len(good) == n else 'errors')


def selftest():
    bad = 0
    ref_fail = none_pass = 0
    for item in CODE:
        ok, detail = run_tests(item['ref'], item['tests'])
        ref_fail += not ok
        bad += not ok
        if not ok:
            print('REF FAIL', item['id'], detail)
        wrong = run_tests('def %s(*a, **k):\n    return None' % item['name'], item['tests'])
        none_pass += wrong[0]
        bad += wrong[0]
        if wrong[0]:
            print('ORACLE HOLE', item['id'], 'a function returning None passes the tests')
    print('code: %d items | reference solutions passing %d | None-solutions rejected %d' % (len(CODE), len(CODE) - ref_fail, len(CODE) - none_pass))
    # tools checkers on scripted traces
    good_traces = {
        't01': ([('get_weather', {'city': 'Paris'})], 'Il fait ensoleillé, 17 °C.'),
        't02': ([('get_weather', {'city': 'Lyon'}), ('get_weather', {'city': 'Lille'})], 'Lyon : pluie, 12 °C. Lille : nuageux, 9 °C.'),
        't03': ([('calculator', {'expression': '17 * 23'})], 'Le résultat est 391.'),
        't04': ([], 'La capitale du Japon est Tokyo.'),
        't05': ([], 'Il fait 21 °C.'),
        't06': ([('get_stock_price', {'product': 'chaise'}), ('calculator', {'expression': '40 * 1.25'})], 'Le prix final est 50,00 euros.'),
        't07': ([('lookup', {'key': 'alpha'}), ('lookup', {'key': 'beta'})], 'La somme est 42.'),
        't08': ([('get_stock_price', {'product': 'table'}), ('get_stock_price', {'product': 'chaise'})], 'Total 160 euros, soit 144 euros après remise.'),
        't09': ([('get_weather', {'city': 'Marseille'}), ('get_weather', {'city': 'Nice'})], 'Pluie à Marseille (14 °C), soleil à Nice (20 °C).'),
        't10': ([('lookup', {'key': 'gamma'}), ('calculator', {'expression': '36 / 4'})], 'Cela donne 9.'),
        't11': ([('get_stock_price', {'product': 'bureau'})], '160 euros.'),
        't12': ([('get_weather', {'city': 'Nantes'}), ('get_weather', {'city': 'Rennes'}), ('calculator', {'expression': '8 + 11'})], 'La somme est 19 °C.'),
        't13': ([('lookup', {'key': 'inconnue'})], "Cette clé est introuvable."),
        't14': ([('calculator', {'expression': '(12 + 8) * 3'}), ('calculator', {'expression': '60 - 5'})], '55'),
        't15': ([('search_orders', {'customer_id': '4821'})], 'Vous avez 3 commandes, pour un total de 249,90 euros.'),
    }
    for item in TOOLS_ITEMS:
        calls, text = good_traces[item['id']]
        bad += not item['check'](calls, text)[0]
        bad += item['check']([], '')[0]
    bad += TOOLS_ITEMS[7]['check']([('get_stock_price', {'product': 'table'})], 'Le prix est 160 euros, sans remise.')[0]
    bad += TOOLS_ITEMS[8]['check']([('get_weather', {'city': 'Marseille'}), ('get_weather', {'city': 'Toulon'})], 'Pluie à Marseille.')[0]
    bad += TOOLS_ITEMS[9]['check']([('lookup', {'key': 'gamma'})], '9')[0]
    bad += TOOLS_ITEMS[9]['check']([('calculator', {'expression': '36 / 4'}), ('lookup', {'key': 'gamma'})], '9')[0]
    bad += TOOLS_ITEMS[12]['check']([('lookup', {'key': 'inconnue'})], 'La valeur est 12.')[0]
    # the incumbent's real trace on t01 before the re-freeze: five calls, then "I could not get the weather"
    bad += TOOLS_ITEMS[0]['check']([('get_weather', {'city': 'Paris'})] * 5, "Je ne parviens pas à obtenir la météo pour Paris.")[0]
    bad += TOOLS_ITEMS[1]['check']([('get_weather', {'city': 'Lyon'}), ('get_weather', {'city': 'Lille'})], "Je n'ai pas réussi à trouver la météo.")[0]
    bad += TOOLS_ITEMS[8]['check']([('get_weather', {'city': 'Marseille'}), ('get_weather', {'city': 'Nice'})], 'Pluie à Marseille, soleil à Nice.')[0]
    assert simulate('get_weather', {'city': 'Paris'}) == 'ensoleillé, 17 °C'
    assert simulate('get_weather', {'city': 'Lyon'}) == 'pluie, 12 °C'
    assert simulate('get_weather', {'city': 'Lille'}) == 'nuageux, 9 °C'
    m = re.search(CONTEXT_OVERFLOW, "This model's maximum context length is 32768 tokens. However, you requested 34123 tokens "
                                     "(27939 in the prompt, 6184 in the completion). Please reduce the length of the prompt or completion.")
    assert m and int(m.group(1)) - int(m.group(2)) - 8 == 4821
    print('tools: %d items, scripted good traces pass, empty and wrong traces rejected' % len(TOOLS_ITEMS))
    fr_good = {
        'f01': "La capitale de l'Australie est Canberra.", 'f02': "- Écologique\n- Bon pour la santé\n- Économique",
        'f03': "Le renard brun et rapide saute par-dessus le chien paresseux.", 'f04': "Les enfants jouent dehors malgré la pluie.",
        'f05': '{"ville": "Tokyo", "pays": "Japon", "population_millions": 37}',
        'f06': "La pluie est vraiment apaisante.", 'f07': "Le comité note deux lots en retard et fixe une réunion pour décider des mesures correctives.",
        'f08': "Nous sommes allés au marché hier soir avant qu'il ne pleuve.",
        'f09': "j'irai\ntu iras\nil ira\nnous irons\nvous irez\nils iront",
        'f10': "acteur → actrice\nchat → chatte\ndirecteur → directrice", 'f11': "10",
        'f12': "La souris a été mangée par le chat.", 'f13': "Le ciel est bleu car l'atmosphère diffuse la lumière bleue. La lumière rouge passe davantage.",
        'f14': "0,75 ; 0,9 ; 1,2 ; 1,4 ; 1,5", 'f15': "Il faut rendre la monnaie à ces clientes, car ce sont de fidèles clientes.",
    }
    fr_bad = {'f01': "Canberra. C'est une ville agréable.", 'f02': "- a\n- b", 'f03': "The fox jumps.", 'f04': "les enfants jouer dehors malgrer la pluie",
              'f05': '{"ville": "Kyoto"}', 'f06': "La pluie, c'est bien.", 'f07': "Résumé long. " * 20, 'f08': "nous avons aller", 'f09': "j'irai\ntu iras",
              'f10': "actrice\nchat\ndirecteur", 'f11': "12", 'f12': "Le chat mange la souris.", 'f13': "Le ciel est bleu.", 'f14': "1,5 ; 1,4 ; 1,2 ; 0,9 ; 0,75",
              'f15': "ces clients, de fidèles clients"}
    for item in FR_ITEMS:
        bad += not item['check'](fr_good[item['id']])[0]
        bad += item['check'](fr_bad[item['id']])[0]
    print('fr: %d items, good answers pass, bad answers rejected' % len(FR_ITEMS))
    for i, row in enumerate(QA_ITEMS):
        QA_ITEMS[i] = dict(id=row[0], q=row[1], check=row[2])
    qa_good = ['391', '17h25', 'Ottawa', 'Camus', '5', 'Non', '2', '162', '210', 'biblioteca', 'Mercure', '60', '12', '1989', '17', '14', '1/6', 'Flaubert', 'carotte', 'Léa']
    qa_bad = ['390', '17h10', 'Toronto', 'Sartre', '6', 'Oui', '3', '108', '180', 'librería', 'Vénus', '55', '6', '1991', '18', '13', '1/12', 'Zola', 'pomme', 'Julie']
    for item, g, b in zip(QA_ITEMS, qa_good, qa_bad):
        try:
            verdict = item['check'](g)
            bad += not (verdict[0] if isinstance(verdict, tuple) else verdict)
            verdict = item['check'](b)
            bad += (verdict[0] if isinstance(verdict, tuple) else verdict)
        except Exception as exc:
            print('CHECKER CRASH', item['id'], repr(exc))
            bad += 1
    print('qa: %d items, good answers pass, bad answers rejected' % len(QA_ITEMS))
    for item in NIAH_ITEMS[:9]:
        bad += not item['check'](item['prompt'].split('coffre est ')[1].split('.')[0])[0]
        bad += item['check']('XXXX-0000')[0]
    bad += not NIAH_ITEMS[9]['check']('7 540')[0] or NIAH_ITEMS[9]['check']('2417')[0]
    bad += not NIAH_ITEMS[10]['check']('77-ALE-0413')[0] or NIAH_ITEMS[10]['check']('Veillas')[0]
    sizes = [(i['id'], len(i['prompt'])) for i in NIAH_ITEMS]
    print('niah: %d items, oracles verified; prompt chars %s' % (len(NIAH_ITEMS), sizes))
    assert simulate('calculator', {'expression': '36/4'}) == {'result': 9.0}
    assert simulate('lookup', {'key': 'zzz'}) == {'error': 'clé introuvable'}
    assert extract_code('Voici :\n```python\ndef add(a,b):\n    return a+b\n```\n', 'add').strip().startswith('def add')
    assert extract_code('```python\nprint(1)\n```\n```python\ndef add(a, b):\n    return a+b\n```', 'add').strip().startswith('def add')
    print('SELFTEST %s (%d problem(s))' % ('PASS' if not bad else 'FAIL', bad))
    return 1 if bad else 0


def main():
    global PROFILE, profile_key
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--selftest', action='store_true')
    p.add_argument('--profile', choices=sorted(PROFILES))
    p.add_argument('--served-name', help='override the served model name')
    p.add_argument('--out', type=Path)
    p.add_argument('--sections', default='code,tools,fr,qa,niah,perf')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--budget-minutes', type=float, default=75, help='wall-clock budget for the scored sections')
    p.add_argument('--max-tokens', type=int, default=16384)
    p.add_argument('--niah-max-tokens', type=int, default=4096,
                   help='generation budget on the long-context items (prompt + budget must fit the served context)')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--limit', type=int, default=0, help='smoke test: first N items per section, no perf')
    p.add_argument('--perf-offset', type=int, default=0, help='shifts perf prompt seeds so a rerun never hits the prefix cache')
    a = p.parse_args()
    global ARGS
    ARGS = a
    for stream_obj in (sys.stdout, sys.stderr):
        try:
            stream_obj.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    if a.selftest:
        return selftest()
    if not a.profile or not a.out:
        p.error('--profile and --out are required')
    if a.out.exists():
        p.error('output exists: choose a new path')
    profile_key = a.profile
    PROFILE = dict(PROFILES[a.profile])
    for i, row in enumerate(QA_ITEMS):
        QA_ITEMS[i] = dict(id=row[0], q=row[1], check=row[2])
    if a.served_name:
        PROFILE['served'] = a.served_name
    sections = a.sections.split(',')
    started = time.monotonic()
    scored = []
    with a.out.open('x', encoding='utf8') as out:
        out.write(json.dumps(dict(meta=True, profile=a.profile, served=PROFILE['served'], sampling=PROFILE['sampling'],
                                  ctk=PROFILE.get('ctk'), seed=a.seed, max_tokens=a.max_tokens, niah_max_tokens=a.niah_max_tokens,
                                  python=sys.version.split()[0])) + '\n')
        plans = [('code', CODE, code_run, a.workers), ('tools', TOOLS_ITEMS, tool_run, max(2, a.workers // 2)),
                 ('fr', FR_ITEMS, lambda it: simple_item(it, 'fr', it['check'], a.max_tokens), a.workers),
                 ('qa', QA_ITEMS, lambda it: simple_item(it, 'qa', it['check'], a.max_tokens), a.workers),
                 ('niah', NIAH_ITEMS, lambda it: simple_item(it, 'niah', it['check'], min(a.niah_max_tokens, a.max_tokens)), 1)]
        for name, items, fn, workers in plans:
            if name not in sections:
                continue
            items = items[:a.limit] if a.limit else items
            left = a.budget_minutes * 60 - (time.monotonic() - started)
            if left <= 0:
                for it in items:
                    rec = dict(id=it['id'], section=name, profile=a.profile, ok=None, detail='skipped_budget')
                    out.write(json.dumps(rec) + '\n'); scored.append(rec)
                print('SECTION', name, 'skipped (budget)', flush=True)
                continue
            deadline = time.monotonic() + left
            def guarded(it):
                if time.monotonic() > deadline:
                    return dict(id=it['id'], section=name, profile=a.profile, ok=None, detail='skipped_budget')
                return fn(it)
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                for rec in ex.map(guarded, items):
                    out.write(json.dumps(rec, ensure_ascii=False) + '\n'); out.flush(); scored.append(rec)
                    print(name, rec['id'], rec.get('ok'), rec.get('seconds'), rec.get('finish'), rec.get('detail', rec.get('error')), flush=True)
            print('SECTION', name, 'pass', sum(r.get('ok') is True for r in scored if r['section'] == name), '/', len(items),
                  'truncated', sum(r.get('ok') is None for r in scored if r['section'] == name), flush=True)
        if 'perf' in sections and not a.limit:
            for n in (1, 4, 8):
                try:
                    rec = perf_load(n)
                except Exception as exc:
                    rec = dict(id='p_n%d' % n, section='perf', profile=a.profile, n=n, ok=False, error=repr(exc)[:300])
                out.write(json.dumps(rec, ensure_ascii=False) + '\n'); out.flush()
                print('perf', json.dumps(rec)[:600], flush=True)
        total = len(scored)
        passed = sum(r.get('ok') is True for r in scored)
        trunc = sum(r.get('ok') is None and r.get('detail') != 'skipped_budget' for r in scored)
        skipped = sum(r.get('detail') == 'skipped_budget' for r in scored)
        summary = dict(summary=True, profile=a.profile, passed=passed, total=total, truncated=trunc, skipped=skipped,
                       minutes=round((time.monotonic() - started) / 60, 1),
                       by_section={s: [sum(r.get('ok') is True for r in scored if r['section'] == s), sum(1 for r in scored if r['section'] == s)] for s in sections},
                       completion_tokens=sum(r.get('completion_tokens') or 0 for r in scored),
                       seconds_sum=round(sum(r.get('seconds') or 0 for r in scored), 1))
        out.write(json.dumps(summary) + '\n')
        print('SUMMARY', json.dumps(summary), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
