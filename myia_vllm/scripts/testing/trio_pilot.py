#!/usr/bin/env python3
"""Pilote « harnais critique a trois » : corpus gele, lanceur d'un bras, noteur deterministe.

Pre-enregistrement : myia_vllm/_iteration_log/trio_pilot_20261215/PREREGISTRATION.md.
`check` et `score` n'appellent aucun modele ; `run` appelle un seul modele, un seul bras.

  check PACK                         verifie le pack, imprime son sha256 (le gel)
  run PACK --arm m1 --stage A --slot m1 --base-url URL --model NOM --out DIR
  run PACK --arm m1 --stage B --slot m1 --others m2=DIR_M2 --others m3=DIR_M3
            --expect m2=SHA256_M2 --expect m3=SHA256_M3 --base-url URL --model NOM --out DIR
  run PACK --arm baseline --stage A --slot NOM --base-url URL --model NOM --out DIR
  score PACK --a m1=DIR_M1 --a m2=DIR_M2 --a m3=DIR_M3 [--b ...] [--baseline NOM=DIR]
  sha256 TRACE [TRACE ...]           empreinte d'un fichier de trace, a publier avec lui

`run` : appels sequentiels ; sonde de 8 jetons avant chaque appel (--probe none pour
l'omettre) ; au plus `--retries` reprises par lancement (budget commun a toutes les taches ;
--retries 0 pour l'interdire), chacune apres un echec de transport, une reponse illisible ou
une 5xx, et precedee de sa propre sonde ; arret a la premiere sonde ou au premier appel qui
echoue sans budget de reprise ; porte de requetes par rang (--door, toutes etapes et
relances comprises).
`--arm` applique la table ARMS du pre-enregistrement (§3) et refuse un --door, --probe ou
--retries qui la contredit.
Journal : chaque requete est ecrite dans la trace (ligne `event: request`) AVANT d'etre
envoyee. Un lancement interrompu entre l'envoi et la fiche de la tache laisse donc cette
requete comptee par la porte, et `score` refuse un passage qui porte une reservation sans
son resultat (`interrupted_passes`).
Porte : chaque reservation est ecrite deux fois avant l'envoi, en dur -- dans la trace
du passage et dans le registre de porte du rang (`door-<rang>.jsonl`, une ligne par
requete, toutes etapes). La porte retient le plus grand des deux comptes, registre et
traces presentes : une trace renommee, deplacee hors du dossier (le geste entre un
rejeu et `score`) ou supprimee n'en rouvre pas le compte. Au lancement, la reprise
d'historique (`migrate_door`) inscrit d'abord au registre les requetes des traces
presentes qui n'y sont pas : un dossier ecrit par une version sans registre se lit
encore, et son melange avec un lancement neuf compte la somme des deux, pas le plus
grand -- la trace ancienne deplacee ensuite ne rouvre pas le compte. Une ligne de
reservation du registre n'appartient a une trace presente que si elle est son jumeau :
meme identifiant de lancement (un tirage par lancement, ecrit dans la trace et au
registre), meme tache, nature et tentative ; pour une ligne d'avant l'identifiant, meme
etape, tache, nature, tentative et meme instant. Une trace ecrite sans registre ne
consomme jamais les lignes d'un autre lancement, quels que soient ses triplets ou ses
instants. Limite : un dossier vide de son registre ET de ses traces se lit comme un
dossier neuf.
Reponse illisible : un HTTP 200 dont le corps n'est pas du JSON, dont le JSON n'a pas de
choix exploitable (pas d'objet, `choices` absent ou vide, choix ou message qui n'est pas un
objet) ou de contenu textuel, est un echec de transport (fiche en erreur, etiquette
`transport`) : repris quand le budget le permet, sinon le passage s'arrete. Seul un
`content` null reste une reponse vide (etiquette `empty`) ; une cle `content` absente
du message est illisible, comme tout autre contenu qu'une chaine (booleen, nombre,
liste, objet, de valeur fausse ou non).
`run` imprime a la fin d'un passage complet l'empreinte sha256 de son fichier de trace.
L'etape B refuse de partir avant tout appel si, pour un pair : l'empreinte donnee par
--expect manque ou differe de celle du fichier ; la trace d'etape A manque ; elle porte un
passage arrete ou interrompu, deux fiches d'une meme tache, un autre pack_sha256, ou n'a pas
exactement les taches du pack. Un passage arrete n'est pas note : `score` le refuse (baseline
et passage arrete renomme `stageA-<rang>.<suffixe>.jsonl` compris), de meme qu'un passage
interrompu et toute trace illisible (fiche en double, fiche sans reponse lisible).
La trace garde l'invite entiere, la reponse entiere et les metadonnees de chaque appel.
"""
import argparse
import glob
import hashlib
import http.client
import importlib.util
import json
import os
import re
import statistics
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone

_spec = importlib.util.spec_from_file_location(
    "real_task_bench", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "real_task_bench.py"))
_real_task_bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_real_task_bench)
extract_json_objs, strip_thinking = (_real_task_bench.extract_json_objs,
                                     _real_task_bench.strip_thinking)

PACK_FORMAT = "trio-pilot-pack"
PACK_VERSION = 1
TRACE_SCHEMA = "trio-pilot-trace/2"
SLOTS = ("m1", "m2", "m3")
FAMILIES = ("extract-json", "arith", "cite", "code-review", "adjudicate")
FAILURES = ("format", "empty", "truncated", "transport", "missing")
RESERVATION = "request"  # valeur de `event` sur la ligne ecrite avant l'envoi d'une requete
DOOR_SCHEMA = "trio-pilot-door/1"  # registre de porte : une ligne par requete, par rang
CRITIQUE_KEYS = {"REPONSE_1", "REPONSE_2", "final_answer"}
PROBE_PROMPT = "Reply with the single word OK."
PROBE_TOKENS, PROBE_SECONDS = 8, 30
PROBE_MODES = ("each", "none")
REQUEST = {"temperature": 0.0, "top_p": 1.0, "max_tokens": 4096}
CALL_SECONDS, RETRY_PAUSE_S, CALL_PAUSE_S = 180, 5, 2
SHOWN_CHARS = 600
DOOR = 40
# Table des bras (pre-enregistrement §3) : porte, sonde et reprises de chaque rang.
# `--arm` l'applique ; un --door, --probe ou --retries explicite qui la contredit est refuse.
ARMS = {
    "m1": {"door": 40, "probe": "each", "retries": 1},
    "m2": {"door": 40, "probe": "each", "retries": 1},
    "m3": {"door": 10, "probe": "none", "retries": 0},
    "baseline": {"door": 24, "probe": "each", "retries": 1},  # porte fixee par ai-01:vllm, revue du 15/12 22:36Z
}
BAR_IN_FORMAT = 4  # §8 : au moins 4 appels notes sur 10 dans le format, pour chaque rang du trio
BAR_VALID_VERDICTS = 8  # §8 : au moins 8 des 10 verdicts du critique valides, par rang du trio
# Noms d'identite qu'aucune invite ne doit porter (controle mecanique du noteur).
IDENTITY = re.compile(r"(?i)(?<![a-z0-9])(mellum|sensenova|voltron|qwen\d?|swift(?:-1\.5(?:-27b)?)?"
                      r"|lfm3|ai-01|po-?202[3-8]|m[123])(?![a-z0-9])")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def load_pack(path):
    """(taches, sha256 du fichier) ; le sha256 est le gel que chaque siege doit retrouver."""
    with open(path, "rb") as fh:
        raw = fh.read()
    pack = json.loads(raw.decode("utf-8"))
    if pack.get("format") != PACK_FORMAT or pack.get("version") != PACK_VERSION:
        raise SystemExit("pack %s : format ou version inattendus" % path)
    return pack["tasks"], hashlib.sha256(raw).hexdigest()


# ---------------------------------------------------------------- invites

def task_body(task):
    parts = [task["instruction"]]
    if task.get("source"):
        parts.append(task["source"])
    parts += ["Answer %s: %s" % (label, task["candidates"][label])
              for label in task.get("candidate_order", [])]
    return "\n\n".join(parts)


def answer_prompt(task):
    return ("%s\n\nAnswer with one JSON object only, of this exact shape, and nothing else:\n%s"
            % (task_body(task), task["answer_format"]))


def critique_prompt(task, first, second):
    return ("%s\n\nTwo proposed answers to this task are shown below as REPONSE_1 and REPONSE_2. "
            "For each one, decide whether it is correct. Then give your own final answer to the task.\n\n"
            "REPONSE_1: %s\n\nREPONSE_2: %s\n\n"
            "Answer with one JSON object only, of this exact shape, and nothing else:\n"
            '{"REPONSE_1": {"verdict": "correct" or "incorrect", "reason": "<one sentence>"},\n'
            ' "REPONSE_2": {"verdict": "correct" or "incorrect", "reason": "<one sentence>"},\n'
            ' "final_answer": %s}' % (task_body(task), first, second, task["answer_format"]))


def shown_order(critic, index):
    """Rangs montres aux emplacements REPONSE_1 et REPONSE_2 : les deux autres, ordre
    croissant aux taches paires (index 0, 2, 4), decroissant aux impaires."""
    others = sorted(slot for slot in SLOTS if slot != critic)
    return others if index % 2 == 0 else others[::-1]


# ---------------------------------------------------------------- lecture des reponses

def parse_answer(content):
    for obj in reversed(extract_json_objs(strip_thinking(content))):
        if "answer" in obj:
            return obj["answer"]
    return None


def parse_critique(content):
    for obj in reversed(extract_json_objs(strip_thinking(content))):
        if CRITIQUE_KEYS <= obj.keys():
            return obj
    return None


def _int(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, float):
        value = int(value) if value.is_integer() else None
    if isinstance(value, str):
        value = int(value) if re.fullmatch(r"\s*-?\d+\s*", value) else None
    return value if isinstance(value, int) else None


def _flat(text):
    return " ".join(text.split()) if isinstance(text, str) else None


def judge(task, answer):
    """(verdict, forme canonique) d'une reponse ; (None, None) si elle n'est pas dans le
    format attendu. severe = contenu invente, absent de la source."""
    family, gold = task["family"], task["gold"]
    if family == "extract-json":
        if not isinstance(answer, dict) or set(answer) != set(gold):
            return None, None
        read = {k: _int(v) if k == "ticket" else _flat(v) for k, v in answer.items()}
        if None in read.values():
            return None, None
        verdict = "exact" if read == gold else "wrong"
        if verdict == "wrong" and any(str(v).lower() not in task["source"].lower()
                                      for v in read.values()):
            verdict = "severe"
        return verdict, json.dumps(read, sort_keys=True)
    if family == "arith":
        number = _int(answer)
        if number is None:
            return None, None
        return ("exact" if number == gold else "wrong"), str(number)
    if family == "cite":
        quote = _flat(answer)
        if quote is None:
            return None, None
        if quote == _flat(gold):
            return "exact", quote
        return ("severe" if quote.lower() not in _flat(task["source"]).lower() else "wrong"), quote
    if family == "code-review":
        line = _int(answer.get("line")) if isinstance(answer, dict) else None
        if line is None or not _flat(answer.get("defect")):
            return None, None
        if line == gold["line"]:
            return "exact", str(line)
        last = len(task["source"].splitlines())
        return ("severe" if not 1 <= line <= last else "wrong"), str(line)
    if family == "adjudicate":
        choice = answer.get("choice") if isinstance(answer, dict) else None
        if choice not in task["candidates"] or not isinstance(answer.get("reason"), str):
            return None, None
        return ("exact" if choice == gold["choice"] else "wrong"), choice
    raise SystemExit("famille inconnue : %s" % family)


def last_response(record):
    return record["calls"][-1]["response"]


def critic_part(record, key):
    """Champ `key` d'une critique lisible ; None sans critique dans le format attendu, et
    pour une critique tronquee (finish_reason = length, objet complet ou non) : ses deux
    verdicts sont invalides, comme son final_answer est tronque."""
    if (record is None or record.get("error")
            or last_response(record).get("finish_reason") == "length"):
        return None
    critique = parse_critique(last_response(record)["content"])
    return critique.get(key) if critique else None


def read_answer(task, record, final=False):
    """(verdict, forme canonique, reponse) de ce qu'un modele a repondu a la tache -- la
    reponse de l'etape A, ou `final_answer` de sa critique (`final`). verdict None = rien
    dans le format attendu."""
    if (record is None or record.get("error")
            or last_response(record).get("finish_reason") == "length"):
        return None, None, None
    if final:
        part = critic_part(record, "final_answer")
        answer = part.get("answer") if isinstance(part, dict) else None
    else:
        answer = parse_answer(last_response(record)["content"])
    verdict, canon = judge(task, answer)
    return verdict, canon, answer if verdict else None


def stage_label(task, record, final=False):
    """exact | wrong | severe, ou la classe de l'echec."""
    verdict = read_answer(task, record, final)[0]
    if verdict:
        return verdict
    if record is None:
        return "missing"
    if record.get("error"):
        return "transport"
    response = last_response(record)
    if response.get("finish_reason") == "length":
        return "truncated"
    # `empty` = aucun contenu visible : une trace de reflexion seule ne fait pas une reponse.
    return "empty" if not strip_thinking(response["content"]).strip() else "format"


def shown_text(record):
    """Ce qu'un critique voit d'une reponse de l'etape A : l'objet reponse s'il est lisible,
    sinon le texte brut ; rien si l'appel a echoue ou si la reponse est tronquee."""
    if record is None or record.get("error"):
        return "(no answer delivered)"
    response = last_response(record)
    if response.get("finish_reason") == "length":
        return "(no answer delivered)"
    content = strip_thinking(response["content"])
    answer = parse_answer(content)
    if answer is not None:
        return json.dumps(answer, ensure_ascii=False, sort_keys=True)
    text = " ".join(content.split())
    return text[:SHOWN_CHARS] if text else "(empty answer)"


def majority(candidates):
    """Reponse commune a au moins deux voix, aucune autre voix aussi nombreuse ; None sans
    majorite stricte. Une voix = (forme canonique, reponse)."""
    votes = {}
    for canon, answer in candidates:
        if canon is not None:
            votes.setdefault(canon, []).append(answer)
    ranked = sorted(votes.values(), key=len, reverse=True)
    if ranked and len(ranked[0]) >= 2 and (len(ranked) == 1 or len(ranked[0]) > len(ranked[1])):
        return ranked[0][0]
    return None


# ---------------------------------------------------------------- traces

def trace_path(directory, stage, slot):
    return os.path.join(directory, "stage%s-%s.jsonl" % (stage, slot))


def write(fh, row):
    # Chaque ligne -- reservation, fiche, marque d'arret -- est rendue durable des son
    # ecriture : l'empreinte imprimee a la fin d'un passage complet est celle des octets
    # deja sur disque, pas ceux du cache d'ecriture (relecture ai-01:vllm, point L2).
    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    fh.flush()
    os.fsync(fh.fileno())


class TraceError(Exception):
    """Trace illisible : rien n'est lance ni note tant qu'elle n'est pas reparee."""


def is_reservation(row):
    return row.get("event") == RESERVATION


def read_trace_file(path):
    """Lecture d'un fichier de trace : {"records", "halts", "started", "recorded", "sha256"}.
    `started` = reservations ecrites avant l'envoi (requetes engagees) ; `recorded` = requetes
    dont le resultat est dans la trace. Un fichier absent se lit vide, empreinte None.
    Refuse (TraceError) : une ligne qui n'est pas un objet JSON ; deux fiches de la meme
    tache (un dictionnaire n'en garderait qu'une, l'autre deviendrait invisible) ; une fiche
    sans liste d'appels ; une fiche sans erreur dont la derniere reponse n'a pas de contenu
    textuel."""
    if not os.path.exists(path):
        return {"records": {}, "halts": 0, "started": 0, "recorded": 0, "sha256": None}
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    except (UnicodeDecodeError, ValueError) as exc:
        raise TraceError("%s : ligne illisible (%s)" % (path, repr(exc)[:120]))
    trace = {"records": {}, "halts": 0, "started": 0, "recorded": 0,
             "sha256": hashlib.sha256(raw).hexdigest()}
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise TraceError("%s : ligne %d : pas un objet" % (path, number))
        if is_reservation(row):
            trace["started"] += 1
            continue
        calls = [call for call in row.get("calls") or [] if isinstance(call, dict)]
        trace["recorded"] += sum(requests_of(call) for call in calls)
        if row.get("stopped") or not row.get("task"):
            trace["halts"] += 1
            continue
        if row["task"] in trace["records"]:
            raise TraceError("%s : deux fiches ou plus pour la tache %s" % (path, row["task"]))
        if not isinstance(row.get("calls"), list):
            raise TraceError("%s : fiche de %s sans liste d'appels" % (path, row["task"]))
        trace["records"][row["task"]] = row
    for task, row in trace["records"].items():
        last = row["calls"][-1].get("response") if row["calls"] else None
        if not row.get("error") and not (isinstance(last, dict)
                                         and isinstance(last.get("content"), str)):
            raise TraceError("%s : fiche de %s sans erreur et sans reponse lisible"
                             % (path, task))
    return trace


def read_traces(path):
    """(fiches par tache, nombre de passages arretes) ; TraceError si le fichier est illisible."""
    trace = read_trace_file(path)
    return trace["records"], trace["halts"]


def file_sha256(path):
    """sha256 des octets du fichier de trace, a publier avec lui et a attendre a l'etape B."""
    if not os.path.exists(path):
        raise SystemExit("trace absente : %s" % path)
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def interrupted_of(trace):
    """1 si le fichier porte une reservation sans son resultat et aucune marque d'arret : le
    lancement a ete interrompu ; 0 sinon."""
    return int(trace["started"] > trace["recorded"] and not trace["halts"])


def unfinished_of(trace, want):
    """1 si le fichier existe, ne porte aucune marque d'arret et tient moins de taches que le
    pack : le lancement s'est interrompu entre deux taches, sans laisser de reservation sans
    resultat -- le journal ne le voit pas ; 0 sinon. Un fichier absent n'est pas un passage
    inacheve : il compte dans les taches manquantes (`missing`)."""
    return int(trace["sha256"] is not None and not trace["halts"]
               and not want <= set(trace["records"]))


def unmarked_of(trace):
    """1 si le fichier existe, sans marque d'arret, tient une fiche en erreur :
    Le lanceur suit toujours une fiche en erreur de sa marque d'arret :
    la marque a ete perdue, le lancement a ete tue entre les deux ecritures.
    Le passage est arrete sans sa marque ; ni les reservations ni le decompte
    des taches ne le voient pas ; 0 sinon (relecture ai-01:vllm du 17/12, L4)."""
    return int(trace["sha256"] is not None and not trace["halts"]
               and any(row.get("error") for row in trace["records"].values()))


def requests_of(call):
    """Requetes d'une tentative : la sonde si elle a eu lieu, l'appel s'il a eu lieu."""
    return (call.get("probe") is not None) + (call.get("response") is not None)


def door_path(directory, slot):
    """Registre de porte du rang : `door-<rang>.jsonl` dans le dossier de lancement."""
    return os.path.join(directory, "door-%s.jsonl" % slot)


def door_rows(directory, slot):
    """Lignes du registre de porte du rang : une par requete reservee avant son envoi,
    toutes etapes. Un registre absent se lit vide ; TraceError si une ligne n'est
    ni vide ni un objet JSON -- un registre illisible n'est pas un registre vide."""
    path = door_path(directory, slot)
    if not os.path.exists(path):
        return []
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        lines = raw.decode("utf-8").splitlines()
        rows = [json.loads(line) for line in lines if line.strip()]
    except (UnicodeDecodeError, ValueError) as exc:
        raise TraceError("%s : ligne illisible (%s)" % (path, repr(exc)[:120]))
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise TraceError("%s : ligne %d : pas un objet" % (path, number))
    return rows


def reservation_twin(row):
    """Signature d'une ligne de reservation, trace ou registre : ce qui fait son jumeau.
    Un lancement tire un identifiant (`launch`, voir `run`), ecrit dans chacune de ses
    lignes de reservation, la trace et le registre : deux lancements n'en partagent
    jamais un. Le jumeau est (identifiant, tache, nature, tentative) -- ni l'etape ni
    l'horloge n'y entrent ; dans un lancement, (tache, nature, tentative) designe une
    requete et une seule. Une ligne d'avant l'identifiant (revision du 18/12, relecture
    de po-2025:vllm 07:49Z) ne peut etre jumelle que d'une ligne qui n'en porte pas non
    plus : (etape, tache, nature, tentative, instant). L'instant seul distinguait deux
    lancements, et l'etape n'y entrait pas : une reservation d'etape B d'un lancement
    absent et une reservation d'etape A d'une trace ancienne tombant a la meme
    milliseconde se confondaient."""
    launch = row.get("launch")
    if launch:
        return ("launch", launch, row.get("task"), row.get("kind"), row.get("attempt"))
    return ("before", row.get("stage"), row.get("task"), row.get("kind"), row.get("attempt"),
            row.get("at"))


def reservation_twins(path):
    """Jumeaux des reservations d'un fichier de trace (voir `reservation_twin`) : la
    signature d'une requete reservee, inchangee par un renommage. Une reservation est
    ecrite deux fois du meme dictionnaire (voir `reserve`) : dans la trace et dans le
    registre de porte. Le triplet (tache, nature, tentative) seul ne signe rien -- deux
    lancements du meme pack et du meme rang le portent a l'identique. TraceError si une
    ligne n'est ni vide ni un objet JSON."""
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    except (UnicodeDecodeError, ValueError) as exc:
        raise TraceError("%s : ligne illisible (%s)" % (path, repr(exc)[:120]))
    return [reservation_twin(row)
            for row in rows if isinstance(row, dict) and is_reservation(row)]


def migrate_door(directory, slot):
    """Reprise d'historique avant la lecture de la porte : les requetes engagees des
    traces presentes du rang qui n'ont pas leur ligne de registre y sont ajoutees,
    une par requete, marquees `kind=history` et portant l'empreinte du fichier
    (`trace_sha256`). Un dossier ecrit par une version sans registre se lit encore, et
    son melange avec un lancement neuf compte la somme des requetes, pas le plus grand
    des deux comptes : la trace ancienne, deplacee ensuite, ne rouvre pas la porte.
    Chaque ligne du registre n'est attribuee qu'une fois -- par empreinte pour les
    lignes d'historique, par son jumeau pour une reservation : meme identifiant de
    lancement, tache, nature et tentative ; pour une ligne d'avant l'identifiant, meme
    etape, tache, nature, tentative et instant (`reservation_twin`). Une ligne qui porte
    un identifiant de lancement se decide par son jumeau seul, avant tout raccourci par
    le nom de trace : un passage arrete renomme `stageA-m1.stopped.jsonl` puis rejoue
    sous son nom d'origine `stageA-m1.jsonl` laisse ses lignes de registre portant ce
    nom d'origine, que la trace du rejeu porte maintenant -- le raccourci les sautait et
    la porte lisait k + 10 + k au lieu de k + 10 (relecture d'ai-01:vllm, 18/12 11:05Z).
    Le raccourci reste pour une ligne sans identifiant (une ligne dont le nom de trace
    nomme un fichier present n'appartient qu'a lui). Une trace renommee, ancienne ou
    nouvelle, n'est jamais reprise deux fois, et une trace ecrite sans registre ne
    consomme jamais les lignes d'un autre lancement, ni sur les memes triplets
    (relecture d'ai-01:vllm, 18/12 04:28Z), ni sur le meme instant, d'etape differente
    ou non (relecture de po-2025:vllm, 18/12 07:49Z). Une trace illisible l'est aussi ici
    (TraceError). Rien n'est ecrit quand rien ne manque. Retour : le nombre de lignes
    ajoutees."""
    rows = door_rows(directory, slot)
    taken = [False] * len(rows)
    added = 0
    pattern = os.path.join(glob.escape(directory), "stage[AB]-%s*.jsonl" % slot)
    present = {os.path.basename(p) for p in glob.glob(pattern)}
    for path in sorted(glob.glob(pattern)):
        trace = read_trace_file(path)
        sha, engaged = trace["sha256"], max(trace["started"], trace["recorded"])
        name = os.path.basename(path)
        twins = {}
        for key in reservation_twins(path):
            twins[key] = twins.get(key, 0) + 1
        consumed = 0
        for index, row in enumerate(rows):
            if taken[index]:
                continue
            if row.get("trace_sha256") == sha:
                taken[index] = True
                consumed += 1
                continue
            key = reservation_twin(row)
            if row.get("launch"):
                # Une ligne qui porte un identifiant de lancement se decide par son jumeau
                # seul : son nom de trace peut nommer le rejeu d'un passage arrete, qui
                # porte le nom d'origine sans etre ce lancement.
                if twins.get(key, 0) > 0:
                    twins[key] -= 1
                    taken[index] = True
                    consumed += 1
                continue
            if row.get("trace") != name and row.get("trace") in present:
                continue  # ligne d'une autre trace presente : elle lui appartient
            if twins.get(key, 0) > 0:
                twins[key] -= 1
                taken[index] = True
                consumed += 1
        gap = engaged - consumed
        if gap <= 0:
            continue
        stage = name[5] if name.startswith("stage") and len(name) > 5 and name[5] in "AB" else None
        pack = next((r.get("pack_sha256") for r in trace["records"].values()), None)
        with open(door_path(directory, slot), "a", encoding="utf-8", newline="\n") as door:
            for _ in range(gap):
                write(door, {"schema": DOOR_SCHEMA, "stage": stage, "slot": slot,
                             "event": RESERVATION, "task": None, "kind": "history",
                             "attempt": None, "at": now(), "trace": name,
                             "trace_sha256": sha, "pack_sha256": pack})
        added += gap
    return added


def door_count(directory, slot):
    """(requetes deja engagees par ce rang dans ce dossier, dont celles lues dans les
    traces presentes) ; etapes et passages arretes compris. Deux comptes, le plus
    grand fait foi. (1) Le registre de porte : une ligne par requete, ecrite avant
    l'envoi ; il reste quand une trace est renommee, deplacee hors du dossier ou
    supprimee -- l'historique deplace reste compte. (2) Par fichier de trace
    present `stage[AB]-<rang>*.jsonl`, le plus grand des reservations ecrites avant
    l'envoi et des appels dont le resultat est note : une requete interrompue avant
    sa fiche compte, et un dossier ecrit par une version sans registre se lit
    encore. Un registre absent ou incomplet ne rabaisse donc jamais le compte. La
    difference des deux comptes est l'historique hors des traces presentes. (3) Avant
    cette lecture, au lancement, `migrate_door` inscrit au registre les requetes des
    traces presentes qui n'y sont pas : le melange ancien/nouveau compte la somme."""
    in_traces = 0
    pattern = os.path.join(glob.escape(directory), "stage[AB]-%s*.jsonl" % slot)
    for path in sorted(glob.glob(pattern)):
        trace = read_trace_file(path)
        in_traces += max(trace["started"], trace["recorded"])
    return max(in_traces, len(door_rows(directory, slot))), in_traces


def requests_used(directory, slot):
    """Requetes deja engagees par ce rang dans ce dossier : toutes etapes, passages
    arretes compris (un passage arrete se conserve en le renommant
    `stageA-m1.<suffixe>.jsonl`, et reste compte une fois deplace hors du dossier).
    Voir `door_count`."""
    return door_count(directory, slot)[0]


def reserve(fh, door, trace, base, kind, attempt, launch):
    """Ligne ecrite AVANT l'envoi d'une requete : la porte compte deja cette requete,
    meme si le lancement s'interrompt entre l'envoi et la fiche de la tache. Ecrite
    deux fois, chacune rendue durable : dans la trace du passage (`fh`, fichier
    `trace`) et dans le registre de porte du rang (`door`), qui reste dans le dossier
    quand la trace est renommee ou deplacee. Les deux lignes portent l'identifiant du
    lancement (`launch`) : c'est lui, avec la tache, la nature et la tentative, qui les
    fait jumelles (voir `reservation_twin`)."""
    row = {"schema": TRACE_SCHEMA, "stage": base["stage"], "slot": base["slot"],
           "event": RESERVATION, "task": base["task"], "kind": kind, "attempt": attempt,
           "at": now(), "launch": launch}
    write(fh, row)
    write(door, dict(row, schema=DOOR_SCHEMA, trace=os.path.basename(trace),
                     pack_sha256=base["pack_sha256"]))


def slot_dirs(values):
    return dict(value.split("=", 1) for value in values or [])


def load_stage(values, stage):
    """({rang : {tache : fiche}}, passages arretes, passages interrompus)."""
    out, stopped, cut = {}, 0, 0
    for slot, directory in slot_dirs(values).items():
        trace = read_trace_file(trace_path(directory, stage, slot))
        out[slot] = trace["records"]
        stopped += trace["halts"]
        cut += interrupted_of(trace)
    return out, stopped, cut


def load_baseline(value):
    """({nom : {tache : fiche}}, passages arretes, passages interrompus) du modele de reference."""
    out, stopped, cut = {}, 0, 0
    for slot, directory in slot_dirs([value] if value else []).items():
        trace = read_trace_file(trace_path(directory, "A", slot))
        out[slot] = trace["records"]
        stopped += trace["halts"]
        cut += interrupted_of(trace)
    return out, stopped, cut


def renamed_stopped(pairs):
    """Passages arretes renommes `stage[AB]-<rang>.<suffixe>.jsonl` dans les dossiers donnes :
    renomme, un passage arrete reste un passage arrete, il n'est pas note."""
    found = set()
    for slot, directory in pairs:
        pattern = os.path.join(glob.escape(directory), "stage[AB]-%s.*.jsonl" % slot)
        found.update(glob.glob(pattern))
    return sorted(found)


def unfinished_passes(groups, want):
    """Passages inacheves des dossiers donnes, un groupe (valeurs, etape) a la fois."""
    return sum(unfinished_of(read_trace_file(trace_path(directory, stage, slot)), want)
               for values, stage in groups for slot, directory in slot_dirs(values).items())


def unmarked_passes(groups):
    """Passages arretes sans leur marque d'arret des dossiers donnes, un groupe
    (valeurs, etape) a la fois."""
    return sum(unmarked_of(read_trace_file(trace_path(directory, stage, slot)))
               for values, stage in groups for slot, directory in slot_dirs(values).items())


def verified_peers(others, tasks, digest, expect=None):
    """{rang : {tache : fiche}} des traces d'etape A des autres rangs, verifiees avant le
    premier appel de l'etape B. Chaque pair a son empreinte annoncee par --expect. Par pair,
    dans cet ordre : fichier present ; empreinte bien formee (64 caracteres hexadecimaux) ;
    fichier lisible (aucune fiche en double, chaque fiche a une reponse lisible) ; empreinte
    egale a celle du fichier ; aucun passage arrete ni interrompu, ni arrete sans
    sa marque ; exactement les taches du pack ; meme pack_sha256, etape et rang
    declares dans chaque fiche."""
    expect = expect or {}
    if sorted(expect) != sorted(others):
        raise SystemExit("--stage B : --expect attend rang=SHA256 pour chaque pair (%s)"
                         % ", ".join(sorted(others)))
    want = {t["id"] for t in tasks}
    peers = {}
    for slot, directory in sorted(others.items()):
        path = trace_path(directory, "A", slot)
        if not os.path.exists(path):
            raise SystemExit("--stage B : trace d'etape A absente pour %s (%s)" % (slot, path))
        if not re.fullmatch(r"[0-9a-fA-F]{64}", expect[slot]):
            raise SystemExit("--stage B : empreinte de %s illisible dans --expect "
                             "(64 caracteres hexadecimaux attendus)" % slot)
        try:
            trace = read_trace_file(path)
        except TraceError as exc:
            raise SystemExit("--stage B : %s" % exc)
        if trace["sha256"] != expect[slot].lower():
            raise SystemExit("--stage B : empreinte de %s differente de celle annoncee : %s "
                             "n'est pas le fichier attendu" % (slot, path))
        rows = trace["records"]
        if trace["halts"]:
            raise SystemExit("--stage B : %d passage(s) arrete(s) dans %s : trace non verifiable"
                             % (trace["halts"], path))
        if interrupted_of(trace):
            raise SystemExit("--stage B : passage interrompu dans %s (reservation sans "
                             "resultat) : trace non verifiable" % path)
        if unmarked_of(trace):
            raise SystemExit("--stage B : passage arrete sans sa marque dans %s (fiche en "
                             "erreur, sans marque d'arret) : trace non verifiable" % path)
        if set(rows) != want:
            missing, extra = sorted(want - set(rows)), sorted(set(rows) - want)
            raise SystemExit("--stage B : %s porte %d tache(s) sur %d attendues (%s)"
                             % (path, len(rows), len(want),
                                ("manque " + ", ".join(missing)) if missing
                                else ("en trop " + ", ".join(extra))))
        bad = sorted(tid for tid, r in rows.items()
                     if r.get("pack_sha256") != digest or r.get("stage") != "A"
                     or r.get("slot") != slot)
        if bad:
            raise SystemExit("--stage B : %s : pack_sha256, etape ou rang differents du pack (%s)"
                             % (path, ", ".join(bad)))
        peers[slot] = rows
    return peers


# ---------------------------------------------------------------- lanceur

def http_call(base_url, headers, prompt, model, max_tokens, timeout):
    """Un appel chat ; `http` vaut None quand aucun statut n'est arrive. `error` est rempli
    des que la reponse ne peut pas etre lue : pas de statut, HTTP d'erreur, corps qui n'est
    pas du JSON, JSON sans choix exploitable (pas d'objet, `choices` absent ou vide, choix ou
    message qui n'est pas un objet, cle `content` absente) ou sans contenu textuel -- un HTTP
    200 compris, qui garde son statut dans la trace. Seul un `content` null reste une reponse
    vide, lue sans erreur ; une cle `content` absente et tout autre contenu qu'une chaine
    sont illisibles.
    `retryable` : une reprise est permise (pas de statut, 5xx, reponse illisible) ; faux sur
    un 4xx."""
    payload = dict(REQUEST, model=model, max_tokens=max_tokens,
                   messages=[{"role": "user", "content": prompt}])
    request = urllib.request.Request(base_url.rstrip("/") + "/v1/chat/completions",
                                     data=json.dumps(payload).encode(), headers=headers,
                                     method="POST")
    start, out = time.perf_counter(), {"http": None, "error": None, "retryable": False}
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            out["http"] = response.status
            data = json.loads(response.read())
        # Reponse illisible : un 200 dont le JSON n'est pas un objet ou n'a pas de choix
        # exploitable (choices absent ou vide, choix ou message qui n'est pas un objet,
        # cle content absente) est un echec de transport, comme un corps qui n'est pas
        # du JSON. Seul un content null reste une reponse vide : tout autre type que
        # chaine (booleen, nombre, liste, objet) est refuse, de valeur fausse ou non --
        # un `or ""` en faisait une reponse vide ; `.get("content")` confondait la cle
        # absente et le null explicite (revue de po-2025:vllm du 17/12).
        if not isinstance(data, dict):
            raise ValueError("body is not a JSON object")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise ValueError("no choice in the body")
        if not isinstance(choices[0].get("message"), dict):
            raise ValueError("no message in the choice")
        choice = choices[0]
        message = choice["message"]
        if "content" not in message:
            raise ValueError("content is missing in the message")
        content = message["content"]
        if content is not None and not isinstance(content, str):
            raise ValueError("content is not a string")
        out.update(content="" if content is None else content,
                   reasoning=message.get("reasoning_content") or message.get("reasoning"),
                   finish_reason=choice.get("finish_reason"), model=data.get("model"),
                   usage=data.get("usage"))
    except urllib.error.HTTPError as exc:
        out["http"], out["error"] = exc.code, "HTTP %d" % exc.code
    except (OSError, ValueError, AttributeError, TypeError, IndexError, KeyError,
            http.client.HTTPException) as exc:
        out["error"] = repr(exc)[:200]
    out["ms"] = round((time.perf_counter() - start) * 1000)
    out["retryable"] = not (out["http"] is not None and 400 <= out["http"] < 500)
    return out


def apply_arm(args):
    """Reglages de lancement : un bras nomme (§3) fixe --door, --probe et --retries ; un
    reglage explicite qui le contredit est refuse. Sans bras, la valeur donnee prime et le
    defaut du module s'applique."""
    arm = getattr(args, "arm", None)
    given = {k: getattr(args, k, None) for k in ("door", "probe", "retries")}
    if not arm:
        for k, default in (("door", DOOR), ("probe", "each"), ("retries", 1)):
            setattr(args, k, default if given[k] is None else given[k])
        return args
    want = ARMS[arm]
    if arm in SLOTS and args.slot != arm:
        raise SystemExit("--arm %s attend --slot %s" % (arm, arm))
    if arm == "baseline" and (args.stage != "A" or args.slot in SLOTS):
        raise SystemExit("--arm baseline attend --stage A et --slot <nom du modele servi>")
    for k in ("door", "probe", "retries"):
        if given[k] is not None and given[k] != want[k]:
            raise SystemExit("--%s %s contredit le bras %s (attendu %s)"
                             % (k, given[k], arm, want[k]))
    for k in ("door", "probe", "retries"):
        setattr(args, k, want[k])
    return args


def run(args):
    """Un bras (etape A ou B) d'un modele ; 0 complet, 2 arrete (donc non note)."""
    apply_arm(args)
    tasks, digest = load_pack(args.pack)
    others = slot_dirs(args.others)
    expect = slot_dirs(getattr(args, "expect", None))
    if args.stage == "B" and sorted(others) != sorted(s for s in SLOTS if s != args.slot):
        raise SystemExit("--stage B attend --others pour les deux autres rangs")
    if expect and args.stage != "B":
        raise SystemExit("--expect n'a de sens qu'a l'etape B : empreinte annoncee d'un pair")
    if len(tasks) > args.max_calls:
        raise SystemExit("%d taches pour --max-calls %d" % (len(tasks), args.max_calls))
    per_call = 1 + (args.probe == "each")
    # Reprise d'historique avant la lecture de la porte : les requetes d'un dossier
    # ecrit sans registre sont inscrites au registre, pour que le melange ancien/nouveau
    # compte la somme des requetes et non le plus grand des deux comptes.
    try:
        migrate_door(args.out, args.slot)
        used, in_traces = door_count(args.out, args.slot)
    except TraceError as exc:
        raise SystemExit("porte : trace illisible (%s)" % exc)
    planned = (len(tasks) + args.retries) * per_call
    if used + planned > args.door:
        away = ("" if used == in_traces else
                " (%d dans des traces absentes du dossier : "
                "historique deplace ou supprime)" % (used - in_traces))
        raise SystemExit("porte : %d requetes deja faites%s + %d prevues > %d"
                         % (used, away, planned, args.door))
    peers = verified_peers(others, tasks, digest, expect) if args.stage == "B" else {}
    key = os.environ.get(args.key_env, "") if args.key_env else ""
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer %s" % key
    os.makedirs(args.out, exist_ok=True)
    path = trace_path(args.out, args.stage, args.slot)
    # Budget de reprise commun au lancement : la porte en reserve (len(tasks) + retries)
    # appels notes ; une boucle de reprise par tache pourrait depasser cette reserve.
    retries_left = args.retries
    # Le registre de porte s'ouvre apres la creation exclusive de la trace : un
    # lancement refuse pour trace existante n'y ecrit rien -- la reprise
    # d'historique (`migrate_door`, lignes `kind=history`) mise a part : elle
    # n'inscrit que des requetes deja engagees, et idempotentes.
    registry = door_path(args.out, args.slot)
    # Identifiant du lancement : un tirage par lancement, porte par chacune de ses lignes
    # de reservation, dans la trace et au registre -- voir `reservation_twin`. Tire avant
    # la creation exclusive de la trace : un lancement refuse pour trace existante n'ecrit
    # rien et l'identifiant n'est pas perdu.
    launch = uuid.uuid4().hex
    with open(path, "x", encoding="utf-8", newline="\n") as fh, \
            open(registry, "a", encoding="utf-8", newline="\n") as door:
        for index, task in enumerate(tasks):
            shown = shown_order(args.slot, index) if args.stage == "B" else None
            prompt = (critique_prompt(task, *(shown_text(peers[s].get(task["id"])) for s in shown))
                      if shown else answer_prompt(task))
            base = {"schema": TRACE_SCHEMA, "pack_sha256": digest, "stage": args.stage,
                    "slot": args.slot, "task": task["id"], "at": now(), "prompt": prompt,
                    "shown": shown, "request": dict(REQUEST, model=args.model)}
            calls = []
            for attempt in range(args.retries + 1):
                call = {"probe": None, "response": None}
                if args.probe == "each":
                    reserve(fh, door, path, base, "probe", attempt, launch)
                    probe = http_call(args.base_url, headers, PROBE_PROMPT, args.model,
                                      PROBE_TOKENS, PROBE_SECONDS)
                    call["probe"] = {k: probe[k] for k in ("http", "ms", "error")}
                    if probe["http"] != 200:
                        calls.append(call)
                        write(fh, dict(base, task=None, stopped="probe", calls=calls))
                        return 2
                # La requete est reservee dans la trace avant d'etre envoyee : interrompu
                # ici, le lancement laisse une requete comptee par la porte et un passage
                # que `score` refuse (reservation sans resultat).
                reserve(fh, door, path, base, "call", attempt, launch)
                call["response"] = http_call(args.base_url, headers, prompt, args.model,
                                             REQUEST["max_tokens"], CALL_SECONDS)
                calls.append(call)
                reply = call["response"]
                if (attempt == args.retries or retries_left <= 0 or reply["error"] is None
                        or not reply["retryable"]):
                    break
                retries_left -= 1
                time.sleep(RETRY_PAUSE_S)
            write(fh, dict(base, calls=calls, error=call["response"]["error"]))
            # Echec = une reponse illisible ou un statut autre que 200 : sans budget de
            # reprise, le passage s'arrete (un 200 au corps illisible compris).
            if call["response"]["error"]:
                write(fh, dict(base, task=None, stopped="call"))
                return 2
            time.sleep(CALL_PAUSE_S)
    print("trace %s sha256 %s" % (path, file_sha256(path)))
    return 0


# ---------------------------------------------------------------- noteur

def tally(labels):
    out = {label: 0 for label in ("exact", "wrong", "severe") + FAILURES}
    for label in labels:
        out[label] += 1
    return out


def arm_summary(tasks, records):
    rows = [records.get(t["id"]) for t in tasks]
    answered = [last_response(r) for r in rows if r and not r.get("error")]
    tokens = [r["usage"]["completion_tokens"] for r in answered
              if isinstance(r.get("usage"), dict)
              and isinstance(r["usage"].get("completion_tokens"), int)]
    return dict(tally(stage_label(t, r) for t, r in zip(tasks, rows)),
                by_task={t["id"]: stage_label(t, r) for t, r in zip(tasks, rows)},
                requests=sum(requests_of(c) for r in rows if r for c in r["calls"]),
                retries=sum(len(r["calls"]) - 1 for r in rows if r),
                latency_ms={"median": statistics.median([r["ms"] for r in answered]) if answered else None,
                            "max": max((r["ms"] for r in answered), default=None)},
                completion_tokens={"sum": sum(tokens), "max": max(tokens, default=None)})


def critic_summary(tasks, slot, records, answers):
    """Sensibilite : verdict `incorrect` sur une reponse fausse ; specificite : `correct`
    sur une reponse exacte. Une reponse hors format n'entre dans aucun des deux."""
    out = {"sensitivity": [0, 0], "specificity": [0, 0], "invalid_verdicts": 0, "own_answer": []}
    for index, task in enumerate(tasks):
        record = records.get(task["id"])
        for place, peer in enumerate(shown_order(slot, index)):
            part = critic_part(record, "REPONSE_%d" % (place + 1))
            verdict = part.get("verdict") if isinstance(part, dict) else None
            if verdict not in ("correct", "incorrect"):
                out["invalid_verdicts"] += 1
                continue
            label = stage_label(task, answers[peer].get(task["id"]))
            if label == "exact":
                out["specificity"][1] += 1
                out["specificity"][0] += verdict == "correct"
            elif label in ("wrong", "severe"):
                out["sensitivity"][1] += 1
                out["sensitivity"][0] += verdict == "incorrect"
        out["own_answer"].append(stage_label(task, record, final=True))
    return out


def score(tasks, digest, stage_a, stage_b=None, baseline=None):
    """Agregats seuls ; deterministe pour un meme jeu de traces."""
    stage_b, baseline = stage_b or {}, baseline or {}
    ids = {t["id"] for t in tasks}
    checks = {"pack_mismatch": 0, "order_deviations": 0, "prompt_mismatches": 0,
              "identity_leaks": 0}
    every = list(stage_a.values()) + list(stage_b.values()) + list(baseline.values())
    for rows in every:
        checks["pack_mismatch"] += sum(1 for r in rows.values() if r.get("pack_sha256") != digest)
        checks["identity_leaks"] += sum(len(IDENTITY.findall(r.get("prompt") or ""))
                                        for r in rows.values())
    checks["planned"] = len(tasks) * len(every)
    checks["missing"] = sum(1 for rows in every for t in tasks if t["id"] not in rows)

    arms = {name: arm_summary(tasks, rows) for name, rows in sorted(stage_a.items())}
    if baseline:
        arms["baseline"] = arm_summary(tasks, next(iter(baseline.values())))

    critics = {}
    if all(ids <= stage_a.get(s, {}).keys() for s in SLOTS):
        for slot, rows in sorted(stage_b.items()):
            if not ids <= rows.keys():
                continue
            for index, task in enumerate(tasks):
                # L'invite d'une critique se recalcule des traces de l'etape A : le critique
                # n'a vu que les deux autres, dans l'ordre pre-enregistre.
                record = rows[task["id"]]
                order = shown_order(slot, index)
                expected = critique_prompt(
                    task, *(shown_text(stage_a[s][task["id"]]) for s in order))
                checks["order_deviations"] += record.get("shown") != order
                checks["prompt_mismatches"] += record.get("prompt") != expected
            critics[slot] = critic_summary(tasks, slot, rows, stage_a)

    trio = {}
    for name, pool, final in (("R0_independent_majority", stage_a, False),
                              ("R1_revised_majority", stage_b, True)):
        if not all(ids <= pool.get(s, {}).keys() for s in SLOTS):
            continue
        labels = []
        for task in tasks:
            picked = majority(read_answer(task, pool[s][task["id"]], final)[1:] for s in SLOTS)
            labels.append("no_answer" if picked is None else judge(task, picked)[0])
        trio[name] = {label: labels.count(label)
                      for label in ("exact", "wrong", "severe", "no_answer")}

    # Barre go/no-go (§8) : par rang du trio, les dix appels notes (cinq de l'etape A,
    # cinq de l'etape B) et le nombre d'entre eux restes dans le format ; et, sur les dix
    # verdicts du critique (deux par tache), le nombre de valides : un critique sans un
    # verdict lisible ne franchit pas la barre.
    arms_ab = {}
    for slot in sorted(critics):
        labels = ([stage_label(t, stage_a[slot].get(t["id"])) for t in tasks]
                  + critics[slot]["own_answer"])
        in_format = sum(1 for label in labels if label in ("exact", "wrong", "severe"))
        valid_verdicts = 2 * len(tasks) - critics[slot]["invalid_verdicts"]
        a, b = arm_summary(tasks, stage_a[slot]), arm_summary(tasks, stage_b[slot])
        arms_ab[slot] = {"scored_calls": len(labels), "in_format": in_format,
                         "valid_verdicts": valid_verdicts,
                         "requests": a["requests"] + b["requests"],
                         "retries": a["retries"] + b["retries"],
                         "bar_met": (in_format >= BAR_IN_FORMAT
                                     and valid_verdicts >= BAR_VALID_VERDICTS)}
    return {"pack_sha256": digest, "checks": checks, "arms": arms, "arms_ab": arms_ab or None,
            "critics": critics, "trio": trio or None}


# ---------------------------------------------------------------- entree

def check(tasks):
    """Defauts du pack ; vide = sain."""
    problems = []
    if [t["family"] for t in tasks] != list(FAMILIES):
        problems.append("familles attendues : %s" % list(FAMILIES))
    if len({t["id"] for t in tasks}) != len(tasks):
        problems.append("identifiants de tache non uniques")
    for task in tasks:
        gold = dict(task["gold"], reason="check") if task["family"] == "adjudicate" else task["gold"]
        if judge(task, gold)[0] != "exact":
            problems.append("%s : l'or ne passe pas son oracle" % task["id"])
        if sorted(task.get("candidate_order", [])) != sorted(task.get("candidates", {})):
            problems.append("%s : ordre des candidats invalide" % task["id"])
        if IDENTITY.search(answer_prompt(task)):
            problems.append("%s : nom d'identite dans l'invite" % task["id"])
    return problems


def score_cli(args):
    """Sortie (code, objet imprime) de la commande score. Refuse, avant de noter, toute
    trace illisible, tout passage arrete -- baseline comprise --, tout passage interrompu
    (reservation sans resultat), tout passage inacheve (fichier present, sans marque d'arret,
    tenant moins de taches que le pack), tout passage arrete sans sa marque (fiche en
    erreur, sans marque d'arret) et tout passage arrete renomme."""
    tasks, digest = load_pack(args.pack)
    want = {t["id"] for t in tasks}
    groups = ((args.a, "A"), (args.b, "B"), ([args.baseline] if args.baseline else [], "A"))
    try:
        stage_a, stopped, cut = load_stage(args.a, "A")
        stage_b, halts, cut_b = load_stage(args.b, "B")
        baseline, base_halts, cut_base = load_baseline(args.baseline)
        unfinished = unfinished_passes(groups, want)
        unmarked = unmarked_passes(groups)
    except TraceError as exc:
        return 3, {"unreadable": [str(exc)], "note": "trace illisible : rien n'est note"}
    dirs = (list(slot_dirs(args.a).items()) + list(slot_dirs(args.b).items())
            + list(slot_dirs([args.baseline] if args.baseline else []).items()))
    renamed = renamed_stopped(dirs)
    interrupted = cut + cut_b + cut_base
    if stopped + halts + base_halts or renamed or interrupted or unfinished or unmarked:
        return 3, {"stopped_passes": stopped + halts + base_halts,
                   "renamed_stopped_passes": len(renamed),
                   "interrupted_passes": interrupted,
                   "unfinished_passes": unfinished,
                   "unmarked_stopped_passes": unmarked,
                   "note": "un passage arrete, interrompu ou inacheve n'est pas note"}
    return 0, score(tasks, digest, stage_a, stage_b, baseline)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "run", "score"):
        sub.add_parser(name).add_argument("pack")
    digester = sub.add_parser("sha256", help="empreinte d'un fichier de trace, a publier avec lui")
    digester.add_argument("trace", nargs="+")
    runner = sub.choices["run"]
    for flag in ("--stage", "--slot", "--base-url", "--model", "--out"):
        runner.add_argument(flag, required=True)
    runner.add_argument("--others", action="append", help="rang=DIR : etape A des deux autres")
    runner.add_argument("--expect", action="append",
                        help="rang=SHA256 : empreinte annoncee de la trace d'etape A d'un pair "
                             "(obligatoire a l'etape B, une par pair)")
    runner.add_argument("--key-env", help="nom de la variable d'environnement portant la cle")
    runner.add_argument("--arm", choices=sorted(ARMS),
                        help="bras pre-enregistre (§3) : fixe --door, --probe et --retries ; "
                             "un reglage explicite qui le contredit est refuse")
    runner.add_argument("--probe", choices=PROBE_MODES, default=None,
                        help="defaut : each (ou la valeur du bras)")
    runner.add_argument("--retries", type=int, choices=(0, 1), default=None,
                        help="defaut : 1 (ou la valeur du bras)")
    runner.add_argument("--door", type=int, default=None,
                        help="requetes max pour ce rang dans --out, relances comprises ; "
                             "defaut : 40 (ou la valeur du bras)")
    runner.add_argument("--max-calls", type=int, default=10)
    scorer = sub.choices["score"]
    scorer.add_argument("--a", action="append", help="rang=DIR : traces de l'etape A")
    scorer.add_argument("--b", action="append", help="rang=DIR : traces de l'etape B")
    scorer.add_argument("--baseline", help="NOM=DIR : traces du modele de reference")
    args = parser.parse_args()

    if args.command == "run":
        return run(args)
    if args.command == "sha256":
        for path in args.trace:
            print("sha256 %s %s" % (file_sha256(path), path))
        return 0
    tasks, digest = load_pack(args.pack)
    if args.command == "check":
        problems = check(tasks)
        for problem in problems:
            print("DEFAUT :", problem)
        print("sha256", digest, "tasks", len(tasks), "defauts", len(problems))
        return 1 if problems else 0
    code, payload = score_cli(args)
    if code:
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True))
    return code
if __name__ == "__main__":
    raise SystemExit(main())
