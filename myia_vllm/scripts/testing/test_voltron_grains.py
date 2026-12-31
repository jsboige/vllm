#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests du lanceur de grains ``voltron_grains.py`` (hors ligne : rien n'est
appelé, rien n'est lu hors d'un dossier temporaire et des fichiers du dépôt).

    python -I -X utf8 myia_vllm/scripts/testing/test_voltron_grains.py

Couvre :
  1. le fichier de grain : clés fermées, nom, plafond d'étage, contrat,
     champs, budget, admission, resserrement, dossier (doublon, --only) ;
  2. le resserrement : segment (dernier, premier, tous), lignes, digest ;
  3. extract : déterministe d'abord, le mini sur les champs manquants
     seulement, le refus d'une valeur prise sur une autre ligne (#1025),
     d'une paire inversée (#1037), d'une chaîne différente de sa capture ;
  4. classify et numbers : la gate du service relue ici, un appel par élément
     pour numbers, seuls les comptes quittent le siège ;
  5. budget, réveil (empreinte), verrou, sources, admission ;
  6. la trace : les colonnes du ledger de po-2025, une ligne par passe, lue
     par ``read_rows`` de mini_tests ;
  7. la ligne de commande : dry-run par défaut, --send exige --state hors du
     dépôt ;
  8. dérives : le grain boot contre les constantes et la tâche du lecteur,
     les gates de numbers et de classify du lanceur contre celles du service
     (chargé hors ligne, sans moteur ni Docker).

Toute adresse d'un texte d'essai est une adresse de documentation (RFC 5737).
"""
import argparse
import copy
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import types
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
GRAINS = HERE.parents[1] / "configs" / "voltron_grains"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


grains = _load("voltron_grains_under_test", HERE / "voltron_grains.py")
vr = grains.vr
_SERVICE = []                       # the service module, loaded once (see service())


def service():
    """The service module loaded OFFLINE: no server, no engine, no Docker."""
    if not _SERVICE:
        saved = list(sys.path)
        quiet = io.StringIO()
        try:
            env = {"VOLTRON_JOBS_DIR": os.path.join(tempfile.gettempdir(), "vht-grains-test", "jobs"),
                   "VOLTRON_USAGE_PATH": os.path.join(tempfile.gettempdir(), "vht-grains-test", "usage"),
                   "VOLTRON_INBOUND_KEY": "", "ZAI_API_KEY": ""}
            with mock.patch.dict(os.environ, env), redirect_stdout(quiet), redirect_stderr(quiet):
                _SERVICE.append(_load("vht_grains_drift", HERE / "voltron_harness_server.py"))
        finally:
            sys.path[:] = saved
        server = _SERVICE[0]
        server.JOBS_DIR = env["VOLTRON_JOBS_DIR"]
        server.USAGE_PATH = env["VOLTRON_USAGE_PATH"]
        server.INBOUND_KEY = ""
        server.engine_healthy = lambda timeout=2: True
        server.subprocess = types.SimpleNamespace(run=_no_docker)
        server.HUB_KEY = None
        server.run_task = _no_engine
    return _SERVICE[0]


def _no_docker(*args, **kwargs):
    raise AssertionError("a test never launches Docker")


def _no_engine(*args, **kwargs):
    raise AssertionError("a test never asks the engine")


# Un démarrage court : trois champs s'y lisent par regex, un quatrième (commit)
# n'a que sa ligne, le mini le lira.
BOOT = "\n".join([
    "INFO:     [startup.py:42] vLLM API server version 0.11.2",
    "INFO 07:00:00 [config.py:41] defaulting to use ray for distributed executor",
    "INFO 07:00:00 [config.py:9] git commit ab12cd",
    "INFO 07:00:01 [logger.py:41] Loading weights took 7.21 seconds",
    "INFO 07:00:02 [loader.py:457] Model loading took 3.85 GiB memory and 88.70 seconds",
    "INFO:     Application startup complete.",
    "INFO:     Uvicorn running on http://0.0.0.0:5002 (http://0.0.0.0:5002/docs)",
]) + "\n"
# Les lignes que le grain ``boot`` garde de BOOT (version, commit, chargement).
BOOT_KEPT = "\n".join(BOOT.splitlines()[i] for i in (0, 2, 4))

FIELDS = {
    "version": {"source": r"\bversion\s+\d", "capture": r"version\s+(\S+)"},
    "memory": {"source": "Model loading took", "capture": r"Model loading took ([\d.]+ GiB)"},
    "seconds": {"source": "Model loading took", "capture": r"and ([\d.]+) seconds"},
}


def grain(**over):
    """Un grain extract valide sur le démarrage (version, mémoire, secondes)."""
    base = {
        "name": "boot", "repo": "vllm",
        "source": {"kind": "file", "path": "boot.log"},
        "narrow": [{"lines": {"keep_fields": True}}],
        "contract": {"type": "extract", "fields": ["version", "memory", "seconds"]},
        "fields": copy.deepcopy(FIELDS),
        "max_stage": "b",
        "budget": {"max_tasks": 4, "min_tasks": 1},
        "admission": {"verdict": "PROMOTE", "why": "measured"},
    }
    for key, value in over.items():
        if value is None:
            base.pop(key, None)
        else:
            base[key] = value
    return copy.deepcopy(base)


def with_field(obj, name, source, capture=None):
    """Ajoute un champ au contrat et à ses règles (capture absente = le mini lit)."""
    obj["contract"]["fields"].append(name)
    obj["fields"][name] = ({"source": source} if capture is None
                           else {"source": source, "capture": capture})
    return obj


def opts(**over):
    base = dict(send=True, fetch=False, measure=False, probe=False, ask="missing", force=False,
                show_data=False, lane="test:vllm", source=None, params={}, key_env="",
                base="http://127.0.0.1:5029", timeout=900, metrics="none", stale_lock_min=30.0)
    base.update(over)
    return argparse.Namespace(**base)


class Fake:
    """Une porte vers le service qui répond selon un script et retient les lots.

    Chaque entrée de ``answers`` = les réponses d'un lot, une par élément :
    une chaîne (réponse ok de l'étage a) ou un dict fusionné dans le résultat
    (``ok``, ``stage``, ``detail``…). Une entrée Exception est levée."""

    def __init__(self, answers=(), status=200, metrics_url=None):
        self.answers, self.status, self.metrics_url = list(answers), status, metrics_url
        self.lots, self.caller = [], None

    def tasks(self, shared, items):
        self.lots.append((dict(shared), list(items)))
        answer = self.answers.pop(0) if self.answers else []
        if isinstance(answer, Exception):
            raise answer
        results = []
        for index, spec in enumerate(answer):
            result = {"ok": True, "stage": "a", "answer": "", "turns": 1, "dt_s": 0.2, "detail": ""}
            if isinstance(spec, dict):
                result.update(spec)
            else:
                result["answer"] = spec
            result["item"] = index
            results.append(result)
        return {"status": self.status, "latency_s": 0.2,
                "payload": {"ok": not any(not r["ok"] for r in results), "stage": "batch",
                            "n": len(items), "results": results}}


class _Response:
    """Ce que renvoie un opener : un contexte avec ``status`` et ``read()``."""

    def __init__(self, status, body):
        self.status, self._body = status, body

    def read(self):
        return self._body.encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.state = self.tmp / "state"
        self.folder = self.tmp / "grains"
        self.folder.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def pass_(self, obj, client=None, text=None, fingerprints=None, **over):
        """Une passe de ``obj`` : la source est un fichier du dossier temporaire
        (``text``, BOOT par défaut), sauf un chemin absolu déjà donné."""
        g = copy.deepcopy(obj)
        path = self.tmp / "source.txt"
        source = g.get("source") or {}
        if source.get("kind") == "file" and "path" in source:
            if text is not None or not Path(source["path"]).is_absolute():
                path.write_text(BOOT if text is None else text, encoding="utf-8")
                g["source"]["path"] = str(path)
            else:
                path = Path(source["path"])
        elif text is not None:                         # docker logs, gh api : rendus par un runner
            over.setdefault("fetch", True)
            over["runner"] = lambda argv: text
        args = opts(**over)
        ctx = {"client": client, "state_dir": self.state if args.send else None,
               "fingerprints": fingerprints or {}, "runner": over.pop("runner", grains.default_runner),
               "sha": "0" * 40, "dirty": False}
        return grains.run_pass(grains.validate_grain(g, "test"), path, args, ctx)

    def run_main(self, fake, *flags):
        """``main`` avec une porte factice : (code, lignes JSON des passes, stderr)."""
        door, sha = grains.Door, grains.git_sha
        grains.Door, grains.git_sha = (lambda **kw: fake), (lambda where=None: ("1" * 40, False))
        out, err = io.StringIO(), io.StringIO()
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = grains.main(["run", "--grains", str(self.folder), "--state", str(self.state)]
                                   + list(flags))
        finally:
            grains.Door, grains.git_sha = door, sha
        lines = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
        return code, lines, err.getvalue()

    def main_(self, obj, fake, *flags, text=None):
        """``run`` sur un seul grain écrit dans le dossier : sa source est un
        fichier du dossier temporaire (sauf chemin absolu, ou ``--source``)."""
        obj = copy.deepcopy(obj)
        source = obj.get("source") or {}
        if (source.get("kind") == "file" and "path" in source and "--source" not in flags
                and not Path(source["path"]).is_absolute()):
            obj["source"]["path"] = self.write(BOOT if text is None else text)
        (self.folder / (obj["name"] + ".json")).write_text(json.dumps(obj, ensure_ascii=False),
                                                           encoding="utf-8")
        return self.run_main(fake, *flags)

    def write(self, text, name="other.log"):
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return str(path)


def dead_pid():
    """Le pid d'un processus qui a fini."""
    proc = subprocess.Popen([sys.executable, "-I", "-c", "pass"])
    proc.wait()
    return proc.pid


# ---------------------------------------------------------------- fichier de grain
class TestGrainFile(Base):
    def test_valid(self):
        g = grains.validate_grain(grain(), "t")
        self.assertEqual((g["name"], g["max_stage"], g["budget"]),
                         ("boot", "b", {"max_tasks": 4, "min_tasks": 1}))
        self.assertEqual(g["contract"]["type"], "extract")
        self.assertTrue(g["contract"]["verbatim"])
        self.assertIsNone(g["contract"]["instruction"])
        self.assertEqual(g["source"], {"kind": "file", "path": "boot.log"})
        self.assertEqual(grains.validate_grain(g, "t"), g)      # un grain validé se revalide
        base = grain()
        del base["max_stage"]
        self.assertEqual(grains.validate_grain(base, "t")["max_stage"], "b")

    def test_unknown_key(self):
        with self.assertRaises(grains.GrainError) as cm:
            grains.validate_grain(grain(surprise=1), "t")
        self.assertIn("unknown key", str(cm.exception))

    def test_name_and_caller(self):
        for bad in ("Boot", "", "a b", "x" * 41, "-a", 5):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(grain(name=bad), "t")
        with self.assertRaises(grains.GrainError):
            grains.validate_grain(grain(caller="a b"), "t")
        self.assertEqual(grains.validate_grain(grain(caller="lane:boot"), "t")["caller"], "lane:boot")

    def test_max_stage_never_chain(self):
        for cap in ("chain", "c", "b "):
            with self.assertRaises(grains.GrainError) as cm:
                grains.validate_grain(grain(max_stage=cap), "t")
            self.assertIn("never asks the coordinator", str(cm.exception))
        explicit = grain()
        explicit["max_stage"] = None                    # écrit null : pas le défaut
        with self.assertRaises(grains.GrainError):
            grains.validate_grain(explicit, "t")

    def test_diff_refused(self):
        with self.assertRaises(grains.GrainError) as cm:
            grains.validate_grain(grain(contract={"type": "diff"}, fields=None), "t")
        self.assertIn("diff is not read", str(cm.exception))

    def test_fields_follow_the_contract(self):
        obj = grain()
        obj["fields"] = {name: obj["fields"][name] for name in ("memory", "version", "seconds")}
        with self.assertRaises(grains.GrainError):
            grains.validate_grain(obj, "t")
        obj = grain()
        obj["fields"]["version"]["capture"] = r"version\s+(\S+) \((\S+)\)"
        with self.assertRaises(grains.GrainError) as cm:
            grains.validate_grain(obj, "t")
        self.assertIn("one capturing group", str(cm.exception))
        for broken in (None, {"version": {"source": "("}}, {"version": {"capture": "x"}},
                       {"version": {"source": "a", "extra": 1}}, {"version": "a"}):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(grain(fields=broken), "t")

    def test_source_shapes(self):
        for source in ({"kind": "file", "path": "a", "path_env": "B"}, {"kind": "nope"},
                       {"kind": "docker_logs", "container": "bad name"},
                       {"kind": "docker_logs"},
                       {"kind": "docker_logs", "container": "c", "tail": 0},
                       {"kind": "docker_logs", "container": "c", "tail": 200001},
                       {"kind": "gh_api", "endpoint": "--host=x"}, {"kind": "gh_api"},
                       {"kind": "file"}, {"kind": "file", "path": ""}):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(grain(source=source), "t")
        g = grains.validate_grain(grain(source={"kind": "docker_logs", "container": "c"}), "t")
        self.assertEqual(g["source"], {"kind": "docker_logs", "container": "c"})

    def test_budget(self):
        for budget in ({"max_tasks": 33}, {"max_tasks": 0}, {"min_tasks": 0},
                       {"min_tasks": 5, "max_tasks": 4}, {"max_tasks": True},
                       {"max_tasks": 2.5}, {"extra": 1}):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(grain(budget=budget), "t")
        self.assertEqual(grains.validate_grain(grain(budget=None), "t")["budget"],
                         {"max_tasks": 32, "min_tasks": 1})

    def test_admission(self):
        for admission in (None, {"verdict": "promote"}, {"verdict": "MEASURE", "extra": 1},
                          {"verdict": "PROMOTE", "why": "x" * 601}, "PROMOTE"):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(grain(admission=admission), "t")
        g = grains.validate_grain(grain(admission={"verdict": "REJECT"}), "t")
        self.assertEqual(g["admission"], {"verdict": "REJECT", "why": ""})

    def test_narrow_closed(self):
        digest = {"digest": {"pattern": r"t=(?P<type>\S+)", "count": ["type"]}}
        for obj in (grain(narrow=[digest]),                            # digest hors numbers
                    grain(narrow=[digest, {"lines": {"keep": ["x"]}}]),  # pas le dernier pas
                    grain(narrow=[{"lines": {"context": 1}}]),           # ni keep ni keep_fields
                    grain(narrow=[{"lines": {"keep": []}}]),
                    grain(narrow=[{"lines": {"keep": ["("]}}]),          # regex invalide
                    grain(narrow=[{"lines": {"keep": "x"}}]),
                    grain(narrow=[{"lines": {"context": 9}}]),
                    grain(narrow=[{"segment": {"start": "("}}]),
                    grain(narrow=[{"segment": {"end": "x"}}]),
                    grain(narrow=[{"segment": {"start": "x", "all": "yes"}}]),
                    grain(narrow=[]),
                    grain(narrow=[{"split": {}}]),
                    grain(narrow=[{"lines": {"keep": ["x"]}, "segment": {"start": "x"}}]),
                    grain(narrow=[{}])):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(obj, "t")
        numbers = {"name": "d", "source": {"kind": "file", "path": "x"},
                   "narrow": [{"lines": {"keep": ["x"]}}, digest],
                   "contract": {"type": "numbers", "report_prompt": "R"},
                   "admission": {"verdict": "MEASURE"}}
        for broken in ({"digest": {"pattern": r"t=(?P<type>\S+)", "count": ["turn"]}},
                       {"digest": {"pattern": r"t=\S+", "count": ["turn"]}},
                       {"digest": {"pattern": r"t=(?P<type>\S+)", "count": []}},
                       {"digest": {"pattern": r"t=(?P<type>\S+)", "count": ["type"], "extra": 1}},
                       {"digest": {"pattern": r"t=(?P<type>\S+)", "title": ""}}):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(dict(numbers, narrow=[{"lines": {"keep": ["x"]}}, broken]), "t")
        self.assertEqual(len(grains.validate_grain(numbers, "t")["narrow"]), 2)
        alone = dict(numbers, narrow=[digest])                    # un digest seul compte le texte entier
        self.assertEqual(len(grains.validate_grain(alone, "t")["narrow"]), 1)

    def test_narrow_keep_fields_extract_only(self):
        obj = {"name": "c", "source": {"kind": "file", "path": "x"},
               "narrow": [{"lines": {"keep_fields": True}}],
               "contract": {"type": "classify", "classes": ["a", "b"]},
               "admission": {"verdict": "MEASURE"}}
        with self.assertRaises(grains.GrainError):
            grains.validate_grain(obj, "t")

    def test_contract_keys_closed(self):
        lines = [{"lines": {"keep": ["x"]}}]
        rules = {"version": copy.deepcopy(FIELDS["version"])}     # un grain à un champ
        for contract in ({"type": "extract", "fields": ["version"], "classes": []},
                         {"type": "extract", "fields": ["version", "version"]},
                         {"type": "extract", "fields": []},
                         {"type": "nope"},
                         {"type": "extract", "fields": ["version"], "extra": 1},
                         {"type": "extract", "fields": ["version"], "instruction": " "},
                         {"type": "extract", "fields": ["version"], "spec": {"other": {}}}):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(grain(narrow=lines, contract=contract, fields=rules), "t")
        obj = grain(narrow=lines, contract={"type": "classify", "classes": ["a", "b"]}, fields=None)
        self.assertEqual(grains.validate_grain(obj, "t")["contract"]["classes"], ["a", "b"])
        for contract in ({"type": "classify", "classes": []},
                         {"type": "classify", "classes": ["a", "b"], "evidence_prefixes": []},
                         {"type": "classify", "classes": ["a", "b"], "class_definitions": {"zz": "x"}},
                         {"type": "numbers", "report_prompt": " "}):
            with self.assertRaises(grains.GrainError):
                grains.validate_grain(grain(narrow=lines, contract=contract, fields=None), "t")
        kept = {"type": "classify", "classes": ["a"], "evidence_prefixes": ["+", "-"]}
        obj = grain(narrow=lines, contract=kept, fields=None)
        self.assertEqual(grains.validate_grain(obj, "t")["contract"]["evidence_prefixes"], ["+", "-"])
        obj = grain(narrow=lines)                              # fields reste interdit hors extract
        obj["contract"] = {"type": "classify", "classes": ["a", "b"]}
        with self.assertRaises(grains.GrainError):
            grains.validate_grain(obj, "t")

    def test_folder(self):
        good = grain()
        (self.folder / "a.json").write_text(json.dumps(good), encoding="utf-8")
        (self.folder / "b.json").write_text(json.dumps(dict(good, name="other")), encoding="utf-8")
        self.assertEqual([g["name"] for _, g in grains.load_grains(self.folder)], ["boot", "other"])
        self.assertEqual([g["name"] for _, g in grains.load_grains(self.folder, ["other"])], ["other"])
        self.assertEqual([g["name"] for _, g in grains.load_grains(self.folder, ["other", "boot"])],
                         ["other", "boot"])
        with self.assertRaises(grains.GrainError):
            grains.load_grains(self.folder, ["nope"])
        (self.folder / "c.json").write_text(json.dumps(dict(good, name="other")), encoding="utf-8")
        with self.assertRaises(grains.GrainError) as cm:
            grains.load_grains(self.folder)
        self.assertIn("declared twice", str(cm.exception))
        (self.folder / "c.json").unlink()
        (self.folder / "d.json").write_text("{not json", encoding="utf-8")
        with self.assertRaises(grains.GrainError) as cm:
            grains.load_grains(self.folder, ["d"])
        self.assertIn("d.json", str(cm.exception))
        (self.folder / "d.json").write_text(json.dumps(dict(good, name="d", extra=1)), encoding="utf-8")
        with self.assertRaises(grains.GrainError) as cm:
            grains.load_grains(self.folder, ["d"])
        self.assertIn("d.json", str(cm.exception))

    def test_empty_folder(self):
        with self.assertRaises(grains.GrainError):
            grains.load_grains(self.folder)
        with self.assertRaises(grains.GrainError):
            grains.load_grains(self.tmp / "absent")


# ---------------------------------------------------------------- resserrement
class TestNarrow(unittest.TestCase):
    def narrow(self, steps, text, fields=None):
        return grains.narrow({"narrow": steps, "fields": fields}, text)

    def test_segment_last_first_all(self):
        text = "boot A\nstart\nbody A\nend\nboot B\nstart\nbody B\nend\n"
        last = {"segment": {"start": "start", "end": "end"}}
        self.assertEqual(self.narrow([last], text)["items"], ["start\nbody B\nend"])
        first = {"segment": {"start": "start", "end": "end", "last": False}}
        self.assertEqual(self.narrow([first], text)["items"], ["start\nbody A\nend"])
        every = {"segment": {"start": "start", "end": "end", "all": True}}
        self.assertEqual(self.narrow([every], text)["items"],
                         ["start\nbody A\nend", "start\nbody B\nend"])
        self.assertEqual(self.narrow([{"segment": {"start": "absent"}}], text)["items"], [])
        # la fin cherchée est la PREMIÈRE après le départ
        text = "start\na\nend\nb\nend\n"
        self.assertEqual(self.narrow([last], text)["items"], ["start\na\nend"])

    def test_segment_without_end(self):
        self.assertEqual(self.narrow([{"segment": {"start": "start"}}], "x\nstart\nbody\n")["items"],
                         ["start\nbody\n"])
        every = {"segment": {"start": "(?m)^S", "all": True}}
        self.assertEqual(self.narrow([every], "S1\na\nS2\nb\n")["items"], ["S1\na\n", "S2\nb\n"])
        # sans le drapeau multiline, ^ ne matche que le début du texte
        self.assertEqual(self.narrow([{"segment": {"start": "^S", "all": True}}], "S1\na\nS2\nb\n")["items"],
                         ["S1\na\nS2\nb\n"])

    def test_lines_keep_context_tail(self):
        text = "a\nkey 1\nb\nc\nd\nkey 2\ne\n"
        self.assertEqual(self.narrow([{"lines": {"keep": ["key"]}}], text)["items"], ["key 1\nkey 2"])
        both = [{"lines": {"keep": ["key 1", "key 2"]}}]
        self.assertEqual(self.narrow(both, text)["items"], ["key 1\nkey 2"])
        context = [{"lines": {"keep": ["key"], "context": 1}}]
        self.assertEqual(self.narrow(context, text)["items"], ["a\nkey 1\nb\nd\nkey 2\ne"])
        self.assertEqual(self.narrow([{"lines": {"keep": ["key"], "tail": 1}}], text)["items"], ["key 2"])
        self.assertEqual(self.narrow([{"lines": {"keep": ["absent"]}}], text)["items"], [])

    def test_lines_keep_fields(self):
        text = "x version 1\ny other\nz took 3 s\n"
        fields = {"v": {"source": r"version\s+\d"}, "t": {"source": "took"}}
        self.assertEqual(self.narrow([{"lines": {"keep_fields": True}}], text, fields)["items"],
                         ["x version 1\nz took 3 s"])

    def test_steps_in_order(self):
        text = "noise\nboot 1\nkeep this 7\nnoise\nboot 2\nkeep this 9\nnoise\n"
        steps = [{"segment": {"start": "boot", "end": "keep this \\d+"}},
                 {"lines": {"keep": ["keep this"]}}]
        self.assertEqual(self.narrow(steps, text)["items"], ["keep this 9"])

    def test_digest(self):
        text = ("gate-refusal type=extract stage=a turn=1\n"
                "gate-refusal type=classify stage=b turn=2\n"
                "gate-refusal type=extract stage=a turn=1\n"
                "autre ligne\n")
        step = {"digest": {"title": "Refus", "count": ["type", "stage", "type.stage"],
                           "pattern": r"gate-refusal type=(?P<type>\S+) stage=(?P<stage>\S+)"}}
        out = self.narrow([step], text)
        self.assertEqual(out["items"], ["Refus : 3 au total.\n"
                                        "type : extract 2 ; classify 1\n"
                                        "stage : a 2 ; b 1\n"
                                        "type.stage : extract.a 2 ; classify.b 1"])
        self.assertEqual(out["numbers"], [["3", "2", "1", "2", "1", "2", "1"]])

    def test_digest_one_item_per_text(self):
        step = {"digest": {"pattern": r"x=(?P<k>\S+)", "count": ["k"]}}
        out = self.narrow([{"segment": {"start": "(?m)^T", "all": True}}, step], "T x=a\nT x=b\nx=c\n")
        self.assertEqual(out["items"], ["Décompte : 1 au total.\nk : a 1",
                                        "Décompte : 2 au total.\nk : b 1 ; c 1"])
        self.assertEqual(out["numbers"], [["1", "1"], ["2", "1", "1"]])

    def test_digest_zero_is_no_item(self):
        step = {"digest": {"pattern": r"x=(?P<type>\S+)", "count": ["type"]}}
        out = self.narrow([{"lines": {"keep": ["never"]}}, step], "x=1\n")
        self.assertEqual((out["items"], out["numbers"]), ([], []))


# ---------------------------------------------------------------- extract
class TestExtract(Base):
    def missing(self):
        return with_field(grain(), "commit", "git commit")

    def test_regex_first_no_call(self):
        fake = Fake()
        line = self.pass_(grain(), fake)
        self.assertEqual(line["status"], "ok")
        self.assertEqual(line["arm"], "regex")
        self.assertEqual(fake.lots, [])
        self.assertEqual(line["pass"]["values"],
                         [{"version": "0.11.2", "memory": "3.85 GiB", "seconds": "88.70"}])
        self.assertEqual({(s["field"], s["by"]) for s in line["survivors"]},
                         {("version", "regex"), ("memory", "regex"), ("seconds", "regex")})
        self.assertEqual((line["accepted"], line["delivered"], line["mutants"]), (3, 1, 0))
        self.assertEqual((line["killed"], line["kill_rate"]), (0, None))
        self.assertIsNone(line["tokens_in"])
        kept = "\n".join(BOOT.splitlines()[i] for i in (0, 4))
        self.assertEqual(line["pass"]["narrowed"], {"items": 1, "lines": 2, "chars": len(kept)})

    def test_missing_asks_only_the_missing_field(self):
        fake = Fake(answers=[[json.dumps({"commit": "ab12cd"})]])
        line = self.pass_(self.missing(), fake)
        self.assertEqual(line["pass"]["asked"], ["commit"])
        self.assertEqual((line["pass"]["ask"], line["arm"]), ("missing", "mini"))
        (shared, items), = fake.lots
        self.assertEqual(shared, {"type": "extract", "fields": ["commit"], "verbatim": True,
                                  "max_stage": "b"})
        self.assertEqual(items, [BOOT_KEPT])
        self.assertEqual(line["status"], "ok")
        self.assertEqual(line["pass"]["values"][0],
                         {"version": "0.11.2", "memory": "3.85 GiB", "seconds": "88.70",
                          "commit": "ab12cd"})
        commit = [s for s in line["survivors"] if s["field"] == "commit"]
        self.assertEqual([(s["by"], s["value"]) for s in commit], [("mini", "ab12cd")])
        self.assertEqual(line["rounds"][0],
                         {"item": 0, "stage": "a", "turns": 1, "ok": True, "dt_s": 0.2})
        self.assertEqual((line["model"], line["mutants"], line["killed"]), ("a", 1, 0))

    def test_a_field_missing_on_one_item_is_asked_for_the_whole_lot(self):
        text = "version 1\nversion 2\n"
        obj = grain(narrow=[{"segment": {"start": "(?m)^version", "all": True}}],
                    contract={"type": "extract", "fields": ["v", "w"]},
                    fields={"v": {"source": r"version\s+\d", "capture": r"version (\d)"},
                            "w": {"source": "w=", "capture": r"w=(\d)"}})
        fake = Fake(answers=[[json.dumps({"w": None}), json.dumps({"w": None})]])
        line = self.pass_(obj, fake, text=text)
        (shared, items), = fake.lots
        self.assertEqual((shared["fields"], items), (["w"], ["version 1\n", "version 2\n"]))
        self.assertEqual(line["status"], "weak")
        self.assertEqual(line["pass"]["values"], [{"v": "1", "w": None}, {"v": "2", "w": None}])
        self.assertEqual((line["accepted"], line["delivered"], len(line["rounds"])), (2, 0, 2))

    def test_instruction_and_spec_follow_the_asked_fields(self):
        obj = self.missing()
        obj["contract"]["instruction"] = "Extrais {fields} et rien d'autre."
        obj["contract"]["spec"] = {"version": {"type": "string"}, "commit": {"type": "string"}}
        fake = Fake(answers=[[json.dumps({"commit": "ab12cd"})]])
        self.pass_(obj, fake)
        shared = fake.lots[0][0]
        self.assertEqual(shared["instruction"], "Extrais ['commit'] et rien d'autre.")
        self.assertEqual(shared["spec"], {"commit": {"type": "string"}})

    def test_value_from_another_line_is_refused(self):
        # #1025 : le mini copie 88.70 (ligne « Model loading ») pour weights,
        # dont la ligne (« Loading weights took 7.21 seconds ») porte 7.21.
        obj = with_field(grain(), "weights", "Loading weights took")
        fake = Fake(answers=[[json.dumps({"weights": "88.70"})]])
        line = self.pass_(obj, fake)
        self.assertEqual(line["status"], "weak")
        self.assertIsNone(line["pass"]["values"][0]["weights"])
        self.assertEqual((line["mutants"], line["killed"], line["kill_rate"]), (1, 1, 1.0))
        self.assertEqual(line["survivors"], [])
        self.assertEqual(line["divergences"], [{"item": 0, "field": "weights", "value": "88.70",
                                                "problem": "weights: value not on a source line of "
                                                           "its own"}])
        fake = Fake(answers=[[json.dumps({"weights": "7.21"})]])
        line = self.pass_(obj, fake)
        self.assertEqual(line["status"], "ok")
        self.assertEqual(line["pass"]["values"][0]["weights"], "7.21")

    def test_value_absent_from_the_data_is_refused(self):
        fake = Fake(answers=[[json.dumps({"commit": "zz99"})]])
        line = self.pass_(self.missing(), fake)
        self.assertEqual(line["status"], "weak")
        self.assertIn("not copied from the data", line["divergences"][0]["problem"])

    def test_swapped_pair_is_refused(self):
        # #1037 : memory et seconds partagent une ligne ; inversées, elles
        # passent la vérification de source, la capture les refuse.
        fake = Fake(answers=[[json.dumps({"version": "0.11.2", "memory": "88.70",
                                          "seconds": "3.85"})]])
        line = self.pass_(grain(), fake, ask="all")
        self.assertEqual(line["pass"]["asked"], ["version", "memory", "seconds"])
        self.assertEqual((line["status"], line["arm"]), ("weak", "mini-all"))
        self.assertEqual(sorted(d["field"] for d in line["divergences"]), ["memory", "seconds"])
        self.assertTrue(all("capture regex" in d["problem"] for d in line["divergences"]))
        # refusées du mini, les deux valeurs restent celles des regexes (la référence)
        self.assertEqual(line["pass"]["values"][0],
                         {"version": "0.11.2", "memory": "3.85 GiB", "seconds": "88.70"})
        self.assertEqual(line["pass"]["agreement"], {"same": 1, "differs": 0})
        self.assertEqual([(s["field"], s["by"]) for s in line["survivors"]], [("version", "mini")])
        self.assertEqual((line["mutants"], line["killed"], line["accepted"], line["delivered"]),
                         (3, 2, 3, 1))

    def test_ask_all_agrees_with_the_regexes(self):
        fake = Fake(answers=[[json.dumps({"version": "0.11.2", "memory": "3.85 GiB",
                                          "seconds": "88.70"})]])
        line = self.pass_(grain(), fake, ask="all", measure=True)
        self.assertEqual((line["status"], line["arm"]), ("ok", "measure:mini-all"))
        self.assertEqual(line["pass"]["agreement"], {"same": 3, "differs": 0})
        self.assertEqual(len(fake.lots[0][1]), 1)
        self.assertEqual(line["killed"], 0)
        self.assertTrue(line["pass"]["probe"])

    def test_string_capture_compares_as_string(self):
        obj = grain()
        obj["fields"] = {"organ": {"source": "organ=", "capture": r"organ=(\w+)"}}
        obj["contract"]["fields"] = ["organ"]
        text = "INFO organ=alpha lane\n"
        fake = Fake(answers=[[json.dumps({"organ": "alpha"})]])
        line = self.pass_(obj, fake, text=text, ask="all")
        self.assertEqual((line["status"], line["pass"]["agreement"]), ("ok", {"same": 1, "differs": 0}))
        # « lane » est bien sur la ligne de son champ : seule la capture la refuse
        fake = Fake(answers=[[json.dumps({"organ": "lane"})]])
        line = self.pass_(obj, fake, text=text, ask="all")
        self.assertEqual(line["status"], "weak")
        self.assertEqual([d["field"] for d in line["divergences"]], ["organ"])
        self.assertIn("capture regex", line["divergences"][0]["problem"])

    def test_ask_all_service_failure_does_not_count_regex_fallback_as_success(self):
        for response in ([{"ok": False, "stage": "a", "detail": "refusé"}], [], ["non JSON"]):
            line = self.pass_(grain(), Fake(answers=[response]), ask="all")
            self.assertEqual(line["status"], "weak")
            self.assertEqual(line["accepted"], 3)  # captures remain available
            self.assertFalse(line["rounds"][0]["ok"])

    def test_service_refusal_is_weak(self):
        fake = Fake(answers=[[{"ok": False, "stage": "a", "detail": "clés manquantes ['commit']"}]])
        line = self.pass_(self.missing(), fake)
        self.assertEqual(line["status"], "weak")
        self.assertEqual(line["rounds"][0]["ok"], False)
        self.assertIn("clés manquantes", line["rounds"][0]["detail"])
        self.assertEqual((line["suspects"], line["mutants"], line["killed"]), ([], 0, 0))
        self.assertEqual(line["pass"]["by_stage"], {"a": 1})

    def test_a_missing_item_in_the_answer_is_weak(self):
        line = self.pass_(self.missing(), Fake(answers=[[]]))
        self.assertEqual(line["status"], "weak")
        self.assertIn("no result for this item", line["rounds"][0]["detail"])

    def test_answer_not_json(self):
        line = self.pass_(self.missing(), Fake(answers=[["pas du JSON"]]))
        self.assertEqual(line["status"], "weak")
        self.assertEqual(line["rounds"][0]["detail"], "answer is not a JSON object")

    def test_empty_string_answer_is_no_value(self):
        fake = Fake(answers=[[json.dumps({"commit": ""})]])
        line = self.pass_(self.missing(), fake)
        self.assertEqual(line["status"], "weak")
        self.assertEqual(line["suspects"], [])
        self.assertIsNone(line["pass"]["values"][0]["commit"])

    def test_stage_c_is_counted_never_wanted(self):
        fake = Fake(answers=[[{"stage": "c", "answer": json.dumps({"commit": "ab12cd"})}]])
        line = self.pass_(self.missing(), fake)
        self.assertEqual((line["pass"]["coordinator_calls"], line["model"]), (1, "c"))
        self.assertEqual(fake.lots[0][0]["max_stage"], "b")

    def test_service_unreachable(self):
        line = self.pass_(self.missing(), Fake(answers=[OSError("refusé")]))
        self.assertEqual(line["status"], "crash")
        self.assertIn("not reached", line["pass"]["error"])

    def test_http_error(self):
        line = self.pass_(self.missing(), Fake(status=400, answers=[[]]))
        self.assertEqual(line["status"], "crash")
        self.assertIn("HTTP 400", line["pass"]["error"])

    def test_dry_run_calls_nothing(self):
        fake = Fake()
        line = self.pass_(self.missing(), fake, send=False)
        self.assertEqual((line["status"], line["pass"]["mode"]), ("dry-run", "dry-run"))
        self.assertEqual(line["pass"]["plan"], {"calls": 1, "tasks": 1})
        self.assertEqual(fake.lots, [])
        self.assertFalse(self.state.exists())

    def test_the_door_posts_the_lot(self):
        seen = []

        def opener(request, timeout):
            headers = {name.lower(): value for name, value in request.headers.items()}
            seen.append((request.full_url, json.loads(request.data.decode("utf-8")), timeout, headers))
            return _Response(200, '{"ok": true, "results": []}')

        door = grains.Door(caller="lane:boot", probe=True, timeout=30, opener=opener)
        out = door.tasks({"type": "numbers", "max_stage": "b", "numbers": ["1"]}, ["un"])
        self.assertEqual((out["status"], out["latency_s"] >= 0, out["payload"]),
                         (200, True, {"ok": True, "results": []}))
        url, body, timeout, headers = seen[0]
        self.assertEqual(url, vr.DEFAULT_BASE + "/v1/tasks")
        self.assertEqual(body, {"type": "numbers", "max_stage": "b", "numbers": ["1"], "items": ["un"]})
        self.assertEqual(timeout, 30)
        self.assertEqual(headers.get("x-voltron-caller"), "lane:boot")
        self.assertEqual(headers.get("x-voltron-probe"), "1")
        self.assertNotIn("x-voltron-key", headers)

    def test_the_door_names_the_caller_without_a_probe_by_default(self):
        seen = []

        def opener(request, timeout):
            seen.append({name.lower(): value for name, value in request.headers.items()})
            return _Response(200, "{}")

        grains.Door(key="une-cle", opener=opener).tasks({"type": "numbers", "numbers": ["1"]}, ["un"])
        self.assertEqual(seen[0].get("x-voltron-caller"), vr.DEFAULT_CALLER)
        self.assertNotIn("x-voltron-probe", seen[0])
        self.assertEqual(seen[0].get("x-voltron-key"), "une-cle")

    def test_the_door_reads_an_http_error(self):
        def opener(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 400, "Bad", {},
                                         io.BytesIO('{"error": "lot invalide"}'.encode("utf-8")))
        out = grains.Door(opener=opener).tasks({"type": "numbers", "numbers": ["1"]}, ["un"])
        self.assertEqual((out["status"], out["payload"]), (400, {"error": "lot invalide"}))


# ---------------------------------------------------------------- classify
EVIDENCE = "+    raise ValueError(\"boom\")"
DIFF = "--- a/x.py\n+++ b/x.py\n@@ -1,2 +1,2 @@\n-contexte inchangé\n" + EVIDENCE + "\n"
HUNK = "\n".join(line for line in DIFF.splitlines() if line[0] in "+-")     # ce que garde le grain


class TestClassify(Base):
    def obj(self, **over):
        base = {"name": "issues", "source": {"kind": "file", "path": "diff.txt"},
                "narrow": [{"lines": {"keep": ["^[+-]"]}}],
                "contract": {"type": "classify", "classes": ["bug", "doc"],
                             "evidence_prefixes": ["+"]},
                "admission": {"verdict": "MEASURE", "why": "à chiffrer"}}
        base.update(over)
        return base

    def test_lot_and_acceptance(self):
        fake = Fake(answers=[[json.dumps({"classe": "bug", "ligne_cle": EVIDENCE})]])
        line = self.pass_(self.obj(), fake, text=DIFF, measure=True)
        (shared, items), = fake.lots
        self.assertEqual(shared, {"type": "classify", "classes": ["bug", "doc"],
                                  "evidence_prefixes": ["+"], "max_stage": "b"})
        self.assertEqual(items, [HUNK])
        self.assertEqual((line["status"], line["arm"]), ("ok", "measure:mini"))
        self.assertEqual(line["pass"]["values"], [{"classe": "bug", "ligne_cle": EVIDENCE}])
        self.assertEqual((line["accepted"], line["delivered"], line["mutants"]), (2, 1, 2))

    def test_class_definitions_are_sent(self):
        obj = self.obj()
        obj["contract"]["class_definitions"] = {"bug": "un défaut du code", "doc": "un commentaire"}
        fake = Fake(answers=[[json.dumps({"classe": "bug", "ligne_cle": EVIDENCE})]])
        self.pass_(obj, fake, text=DIFF, measure=True)
        self.assertEqual(fake.lots[0][0]["class_definitions"], {"bug": "un défaut du code",
                                                                "doc": "un commentaire"})

    def test_client_check_kills_what_the_service_let_through(self):
        wrong = json.dumps({"classe": "typo", "ligne_cle": EVIDENCE})
        line = self.pass_(self.obj(), Fake(answers=[[wrong]]), text=DIFF, measure=True)
        self.assertEqual(line["status"], "weak")
        self.assertEqual([(d["field"], d["value"]) for d in line["divergences"]], [("classe", "typo")])
        other = json.dumps({"classe": "bug", "ligne_cle": "-contexte inchangé"})
        line = self.pass_(self.obj(), Fake(answers=[[other]]), text=DIFF, measure=True)
        self.assertEqual(line["status"], "weak")
        self.assertEqual([d["field"] for d in line["divergences"]], ["ligne_cle"])

    def test_line_must_be_a_whole_evidence_line(self):
        for evidence in ('raise ValueError("boom")', "+++ b/x.py", "court", "", 12):
            answer = json.dumps({"classe": "bug", "ligne_cle": evidence})
            line = self.pass_(self.obj(), Fake(answers=[[answer]]), text=DIFF, measure=True)
            self.assertEqual(line["status"], "weak", evidence)
            self.assertEqual([d["field"] for d in line["divergences"]], ["ligne_cle"], evidence)

    def test_without_prefixes_the_evidence_is_found_in_the_data(self):
        obj = self.obj()
        obj["contract"] = {"type": "classify", "classes": ["bug", "doc"]}
        fake = Fake(answers=[[json.dumps({"classe": "bug", "ligne_cle": "raise ValueError"})]])
        line = self.pass_(obj, fake, text=DIFF, measure=True)
        self.assertEqual((line["status"], fake.lots[0][0]),
                         ("ok", {"type": "classify", "classes": ["bug", "doc"], "max_stage": "b"}))

    def test_dry_run(self):
        fake = Fake()
        line = self.pass_(self.obj(), fake, text=DIFF, measure=True, send=False)
        self.assertEqual((line["status"], line["pass"]["plan"], fake.lots),
                         ("dry-run", {"calls": 1, "tasks": 1}, []))


# ---------------------------------------------------------------- numbers
SERVICE_LOG = "\n".join([
    "harnais serveur sur 0.0.0.0:5029 -- engine http://192.0.2.10:5028, cle entrante 000000",
    "[18:03:40Z] gate-refusal type=extract stage=a turn=1 motif='cles manquantes [\"a\"]'",
    "[18:04:41Z] gate-refusal type=classify stage=b turn=2 motif='ligne_cle introuvable'",
    "[18:05:42Z] gate-refusal type=extract stage=a turn=1 motif='valeurs non verbatim'",
    "198.51.100.7 - \"POST /v1/task\" 200",
]) + "\n"
DIGEST_PATTERN = r"gate-refusal type=(?P<type>\S+) stage=(?P<stage>\S+) turn=(?P<turn>\d+)"
DIGEST = "3 au total.\ntype : extract 2 ; classify 1\nstage : a 2 ; b 1"
WANTED = ["3", "2", "1", "2", "1"]
GOOD_REPORT = ("Le service a refusé 3 tours : 2 en extract et 1 en classify. "
               "L'étage a en refuse 2, l'étage b 1.")


def numbers_grain(**over):
    base = {"name": "digest", "repo": "vllm",
            "source": {"kind": "file", "path": "service.log"},
            "narrow": [{"lines": {"keep": ["gate-refusal type="]}},
                       {"digest": {"title": "Refus", "count": ["type", "stage"], "pattern": DIGEST_PATTERN}}],
            "contract": {"type": "numbers", "report_prompt": "Rédige un rapport."},
            "admission": {"verdict": "MEASURE", "why": "à chiffrer"}}
    base.update(over)
    return base


class TestNumbers(Base):
    def test_lot_is_the_counts_only(self):
        fake = Fake(answers=[[GOOD_REPORT]])
        line = self.pass_(numbers_grain(), fake, text=SERVICE_LOG, measure=True)
        (shared, items), = fake.lots
        self.assertEqual(shared, {"type": "numbers", "report_prompt": "Rédige un rapport.",
                                  "numbers": WANTED, "max_stage": "b"})
        self.assertEqual(items, ["Refus : " + DIGEST])
        self.assertEqual(line["status"], "ok")
        self.assertEqual(line["pass"]["values"], [{"report": GOOD_REPORT}])
        self.assertEqual((line["mutants"], line["killed"], line["kill_rate"]), (1, 0, 0.0))

    def test_invented_number_is_refused(self):
        report = "Le service a refusé 4 tours : 2 en extract et 1 en classify."
        line = self.pass_(numbers_grain(), Fake(answers=[[report]]), text=SERVICE_LOG, measure=True)
        self.assertEqual(line["status"], "weak")
        problems = [d["problem"] for d in line["divergences"]]
        self.assertEqual(problems, ["report: nombres non récités ['3']",
                                    "report: nombres absents des Données ['4']"])
        self.assertEqual([(d["field"], d["value"]) for d in line["divergences"]],
                         [("report", report), ("report", report)])
        self.assertEqual((line["mutants"], line["killed"], line["kill_rate"]), (1, 1, 1.0))
        self.assertEqual(line["pass"]["values"], [{"report": None}])

    def test_missing_number_is_refused(self):
        fake = Fake(answers=[["Le service a refusé 3 tours : 2 en extract."]])
        line = self.pass_(numbers_grain(), fake, text=SERVICE_LOG, measure=True)
        self.assertEqual(line["status"], "weak")
        self.assertEqual([d["problem"] for d in line["divergences"]],
                         ["report: nombres non récités ['1', '1']"])

    def test_ordinals_are_exempt(self):
        report = "3 tours refusés ; au 1er rang, 2 extract puis 1 classify ; étage a 2, b 1."
        self.assertEqual(grains.numbers_check(report, DIGEST, WANTED), [])
        self.assertEqual(grains.numbers_check("au 2e tour : 9 refus", DIGEST, ["3"]),
                         ["report: nombres non récités ['3']",
                          "report: nombres absents des Données ['9']"])

    def test_one_call_per_item(self):
        text = ("SESSION A\ngate-refusal type=extract stage=a turn=1\n"
                "SESSION B\ngate-refusal type=classify stage=b turn=1\n"
                "gate-refusal type=classify stage=b turn=2\n")
        obj = numbers_grain(narrow=[
            {"segment": {"start": "(?m)^SESSION", "all": True}},
            {"lines": {"keep": ["gate-refusal type="]}},
            {"digest": {"pattern": r"type=(?P<type>\S+)", "count": ["type"]}}])
        fake = Fake(answers=[["1 extract."], ["2 classify."]])
        line = self.pass_(obj, fake, text=text, measure=True)
        self.assertEqual([lot[0]["numbers"] for lot in fake.lots], [["1", "1"], ["2", "2"]])
        self.assertEqual([lot[1] for lot in fake.lots],
                         [["Décompte : 1 au total.\ntype : extract 1"],
                          ["Décompte : 2 au total.\ntype : classify 2"]])
        self.assertEqual([r["item"] for r in line["rounds"]], [0, 1])
        self.assertEqual((line["status"], line["pass"]["calls"], line["pass"]["tasks"]), ("ok", 2, 2))

    def test_without_a_digest_the_item_is_recited(self):
        obj = numbers_grain(narrow=[{"lines": {"keep": ["turn=1"]}}])
        fake = Fake(answers=[["1 refus à l'étage a, tour 1."]])
        line = self.pass_(obj, fake, text="gate-refusal type=extract stage=a turn=1\n", measure=True)
        self.assertEqual(fake.lots[0][0]["numbers"], ["1"])
        self.assertEqual(fake.lots[0][1], ["gate-refusal type=extract stage=a turn=1"])
        self.assertEqual(line["status"], "ok")

    def test_no_number_to_recite_is_unloadable(self):
        obj = numbers_grain(narrow=[{"lines": {"keep": ["gate-refusal"]}}])
        fake = Fake()
        line = self.pass_(obj, fake, text="gate-refusal sans chiffre\n", measure=True)
        self.assertEqual((line["status"], fake.lots), ("unloadable", []))
        self.assertIn("no number", line["pass"]["reason"])

    def test_empty_report_is_weak(self):
        line = self.pass_(numbers_grain(), Fake(answers=[["   "]]), text=SERVICE_LOG, measure=True)
        self.assertEqual(line["status"], "weak")
        self.assertEqual(line["rounds"][0]["detail"], "the report is empty")

    def test_dry_run(self):
        fake = Fake()
        line = self.pass_(numbers_grain(), fake, text=SERVICE_LOG, measure=True, send=False)
        self.assertEqual(line["status"], "dry-run")
        self.assertEqual(line["pass"]["plan"], {"calls": 1, "tasks": 1, "numbers": [WANTED]})
        self.assertEqual(fake.lots, [])


# ---------------------------------------------------------------- budget
class TestBudget(Base):
    def many(self, **over):
        return grain(narrow=[{"segment": {"start": "(?m)^REC", "all": True}}],
                     contract={"type": "extract", "fields": ["value"]},
                     fields={"value": {"source": "value", "capture": r"value (\d)"}}, **over)

    TEXT = "\n".join("REC %d\nvalue %d" % (i, i) for i in range(5)) + "\n"

    def test_too_many_items(self):
        fake = Fake()
        line = self.pass_(self.many(budget={"max_tasks": 4}), fake, text=self.TEXT)
        self.assertEqual((line["status"], fake.lots), ("unloadable", []))
        self.assertIn("max_tasks 4", line["pass"]["error"])
        line = self.pass_(self.many(budget={"max_tasks": 5}), Fake(), text=self.TEXT)
        self.assertEqual((line["status"], line["arm"]), ("ok", "regex"))
        self.assertEqual([v["value"] for v in line["pass"]["values"]], ["0", "1", "2", "3", "4"])

    def test_item_too_long(self):
        text = "version 1 " + "x" * 20050 + "\n"
        line = self.pass_(grain(), Fake(), text=text)
        self.assertEqual(line["status"], "unloadable")
        self.assertIn(str(grains.MAX_DATA_CHARS), line["pass"]["error"])

    def test_nothing_kept(self):
        line = self.pass_(grain(), Fake(), text="rien de ce qu'il faut\n")
        self.assertEqual(line["status"], "too-few-mutants")
        self.assertEqual(line["pass"]["narrowed"], {"items": 0, "lines": 0, "chars": 0})
        self.assertEqual(self.pass_(grain(), Fake(), text="")["status"], "too-few-mutants")

    def test_digest_zero(self):
        line = self.pass_(numbers_grain(), Fake(), text="aucun refus\n", measure=True)
        self.assertEqual(line["status"], "too-few-mutants")


# ---------------------------------------------------------------- réveil, verrou
class TestWakeAndLock(Base):
    def missing(self):
        return with_field(grain(), "commit", "git commit")

    def good(self):
        return Fake(answers=[[json.dumps({"commit": "ab12cd"})]])

    def test_unchanged_is_not_called(self):
        fp = self.pass_(self.missing(), self.good())["fingerprint"]
        self.assertEqual(len(fp), 16)
        known = {"boot": {"fingerprint": fp, "at": "t0"}}
        fake = Fake()
        line = self.pass_(self.missing(), fake, fingerprints=known)
        self.assertEqual((line["status"], line["fingerprint"], fake.lots), ("no-run", fp, []))
        self.assertIn("unchanged since the last ok pass (t0)", line["pass"]["reason"])
        self.assertEqual(line["pass"]["wake"], {"state": "unchanged", "since": "t0"})
        fake = self.good()
        line = self.pass_(self.missing(), fake, fingerprints=known, force=True)
        self.assertEqual((line["pass"]["wake"]["state"], len(fake.lots)), ("forced", 1))
        line = self.pass_(self.missing(), self.good(),
                          fingerprints={"boot": {"fingerprint": "other", "at": "t0"}})
        self.assertEqual(line["pass"]["wake"], {"state": "new", "since": "t0"})
        line = self.pass_(self.missing(), Fake(), send=False, fingerprints=known)
        self.assertEqual(line["status"], "dry-run")       # le dry-run dit le plan, même inchangé

    def test_ask_mode_changes_fingerprint(self):
        obj = self.missing()
        first = self.pass_(obj, self.good())
        known = {"boot": {"fingerprint": first["fingerprint"], "at": "t0"}}
        second = self.pass_(obj, self.good(), fingerprints=known, ask="all")
        self.assertNotEqual(first["fingerprint"], second["fingerprint"])
        self.assertNotEqual(second["status"], "no-run")

    def test_fingerprint_recorded_only_on_ok(self):
        obj = self.missing()
        code, lines, _ = self.main_(obj, self.good(), "--send")
        self.assertEqual((code, lines[0]["status"]), (0, "ok"))
        state = self.state / "fingerprints.json"
        saved = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(saved, {"boot": {"fingerprint": lines[0]["fingerprint"], "at": lines[0]["at"]}})
        fake = Fake()
        code, lines, _ = self.main_(obj, fake, "--send")
        self.assertEqual((code, lines[0]["status"], fake.lots), (0, "no-run", []))
        weak = Fake(answers=[[{"ok": False, "stage": "a", "detail": "refusé"}]])
        code, lines, _ = self.main_(obj, weak, "--send", "--force", "--source",
                                    self.write("git commit ab12cd\n"))
        self.assertEqual((code, lines[0]["status"]), (1, "weak"))
        self.assertEqual(json.loads(state.read_text(encoding="utf-8")), saved)
        rows = (self.state / "grains.jsonl").read_text(encoding="utf-8").split("\n")
        self.assertEqual([json.loads(row)["status"] for row in rows if row], ["ok", "no-run", "weak"])

    def lock(self, text):
        path = self.state / "locks" / "boot.lock"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_lock_held_by_live_pid(self):
        lock = self.lock(json.dumps({"pid": os.getpid(), "at": "t0"}))
        fake = Fake()
        line = self.pass_(self.missing(), fake)
        self.assertEqual((line["status"], fake.lots), ("no-run", []))
        self.assertIn("locked: a pass of pid %d holds the grain since t0" % os.getpid(),
                      line["pass"]["reason"])
        self.assertTrue(lock.exists())

    def test_dead_or_unreadable_lock_is_not_taken_over(self):
        for content in (json.dumps({"pid": dead_pid(), "at": "t0"}), "", "not json"):
            lock = self.lock(content)
            fake = self.good()
            line = self.pass_(self.missing(), fake)
            self.assertEqual((line["status"], len(fake.lots)), ("no-run", 0))
            self.assertEqual(lock.read_text(encoding="utf-8"), content)

    def test_old_live_lock_is_not_taken_over(self):
        lock = self.lock(json.dumps({"pid": os.getpid(), "at": "t0"}))
        os.utime(lock, (1_000_000, 1_000_000))
        fake = self.good()
        line = self.pass_(self.missing(), fake, stale_lock_min=-1.0)
        self.assertEqual((line["status"], len(fake.lots)), ("no-run", 0))
        self.assertTrue(lock.exists())

    def test_replaced_lock_is_not_released(self):
        path = self.state / "locks" / "owned.lock"
        acquired, holder = grains.acquire_lock(path, 1)
        self.assertTrue(acquired)
        replacement = {"pid": 123, "token": "different"}
        path.write_text(json.dumps(replacement), encoding="utf-8")
        grains.release_lock(path, holder)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), replacement)

    def test_state_lock_blocks_second_sender(self):
        path = self.state / "locks" / ".state.lock"
        acquired, holder = grains.acquire_lock(path, 1)
        self.assertTrue(acquired)
        try:
            code, lines, _ = self.main_(self.missing(), self.good(), "--send")
            self.assertNotEqual(code, 0)
            self.assertEqual(lines, [])
        finally:
            grains.release_lock(path, holder)

    def test_lock_released_after_a_crash(self):
        line = self.pass_(self.missing(), Fake(answers=[OSError("refusé")]))
        self.assertEqual(line["status"], "crash")
        self.assertFalse((self.state / "locks" / "boot.lock").exists())

    def test_lock_released_after_an_unloadable_pass(self):
        line = self.pass_(grain(), Fake(), text="rien\n")
        self.assertEqual(line["status"], "too-few-mutants")
        self.assertFalse((self.state / "locks" / "boot.lock").exists())

    def test_pid_alive(self):
        self.assertTrue(grains.pid_alive(os.getpid()))
        self.assertFalse(grains.pid_alive(dead_pid()))
        for pid in (0, -1, "123", True, None, 2.5):
            self.assertFalse(grains.pid_alive(pid))

    def test_no_lock_without_send(self):
        self.pass_(self.missing(), None, send=False)
        self.assertFalse(self.state.exists())


# ---------------------------------------------------------------- sources, admission
class TestSourcesAndAdmission(Base):
    def test_path_env(self):
        obj = grain()
        obj["source"] = {"kind": "file", "path_env": "VOLTRON_TEST_LOG"}
        with mock.patch.dict(os.environ, {"VOLTRON_TEST_LOG": ""}):
            line = self.pass_(obj, Fake())
            self.assertEqual((line["status"], "VOLTRON_TEST_LOG" in line["pass"]["error"]),
                             ("unloadable", True))
            path = self.tmp / "env.log"
            path.write_text(BOOT, encoding="utf-8")
            with mock.patch.dict(os.environ, {"VOLTRON_TEST_LOG": str(path)}):
                line = self.pass_(obj, Fake())
            self.assertEqual((line["status"], line["pass"]["source"]["path"]), ("ok", str(path)))
            with mock.patch.dict(os.environ, {"VOLTRON_TEST_LOG": str(self.tmp / "absent.log")}):
                line = self.pass_(obj, Fake())
            self.assertEqual(line["status"], "unloadable")

    def test_source_override(self):
        obj = grain()
        obj["source"] = {"kind": "docker_logs", "container": "voltron-harness"}
        line = self.pass_(obj, Fake(), source=self.write(BOOT))
        self.assertEqual((line["status"], line["pass"]["source"]["path"], line["pass"]["source"]["override"]),
                         ("ok", str(self.tmp / "other.log"), True))
        self.assertEqual(self.pass_(obj, Fake(), source=self.write(""))["status"], "too-few-mutants")

    def test_crlf_is_normalised(self):
        line = self.pass_(grain(), Fake(), text=BOOT.replace("\n", "\r\n"))
        self.assertEqual((line["status"], line["pass"]["values"][0]["seconds"]), ("ok", "88.70"))

    def test_docker_logs_needs_fetch(self):
        obj = grain()
        obj["source"] = {"kind": "docker_logs", "container": "voltron-harness", "tail": 6000}
        fake = Fake()
        line = self.pass_(obj, fake)
        self.assertEqual((line["status"], fake.lots), ("no-run", []))
        self.assertIn("--fetch", line["pass"]["reason"])
        self.assertEqual(line["pass"]["source"], {"kind": "docker_logs"})

    def test_docker_logs_argv(self):
        obj = grain()
        obj["source"] = {"kind": "docker_logs", "container": "voltron-harness", "tail": 6000}
        argv = []
        line = self.pass_(obj, Fake(), fetch=True, runner=lambda a: (argv.append(a), BOOT)[1])
        self.assertEqual(argv, [["docker", "logs", "--tail", "6000", "voltron-harness"]])
        self.assertEqual(line["status"], "ok")
        self.assertEqual(line["pass"]["source"],
                         {"kind": "docker_logs", "container": "voltron-harness", "tail": 6000,
                          "chars": len(BOOT), "lines": 7})
        obj["source"] = {"kind": "docker_logs", "container": "c"}
        argv = []
        self.pass_(obj, Fake(), fetch=True, runner=lambda a: (argv.append(a), BOOT)[1])
        self.assertEqual(argv, [["docker", "logs", "--tail", "6000", "c"]])

    def test_runner_failure_is_unloadable(self):
        obj = grain()
        obj["source"] = {"kind": "docker_logs", "container": "gone"}

        def runner(argv):
            raise grains.GrainError("docker exited with code 1: No such container")
        line = self.pass_(obj, Fake(answers=[OSError("called")]), fetch=True, runner=runner)
        self.assertEqual((line["status"], line["pass"]["error"]),
                         ("unloadable", "docker exited with code 1: No such container"))

    def test_default_runner(self):
        done = subprocess.CompletedProcess
        with mock.patch.object(grains.subprocess, "run") as run:
            run.return_value = done(["docker"], 0, b"out\n", b"err\n")
            self.assertEqual(grains.default_runner(["docker", "logs", "c"]), "out\n\nerr\n")
            run.return_value = done(["docker"], 0, b"out\n", b"out\n")
            self.assertEqual(grains.default_runner(["docker"]), "out\n")
            run.return_value = done(["docker"], 0, b"", b"")
            self.assertEqual(grains.default_runner(["docker"]), "")
            run.return_value = done(["docker"], 3, b"", b"boom")
            with self.assertRaises(grains.GrainError) as cm:
                grains.default_runner(["docker"])
            self.assertIn("exited with code 3: boom", str(cm.exception))
            run.side_effect = subprocess.TimeoutExpired(["docker"], 300)
            with self.assertRaises(grains.GrainError):
                grains.default_runner(["docker"])
            run.side_effect = OSError("no docker")
            with self.assertRaises(grains.GrainError):
                grains.default_runner(["docker"])

    def test_gh_api_params(self):
        obj = grain()
        obj["source"] = {"kind": "gh_api", "endpoint": "repos/jsboige/vllm/issues/{n}/comments"}
        argv = []
        runner = lambda a: (argv.append(a), BOOT)[1]
        line = self.pass_(obj, Fake(), fetch=True, params={"n": "1026"}, runner=runner)
        self.assertEqual(argv, [["gh", "api", "repos/jsboige/vllm/issues/1026/comments"]])
        self.assertEqual((line["status"], line["pass"]["source"]["endpoint"]),
                         ("ok", "repos/jsboige/vllm/issues/1026/comments"))
        line = self.pass_(obj, Fake(), fetch=True, runner=runner)
        self.assertEqual(line["status"], "unloadable")
        self.assertIn("{n}", line["pass"]["error"])

    def test_admission_gates(self):
        obj = with_field(grain(admission={"verdict": "MEASURE", "why": "à chiffrer"}), "commit", "git commit")
        fake = Fake()
        line = self.pass_(obj, fake)
        self.assertEqual((line["status"], fake.lots), ("no-run", []))
        self.assertIn("--measure", line["pass"]["reason"])
        fake = Fake(answers=[[json.dumps({"commit": "ab12cd"})]])
        line = self.pass_(obj, fake, measure=True)
        self.assertEqual((line["status"], line["pass"]["probe"], len(fake.lots)), ("ok", True, 1))
        fake = Fake()
        line = self.pass_(obj, fake, probe=True)             # une sonde n'admet pas un grain MEASURE
        self.assertEqual((line["status"], fake.lots), ("no-run", []))

    def test_reject_reads_nothing(self):
        obj = grain(admission={"verdict": "REJECT", "why": "rejeté"},
                    source={"kind": "docker_logs", "container": "c"})

        def runner(argv):
            raise AssertionError("the source must not be read")
        line = self.pass_(obj, Fake(), fetch=True, runner=runner)
        self.assertEqual((line["status"], "REJECT: rejeté" in line["pass"]["reason"]), ("no-run", True))
        self.assertFalse((self.state / "locks").exists())


# ---------------------------------------------------------------- la trace
class TestTrace(Base):
    def missing(self):
        return with_field(grain(), "commit", "git commit")

    def good(self, **kw):
        return Fake(answers=[[json.dumps({"commit": "ab12cd"})]], **kw)

    def test_columns_and_nulls(self):
        line = self.pass_(self.missing(), self.good())
        self.assertEqual(list(line), list(grains.LEDGER_COLUMNS) + ["pass"])
        for name in ("imports", "tests", "helpers", "tokens_in", "tokens_out"):
            self.assertIsNone(line[name], name)
        self.assertEqual((line["repo"], line["function"], line["sha"]), ("vllm", "boot", "0" * 40))
        self.assertEqual(line["path"], str((self.tmp / "source.txt").resolve()))
        self.assertEqual(line["rounds"], [{"item": 0, "stage": "a", "turns": 1, "ok": True, "dt_s": 0.2}])
        self.assertEqual((line["pass"]["caller"], line["pass"]["grain"], line["pass"]["code_dirty"]),
                         ("test:vllm:boot", "boot", False))
        self.assertEqual((line["pass"]["mode"], line["pass"]["probe"], line["pass"]["http"]),
                         ("send", False, [200]))
        self.assertRegex(line["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertGreaterEqual(line["seconds"], 0)
        self.assertEqual(line["arm"], "mini")

    def test_tokens_delta(self):
        seq = [{"prompt_tokens_total": 100.0, "generation_tokens_total": 10.0},
               {"prompt_tokens_total": 754.0, "generation_tokens_total": 125.0}]
        with mock.patch.object(vr, "engine_counters", side_effect=lambda url: seq.pop(0)) as counters:
            line = self.pass_(self.missing(), self.good(metrics_url="http://metrics.invalid/t"),
                              metrics="http://metrics.invalid/t")
        self.assertEqual(counters.call_count, 2)
        self.assertEqual((line["tokens_in"], line["tokens_out"]), (654, 115))
        self.assertEqual(line["pass"]["tokens"], {"in": 654, "out": 115, "scope": "engine-local"})

    def test_tokens_unreadable(self):
        with mock.patch.object(vr, "engine_counters", side_effect=OSError("muet")):
            line = self.pass_(self.missing(), self.good(metrics_url="http://metrics.invalid/t"),
                              metrics="http://metrics.invalid/t")
        self.assertEqual((line["status"], line["tokens_in"], line["pass"]["tokens"]), ("ok", None, None))
        self.assertIn("muet", line["pass"]["tokens_error"])

    def test_tokens_without_call(self):
        with mock.patch.object(vr, "engine_counters", side_effect=AssertionError("called")) as counters:
            line = self.pass_(grain(), Fake(metrics_url="http://metrics.invalid/t"),
                              metrics="http://metrics.invalid/t")
        self.assertEqual((line["status"], line["tokens_in"]), ("ok", None))
        self.assertEqual(counters.call_count, 0)

    def test_ledger_one_line_per_pass_readable_by_mini_tests(self):
        targets = _load("mini_tests_targets", HERE.parent / "adoption" / "mini_tests" / "targets.py")
        obj = self.missing()
        self.main_(obj, self.good(), "--send")
        weak = Fake(answers=[[{"ok": False, "stage": "a", "detail": "refusé"}]])
        self.main_(obj, weak, "--send", "--force", "--source", self.write("git commit ab12cd\n"))
        ledger = self.state / "grains.jsonl"
        rows = targets.read_rows(ledger)
        self.assertEqual([row["status"] for row in rows], ["ok", "weak"])
        self.assertEqual(list(rows[0]), list(grains.LEDGER_COLUMNS) + ["pass"])
        self.assertEqual(len(ledger.read_text(encoding="utf-8").split("\n")), 3)

    def test_git_sha(self):
        sha, dirty = grains.git_sha()
        self.assertTrue(sha is None or re.fullmatch(r"[0-9a-f]{40}", sha), sha)
        self.assertIn(dirty, (None, True, False))
        self.assertEqual(grains.git_sha(self.tmp), (None, None))


# ---------------------------------------------------------------- ligne de commande
class TestCli(Base):
    def missing(self):
        return with_field(grain(), "commit", "git commit")

    def good(self):
        return Fake(answers=[[json.dumps({"commit": "ab12cd"})]])

    def test_send_needs_state(self):
        (self.folder / "boot.json").write_text(json.dumps(grain()), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = grains.main(["run", "--grains", str(self.folder), "--send", "--fetch"])
        self.assertEqual((code, out.getvalue()), (2, ""))
        self.assertIn("--state", err.getvalue())
        self.assertFalse(self.state.exists())

    def test_state_inside_repo_refused(self):
        for path in (HERE, grains.REPO_ROOT, grains.REPO_ROOT / ".tmp" / "state"):
            with self.assertRaises(grains.GrainError):
                grains.check_state_dir(str(path))
        self.assertEqual(grains.check_state_dir(str(self.state)), self.state.resolve())

    def test_dry_run_writes_nothing(self):
        code, lines, _ = self.main_(self.missing(), Fake())
        self.assertEqual((code, lines[0]["status"], lines[0]["pass"]["mode"]), (0, "dry-run", "dry-run"))
        self.assertNotIn("data", lines[0]["pass"])
        self.assertFalse(self.state.exists())
        self.assertFalse(list(self.folder.glob("*.jsonl")))

    def test_show_data(self):
        code, lines, _ = self.main_(self.missing(), Fake(), "--show-data")
        self.assertEqual((code, lines[0]["pass"]["data"]), (0, [BOOT_KEPT]))

    def test_exit_codes(self):
        obj = self.missing()
        code, lines, _ = self.main_(obj, self.good(), "--send")
        self.assertEqual((code, lines[0]["status"]), (0, "ok"))
        weak = Fake(answers=[[{"ok": False, "stage": "a", "detail": "refusé"}]])
        code, lines, _ = self.main_(obj, weak, "--send", "--force", "--source",
                                    self.write("git commit ef34\n"))
        self.assertEqual((code, lines[0]["status"]), (1, "weak"))
        self.assertFalse((self.state / "locks" / "boot.lock").exists())

    def test_exit_code_is_the_worst(self):
        alpha = self.missing()
        beta = with_field(grain(name="beta"), "commit", "git commit")
        for obj in (alpha, beta):
            (self.folder / (obj["name"] + ".json")).write_text(json.dumps(obj), encoding="utf-8")
        fake = Fake(answers=[[{"ok": False, "stage": "a", "detail": "refusé"}], ValueError("boom")])
        code, lines, _ = self.run_main(fake, "--send", "--source", self.write(BOOT))
        self.assertEqual((code, [line["status"] for line in lines]), (3, ["weak", "crash"]))
        self.assertEqual(lines[1]["pass"]["error"], "ValueError: boom")
        self.assertFalse((self.state / "locks" / "beta.lock").exists())

    def test_bad_param_and_only(self):
        (self.folder / "boot.json").write_text(json.dumps(grain()), encoding="utf-8")
        for flags, needle in ((["--param", "oups"], "name=value"), (["--only", "nope"], "nope")):
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                code = grains.main(["run", "--grains", str(self.folder)] + flags)
            self.assertEqual(code, 2)
            self.assertIn(needle, err.getvalue())
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = grains.main(["run", "--grains", str(self.tmp / "absent")])
        self.assertEqual(code, 2)

    def test_params_reach_the_endpoint(self):
        obj = grain()
        obj["source"] = {"kind": "gh_api", "endpoint": "repos/o/r/issues/{n}"}
        argv = []
        old_runner = grains.default_runner
        grains.default_runner = lambda a: (argv.append(a), BOOT)[1]
        try:
            code, lines, _ = self.main_(obj, self.good(), "--fetch", "--param", "n=7")
            bare, others, _ = self.main_(obj, self.good(), "--fetch")
        finally:
            grains.default_runner = old_runner
        self.assertEqual(argv, [["gh", "api", "repos/o/r/issues/7"]])
        self.assertEqual((code, lines[0]["status"], lines[0]["pass"]["source"]["endpoint"]),
                         (0, "ok", "repos/o/r/issues/7"))         # lu par les regexes : rien à appeler
        self.assertEqual(argv, [["gh", "api", "repos/o/r/issues/7"]])
        self.assertEqual((bare, others[0]["status"]), (2, "unloadable"))   # {n} sans valeur
        self.assertIn("{n}", others[0]["pass"]["error"])

    def test_caller_and_lane(self):
        fake = self.good()
        code, lines, _ = self.main_(self.missing(), fake, "--send", "--lane", "lane:x")
        self.assertEqual((code, lines[0]["pass"]["caller"], fake.caller),
                         (0, "lane:x:boot", "lane:x:boot"))
        obj = self.missing()                                   # le nom du grain l'emporte
        obj["caller"] = "nom:choisi"
        fake = self.good()
        code, lines, _ = self.main_(obj, fake, "--send", "--lane", "lane:x", "--force")
        self.assertEqual((code, lines[0]["pass"]["caller"], fake.caller), (0, "nom:choisi", "nom:choisi"))

    def test_default_flags(self):
        with mock.patch.dict(os.environ, {"VOLTRON_LANE": ""}):
            args = grains.parse_args(["run"])
        self.assertEqual((args.send, args.fetch, args.measure, args.probe, args.ask, args.state, args.force),
                         (False, False, False, False, "missing", None, False))
        self.assertEqual((args.grains, args.lane, args.metrics), (str(grains.DEFAULT_GRAINS), "grains",
                                                                 vr.DEFAULT_METRICS))
        with mock.patch.dict(os.environ, {"VOLTRON_LANE": "env:lane"}):
            self.assertEqual(grains.parse_args(["run"]).lane, "env:lane")


# ---------------------------------------------------------------- les grains livrés
FULL_BOOT = "\n".join([
    "INFO:     [startup.py:42] vLLM API server version 0.11.2",
    "INFO 07:00:00 [config.py:41] defaulting to use ray for distributed executor",
    "INFO 07:00:01 [logger.py:41] Loading weights took 7.21 seconds",
    "INFO 07:00:02 [loader.py:457] Model loading took 3.85 GiB memory and 88.70 seconds",
    "INFO 07:00:03 [gpu.py:11] GPU KV cache size: 12,345 tokens",
    "INFO 07:00:03 [gpu.py:12] Maximum concurrency for 4,096 tokens per request: 9.5x",
    "INFO 07:00:04 [cuda.py:9] Graph capturing finished in 4 secs, took 0.50 GiB",
    "INFO 07:00:05 [cuda.py:10] init engine (profile, create kv cache, warmup model) took 12.34 s",
    "INFO:     Application startup complete.",
])
OLD_BOOT = FULL_BOOT.replace("0.11.2", "0.11.1").replace("07:00", "06:00").replace(
    "12,345", "111,542").replace("9.5x", "4.2x") + "\n"
LAST_BOOT = {"version": "0.11.2", "kv_cache_tokens": "12,345", "max_concurrency": "9.5x",
             "weights_load_seconds": "7.21", "model_load_memory": "3.85 GiB",
             "model_load_seconds": "88.70", "graph_capture_memory": "0.50 GiB",
             "init_engine_seconds": "12.34"}


class TestShippedGrains(Base):
    def boot(self):
        return grains.load_grain_file(GRAINS / "boot.json")

    def test_boot_grain_matches_the_reader(self):
        g = self.boot()
        self.assertEqual(g["contract"]["fields"], vr.BOOT_FIELDS)
        self.assertEqual(list(g["fields"]), list(vr.BOOT_FIELDS))
        for field in vr.BOOT_FIELDS:
            self.assertEqual(g["fields"][field]["source"], vr.BOOT_SOURCES[field], field)
            self.assertEqual(g["fields"][field]["capture"], vr.BOOT_REFERENCE[field], field)
        self.assertEqual(g["contract"]["instruction"], vr.BOOT_INSTRUCTION)
        # sous --ask all, la tâche envoyée est celle du lecteur, à la donnée près
        # (et au ``verbatim`` près, que le lecteur laisse au défaut du service)
        asked = list(vr.BOOT_FIELDS)
        shared = grains._shared(g, fields=asked, verbatim=g["contract"]["verbatim"],
                                instruction=g["contract"]["instruction"].replace("{fields}", str(asked)))
        reader_task = vr.boot_task("donnée")
        self.assertTrue(shared.pop("verbatim"))
        self.assertEqual(shared, {k: v for k, v in reader_task.items() if k != "data"})
        self.assertEqual((g["max_stage"], g["budget"]), ("b", {"max_tasks": 1, "min_tasks": 1}))
        self.assertEqual(g["admission"]["verdict"], "PROMOTE")
        self.assertEqual(g["source"], {"kind": "docker_logs", "container": "voltron-harness", "tail": 12000})

    def test_boot_grain_reads_the_last_boot_like_the_reader(self):
        g = self.boot()
        text = "bruit\n" + OLD_BOOT + "bruit\n" + FULL_BOOT
        out = grains.narrow(g, text)
        self.assertEqual(len(out["items"]), 1)
        for absent in ("0.11.1", "111,542", "bruit", "startup complete", "ray for"):
            self.assertNotIn(absent, out["items"][0])
        values = grains.regex_read(out["items"][0], g["fields"])
        self.assertEqual(values, vr.boot_reference(vr.boot_segment(text)["text"]))
        self.assertEqual(values, LAST_BOOT)

    def test_boot_grain_pass(self):
        g = self.boot()
        text = OLD_BOOT + FULL_BOOT
        fake = Fake(answers=[[json.dumps({"version": "0.11.1"})]])
        line = self.pass_(g, fake, text=text)
        self.assertEqual((line["status"], line["arm"], fake.lots), ("ok", "regex", []))
        self.assertEqual((line["accepted"], line["delivered"], line["function"]), (8, 1, "boot"))
        fake = Fake(answers=[[json.dumps(LAST_BOOT)]])
        line = self.pass_(g, fake, text=text, ask="all", measure=True)
        self.assertEqual((line["status"], line["arm"], line["pass"]["agreement"]),
                         ("ok", "measure:mini-all", {"same": 8, "differs": 0}))
        shared, items = fake.lots[0]
        self.assertEqual(shared, {"type": "extract", "fields": list(vr.BOOT_FIELDS), "verbatim": True,
                                  "instruction": vr.BOOT_INSTRUCTION.replace("{fields}", str(vr.BOOT_FIELDS)),
                                  "max_stage": "b"})
        self.assertEqual(items, grains.narrow(g, text)["items"])
        # une valeur prise sur le démarrage d'avant est refusée
        fake = Fake(answers=[[json.dumps(dict(LAST_BOOT, kv_cache_tokens="111,542"))]])
        line = self.pass_(g, fake, text=text, ask="all", measure=True)
        self.assertEqual((line["status"], [d["field"] for d in line["divergences"]]),
                         ("weak", ["kv_cache_tokens"]))

    def test_shipped_folder_loads(self):
        loaded = grains.load_grains(GRAINS)
        self.assertEqual(sorted(g["name"] for _, g in loaded), ["boot", "gate_refusal_digest"])
        for _, g in loaded:
            self.assertEqual(g["max_stage"], "b")
            self.assertLessEqual(g["budget"]["max_tasks"], grains.MAX_TASKS)
            self.assertEqual(g["budget"]["min_tasks"], 1)
            self.assertEqual(g["repo"], "vllm")
            self.assertTrue(g["about"] and g["admission"]["why"])
            self.assertIn(g["admission"]["verdict"], ("PROMOTE", "MEASURE"))

    def test_digest_grain_on_a_service_log(self):
        g = grains.load_grain_file(GRAINS / "gate_refusal_digest.json")
        self.assertEqual(g["source"], {"kind": "file", "path_env": "VOLTRON_SERVER_LOG"})
        self.assertEqual(g["admission"]["verdict"], "MEASURE")
        out = grains.narrow(g, SERVICE_LOG)
        self.assertEqual(out, {"items": ["Refus de gate du journal du service : " + DIGEST],
                               "numbers": [WANTED]})
        for secret in ("192.0.2", "198.51.100", "000000", "motif=", "cles manquantes", "POST"):
            self.assertNotIn(secret, out["items"][0])
        g["source"] = {"kind": "file", "path": self.write(SERVICE_LOG, "service.log")}
        fake = Fake(answers=[[GOOD_REPORT]])
        line = self.pass_(g, fake, measure=True)
        self.assertEqual((line["status"], fake.lots[0][1]), ("ok", out["items"]))
        self.assertEqual(line["rounds"][0]["stage"], "a")

    def test_digest_grain_needs_its_log(self):
        g = grains.load_grain_file(GRAINS / "gate_refusal_digest.json")
        with mock.patch.dict(os.environ, {"VOLTRON_SERVER_LOG": ""}):
            line = self.pass_(g, Fake(), measure=True)
        self.assertEqual((line["status"], "VOLTRON_SERVER_LOG" in line["pass"]["error"]), ("unloadable", True))

    def test_digest_grain_counts_many_lines(self):
        g = grains.load_grain_file(GRAINS / "gate_refusal_digest.json")
        lines = ["[10:00:%02dZ] gate-refusal type=%s stage=%s turn=1 motif='x'"
                 % (i % 60, ("extract", "classify")[i % 2], ("a", "a", "b")[i % 3]) for i in range(95)]
        out = grains.narrow(g, "bruit\n" + "\n".join(lines) + "\n")
        self.assertEqual(out, {"items": ["Refus de gate du journal du service : 95 au total.\n"
                                         "type : extract 48 ; classify 47\nstage : a 64 ; b 31"],
                               "numbers": [["95", "48", "47", "64", "31"]]})
        self.assertLessEqual(len(out["items"][0]), grains.MAX_DATA_CHARS)

    def test_the_launcher_and_the_service_agree_on_their_constants(self):
        server = service()
        self.assertEqual(grains._CHAINE_NOMBRES, server._CHAINE_NOMBRES)
        self.assertEqual(grains._NOMBRE.pattern, server._NOMBRE.pattern)
        self.assertEqual(grains._NOMBRE_HORS_ORDINAL.pattern, server._NOMBRE_HORS_ORDINAL.pattern)
        self.assertEqual(grains._DIFF_HEADER.pattern, server._DIFF_HEADER.pattern)
        self.assertEqual((grains.MIN_LIGNE_CLE, grains.STAGE_CAPS), (server.MIN_LIGNE_CLE, server.STAGE_CAPS))
        self.assertEqual((grains.MAX_DATA_CHARS, grains.MAX_TASKS),
                         (server.MAX_DATA_CHARS, server.MAX_BATCH_ITEMS))
        for sample in ("12.5 puis 1,500 puis 0.84s puis 2e et 3ème, 9999ms",
                       "95 au total ; 111,542 jetons ; v0.11.2 ; 3.85 GiB ; 1er 2e 3rd 4th",
                       "Rien. Puis 12 500 et 7/11 et 12:30"):
            self.assertEqual(grains._nombres(sample), server._nombres(sample), sample)
            self.assertEqual(grains._nombres(sample, grains._NOMBRE_HORS_ORDINAL),
                             server._nombres(sample, server._NOMBRE_HORS_ORDINAL), sample)

    def test_numbers_gate_agrees_with_the_service(self):
        """La gate ``numbers`` relue par le lanceur rend le même verdict que
        celle du service, rapport après rapport."""
        server = service()
        _contract, _prompt, gate, _feedback, _tokens = server.build_contract(
            {"type": "numbers", "data": DIGEST, "numbers": WANTED, "report_prompt": "Rédige un rapport.",
             "max_stage": "b"})
        reports = [GOOD_REPORT,
                   "Le service a refusé 4 tours : 2 en extract et 1 en classify.",
                   "Le service a refusé 3 tours : 2 en extract.",
                   "3 tours refusés ; au 1er rang, 2 extract puis 1 classify ; étage a 2, b 1.",
                   "3 refus (2 extract, 1 classify) : étage a 2, b 1 ; cf. ligne 18.",
                   "", "aucun chiffre", "3, 2, 1, 2, 1."]
        for report in reports:
            self.assertEqual(bool(grains.numbers_check(report, DIGEST, WANTED)),
                             not gate(report)[0], report)

    def test_classify_gate_agrees_with_the_service(self):
        server = service()
        evidence = EVIDENCE
        answers = [{"classe": "bug", "ligne_cle": evidence},
                   {"classe": "typo", "ligne_cle": evidence},
                   {"classe": "bug", "ligne_cle": "-contexte inchangé"},
                   {"classe": "bug", "ligne_cle": "+++ b/x.py"},
                   {"classe": "bug", "ligne_cle": "raise ValueError"},
                   {"classe": "doc", "ligne_cle": "court"},
                   {"classe": "bug", "ligne_cle": 12},
                   {"classe": None, "ligne_cle": evidence}]
        for prefixes in (["+"], None):
            task = {"type": "classify", "data": DIFF, "classes": ["bug", "doc"], "max_stage": "b"}
            if prefixes:
                task["evidence_prefixes"] = prefixes
            _contract, _prompt, gate, _feedback, _tokens = server.build_contract(task)
            for answer in answers:
                self.assertEqual(bool(grains.classify_check(answer, DIFF, ["bug", "doc"], prefixes)),
                                 not gate(json.dumps(answer))[0], (prefixes, answer))


if __name__ == "__main__":
    unittest.main(verbosity=1)
