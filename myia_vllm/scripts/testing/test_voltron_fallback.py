#!/usr/bin/env python3
"""Harnais voltron — repli de l'étage `a` sur le hub (`a→hub`, #663).

Mesure d'entrée (08/12) : une tâche dont l'appel moteur échouait par COUPURE DE
TRANSPORT attendait le moteur (≤2 min en synchrone, ≤1 h en job) puis était
rejouée. Quand le moteur restait muet au-delà, la réponse était `engine-error`
et la chaîne s'arrêtait là : les lecteurs du hub ne tournent qu'après un échec
du GATE, jamais après une coupure de transport. 1 tâche sur 6 845 en deux
semaines (la veille amont du 07/12 23:41Z). Ces tests fixent la mécanique :

  1. sans VOLTRON_FALLBACK_MODEL, rien ne change (aucun appel hub de plus) ;
  2. une coupure COURTE (le moteur revient pendant l'attente) ne paie pas le hub ;
  3. attente ÉPUISÉE → UN essai par le hub, même contrat, même gate, `stage`
     = "a→hub", livrable livré comme en a (JSON parsé) ;
  4. jamais silencieux : une réponse fausse du repli reste un échec (`ok`
     false, échec d'engine d'origine, motif lisible), et l'échec reste
     transitoire — l'appelant re-POSTe quand le moteur est revenu ;
  5. un seul essai : hub muet lui aussi → aucune boucle, coordinateur jamais payé ;
  6. pas de repli sur un REFUS du moteur (HTTPError) ni sur un `reject` du
     contrat, ni sur un échec de gate (la chaîne a→b→c d'avant) ;
  7. chemin classify : prompt combiné (classe + preuve), définitions APRÈS la
     taxonomie, jamais au-dessus du Texte ;
  8. moteur déjà constaté muet : pas de seconde attente de 240 s, pas de Docker ;
  9. lot et job : le compte par étage porte `a→hub` sur les chemins réels.

Aucun moteur, aucun hub, aucun Docker : `chat` est remplacé par le routeur de
test_voltron_duo (journalise chaque appel). L'attente réelle (2 min) est
remplacée par un verdict immédiat.

Exécution : python -m pytest myia_vllm/scripts/testing/test_voltron_fallback.py -v
Preuve rouge : VOLTRON_SERVER_SRC=<serveur d'avant le repli, à côté de
real_task_bench.py> python test_voltron_fallback.py
"""
import http.client
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import test_voltron_duo as vd  # noqa: E402  (harnais commun : routeur, patched…)

FB = "mellum-test"
# l'exception exacte du journal de prod (07/12 23:41Z)
BLIP = http.client.RemoteDisconnected("Remote end closed connection without response")
REFUS = urllib.error.HTTPError("http://engine/v1/chat/completions", 500,
                               "Internal Server Error", None, None)
FALSE_JSON = '{"modele": "voltron-9-turbo", "date": "27 novembre 2026"}'
ENGINE_OK = vd.static('"modele": "voltron-1.1-mini", "date": "27 novembre 2026"}')
DEFS = {"panne": "définition de la panne", "réseau": "définition du réseau"}


def dying(n, call):
    """Moteur : coupure de transport à CHAQUE appel."""
    return BLIP


def arm_fb(mod, engine, fb_body, coord=None):
    """Repli armé sur `FB` ; b reste absent (DUO_MODEL vide) pour isoler."""
    mod.DUO_MODEL = ""
    mod.FALLBACK_MODEL = FB
    mod.HUB_KEY = vd.KEY
    router = vd.Router(mod, engine, vd.static(vd.GOOD), coord or vd.static(vd.GOOD))
    router.kinds[FB] = "fallback"
    router.script["fallback"] = fb_body
    mod.chat = router
    return router


@contextmanager
def moteur_muet(mod):
    """Attente d'engine ÉPUISÉE aussitôt (le vrai `_wait_engine` attend 2 min).
    Rend la liste des attentes tentées."""
    calls = []

    def _wait(wait_s):
        calls.append(wait_s)
        return False

    with vd.patched(mod, "_wait_engine", _wait):
        yield calls


@contextmanager
def scratch():
    d = tempfile.mkdtemp(prefix="vfb_")
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ 1, 2

def test_sans_variable_denvironnement_rien_ne_change():
    with scratch() as d:
        mod = vd.load_module(d)
        assert mod.FALLBACK_MODEL == "" and mod.fallback_ready() is False, \
            "défaut = pas de repli : aucune dépendance nouvelle"
        router = vd.Router(mod, dying, vd.static(vd.GOOD), vd.static(vd.GOOD))
        mod.chat = router
        with moteur_muet(mod) as waits:
            res = mod._run_sync(vd.extract_task(), "test: ")
        assert res["stage"] == "engine-error" and res["ok"] is False, res
        assert res["transient"] is True and "repli" not in res["detail"], res
        assert router.n == {"engine": 1} and len(waits) == 1, (router.n, waits)


def test_couverture_courte_le_hub_n_est_pas_paye():
    """Le moteur revient PENDANT l'attente : la réponse vient de lui, en a."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, lambda n, call: BLIP if n == 1 else ENGINE_OK(n, call),
                        vd.static(vd.GOOD))
        with vd.patched(mod, "_wait_engine", lambda wait_s: True):
            res = mod._run_sync(vd.extract_task(), "test: ")
        assert res["ok"] is True and res["stage"] == "a", res
        assert router.n == {"engine": 2}, router.calls


# ------------------------------------------------------------------ 3

def test_attente_epuisee_rejoue_une_fois_par_le_hub():
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(vd.GOOD))
        with moteur_muet(mod) as waits:
            res = mod._run_sync(vd.extract_task(), "test: ")
        assert res["ok"] is True and res["stage"] == "a→hub", res
        assert res["turns"] == 1 and "transient" not in res, res
        # le repli n'est jamais silencieux : le SUCCÈS dit pourquoi et par qui
        assert res["detail"].startswith("étage a injoignable (phase A: RemoteDisconnected)"), res
        assert f"réponse du repli hub {FB}, re-gatée par le contrat" in res["detail"], res
        # livré comme en a : le JSON parsé
        assert json.loads(res["answer"]) == json.loads(vd.GOOD), res
        assert router.n == {"engine": 2, "fallback": 1}, router.calls
        assert len(waits) == 1, "le budget d'attente n'est payé qu'une fois"

        call = router.of("fallback")[0]
        assert call["url"] == mod.HUB_URL and call["model"] == FB, call
        assert call["api_key"] == vd.KEY, "la clé client du hub part en Bearer"
        assert call["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}, call
        assert call["max_tokens"] == mod.FALLBACK_MAX_TOKENS and call["prefill"] is None, call
        assert call["timeout"] == mod.FALLBACK_TIMEOUT_S, call
        assert call["user_agent"] == mod.UA_STAGE_FALLBACK == "voltron-harness/stage-a-hub"
        assert call["user_agent"] != mod.FACADE_MODEL, "le hub le routerait vers ce service"
        # prompt SEC : EXACTEMENT celui que le moteur a reçu — jamais un brouillon
        assert len(call["messages"]) == 1 and call["messages"][0]["role"] == "user", call
        assert call["messages"][0]["content"] == router.of("engine")[0]["messages"][0]["content"]


def test_les_deux_contrats_de_run_task_passent_par_le_repli():
    """extract et numbers : même mécanique sur tout ce que run_task sert en a
    (diff partage ce même chemin ; son gate « rapport » est couvert par le banc)."""
    tasks = [
        vd.extract_task(),
        {"type": "numbers", "data": "Il y a 12 poires et 3 pommes.",
         "numbers": ["12", "3"], "report_prompt": "Résume les fruits."},
    ]
    good = {"extract": vd.GOOD, "numbers": "On compte 12 poires et 3 pommes."}
    for task in tasks:
        with scratch() as d:
            mod = vd.load_module(d)
            router = arm_fb(mod, dying, vd.static(good[task["type"]]))
            with moteur_muet(mod):
                res = mod._run_sync(task, "test: ")
            assert res["stage"] == "a→hub" and res["ok"] is True, (task["type"], res)
            assert router.n.get("fallback") == 1, (task["type"], router.calls)


# ------------------------------------------------------------------ 4

def test_reponse_fausse_du_repli_reste_un_echec():
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(FALSE_JSON))
        with moteur_muet(mod):
            res = mod._run_sync(vd.extract_task(), "test: ")
        assert res["ok"] is False and res["stage"] == "engine-error", res
        assert res["answer"] == "", "rien n'est livré d'une réponse rejetée"
        assert res["transient"] is True, "l'appelant re-POSTe une fois le moteur revenu"
        assert "phase A: appel engine échoué" in res["detail"], res
        assert res["detail"].count("repli hub mellum-test rejeté par le gate") == 1, res
        assert res["detail"].count("appel engine échoué") == 1, "l'échec d'origine une fois"
        assert router.n == {"engine": 2, "fallback": 1}, router.calls


def test_hub_muet_aussi_aucune_boucle():
    for why in (BLIP, RuntimeError("hub cassé d'une autre façon")):
        with scratch() as d:
            mod = vd.load_module(d)
            router = arm_fb(mod, dying, vd.static(why))
            with moteur_muet(mod) as waits:
                res = mod._run_sync(vd.extract_task(), "test: ")
            assert res["ok"] is False and res["stage"] == "engine-error", (why, res)
            assert res["transient"] is True, res
            assert res["detail"].count("repli hub mellum-test échoué") == 1, res
            assert router.n == {"engine": 2, "fallback": 1}, router.calls
            assert "coord" not in router.n, "le coordinateur n'est pas payé"
            assert len(waits) == 1, waits


# ------------------------------------------------------------------ 5

def test_pas_de_repli_sur_un_refus_du_moteur():
    """HTTPError = la requête est en cause : la rejouer par un autre modèle
    redonnerait le même refus, et ce n'est pas une coupure."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, vd.static(REFUS), vd.static(vd.GOOD))
        with moteur_muet(mod) as waits:
            res = mod._run_sync(vd.extract_task(), "test: ")
        assert res["stage"] == "engine-error" and res["transient"] is False, res
        assert router.n == {"engine": 1} and waits == [], (router.calls, waits)
        # même demandée explicitement, la garde tient
        res = mod.run_task(vd.extract_task(), allow_hub_fallback=True)
        assert res["stage"] == "engine-error" and "fallback" not in router.n, (res, router.n)


def test_pas_de_repli_sur_un_rejet_du_contrat():
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(vd.GOOD))
        res = mod.run_task({"type": "extract", "data": vd.DATA},  # sans `fields`
                           allow_hub_fallback=True)
        assert res["stage"] == "reject" and res["ok"] is False, res
        assert router.calls == [], router.calls


def test_pas_de_repli_sur_un_echec_de_gate():
    """Moteur en vie mais faux : la chaîne a→c d'avant, jamais le repli."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, vd.always_fail, vd.static(vd.GOOD))
        with moteur_muet(mod) as waits:
            res = mod._run_sync(vd.extract_task(), "test: ")
        assert res["ok"] is True and res["stage"] == "c", res
        assert router.n == {"engine": 3, "coord": 1} and waits == [], (router.calls, waits)


# ------------------------------------------------------------------ 6

def test_classify_prompt_combine_et_definitions_apres_taxonomie():
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(vd.CLS_GOOD))
        with moteur_muet(mod):
            res = mod._run_sync(vd.classify_task(class_definitions=DEFS), "test: ")
        assert res["ok"] is True and res["stage"] == "a→hub", res
        assert json.loads(res["answer"]) == json.loads(vd.CLS_GOOD), res
        assert "étage a injoignable (étape classe: RemoteDisconnected)" in res["detail"], res
        assert router.n == {"engine": 2, "fallback": 1}, router.calls

        call = router.of("fallback")[0]
        prompt = call["messages"][0]["content"]
        assert len(call["messages"]) == 1 and call["prefill"] is None, call
        assert prompt.startswith(f"Texte :\n{vd.LOG}"), prompt
        i_txt, i_cls, i_def, i_ask = (prompt.index("Texte :"),
                                      prompt.index(f"{vd.CLASSES}."),
                                      prompt.index("- panne : "),
                                      prompt.index("Renvoie UNIQUEMENT"))
        assert i_txt < i_cls < i_def < i_ask, prompt
        assert '"classe"' in prompt and '"ligne_cle"' in prompt, prompt


def test_classify_reponse_fausse_du_repli_reste_un_echec():
    """Le gate du repli est celui du contrat : une preuve inventée est refusée."""
    with scratch() as d:
        mod = vd.load_module(d)
        forged = '{"classe": "panne", "ligne_cle": "une ligne inventée de toutes pièces"}'
        router = arm_fb(mod, dying, vd.static(forged))
        with moteur_muet(mod):
            res = mod._run_sync(vd.classify_task(), "test: ")
        assert res["ok"] is False and res["stage"] == "engine-error", res
        assert "ligne_cle introuvable" in res["detail"], res
        assert res["transient"] is True and router.n == {"engine": 2, "fallback": 1}, (
            res, router.calls)


# ------------------------------------------------------------------ 7

def test_moteur_deja_constate_muet_pas_de_seconde_attente():
    """Le chemin `allow_hub_fallback` (job en engine_outage) : ni ensure_engine
    (240 s, `docker start`), ni attente — un essai hub, directement."""
    for task, good in ((vd.extract_task(), vd.GOOD), (vd.classify_task(), vd.CLS_GOOD)):
        with scratch() as d:
            mod = vd.load_module(d)
            router = arm_fb(mod, dying, vd.static(good))
            with vd.patched(mod, "engine_healthy", lambda timeout=2: False), \
                    moteur_muet(mod) as waits:
                res = mod.run_task(task, allow_hub_fallback=True)
            assert res["ok"] is True and res["stage"] == "a→hub", (task["type"], res)
            assert "étage a injoignable (moteur muet)" in res["detail"], res
            assert router.n == {"fallback": 1} and waits == [], (router.calls, waits)

            # repli muet : l'échec reste transitoire, le motif est lisible
            router = arm_fb(mod, dying, vd.static(BLIP))
            with vd.patched(mod, "engine_healthy", lambda timeout=2: False):
                res = mod.run_task(task, allow_hub_fallback=True)
            assert res["ok"] is False and res["stage"] == "engine-down", (task["type"], res)
            assert res["transient"] is True and "repli hub mellum-test échoué" in res["detail"], res
            assert res["detail"].startswith("repli hub mellum-test échoué"), \
                "sans motif d'engine : pas de « ; » en tête"


def _job(mod, n):
    tasks = [vd.extract_task() for _ in range(n)]
    jid = "job-test-fb"
    mod._jobs[jid] = {"status": "running", "name": "fb", "total": n, "done": 0,
                      "results": [], "tasks": tasks, "probe": True, "caller": "test"}
    return jid, tasks


def test_job_les_taches_apres_l_attente_epuisee_passent_direct_au_repli():
    """La 1re tâche épuise l'attente ; les suivantes ne relancent NI le moteur,
    NI l'attente, NI Docker : un essai hub chacune, compté sous `a→hub`."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(vd.GOOD))
        healthy = [True]
        mod.engine_healthy = lambda timeout=2: healthy[0]
        jid, tasks = _job(mod, 3)
        with moteur_muet(mod) as waits:
            mod._run_tasks(jid, [(0, tasks[0])])
            healthy[0] = False  # le moteur reste muet pour la suite
            mod._run_tasks(jid, [(1, tasks[1]), (2, tasks[2])])
        job = mod._jobs[jid]
        assert [r["stage"] for r in job["results"]] == ["a→hub"] * 3, job["results"]
        assert job["status"] == "done" and job["done"] == 3, job
        assert router.n == {"engine": 2, "fallback": 3}, router.calls
        assert waits == [mod.ENGINE_WAIT_JOB_S], waits
        assert vd.read_usage(mod)["by_stage"] == {"a→hub": {"n": 3, "ok": 3}}


def test_job_sans_repli_une_tache_en_attente_epuisee_n_est_pas_lancee():
    """La garantie d'avant tient sans VOLTRON_FALLBACK_MODEL : moteur muet et
    attente déjà épuisée → la tâche n'est pas lancée, échec transitoire."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = vd.Router(mod, dying, vd.static(vd.GOOD), vd.static(vd.GOOD))
        mod.chat = router
        healthy = [True]
        mod.engine_healthy = lambda timeout=2: healthy[0]
        jid, tasks = _job(mod, 3)
        with moteur_muet(mod) as waits:
            mod._run_tasks(jid, [(0, tasks[0])], count_usage=False)
            healthy[0] = False
            mod._run_tasks(jid, [(1, tasks[1]), (2, tasks[2])], count_usage=False)
        stages = [r["stage"] for r in mod._jobs[jid]["results"]]
        assert stages == ["engine-error", "engine-down", "engine-down"], stages
        assert all(r["transient"] for r in mod._jobs[jid]["results"]), stages
        assert router.n == {"engine": 1} and waits == [mod.ENGINE_WAIT_JOB_S], (
            router.calls, waits)
        assert "repli" not in mod._jobs[jid]["results"][0]["detail"]


# ------------------------------------------------------------------ 8

def test_le_lot_n_attend_qu_une_fois_puis_passe_au_repli():
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(vd.GOOD))
        waits = []

        def slow_wait(wait_s):
            # les deux éléments entrent dans l'attente ENSEMBLE : une seule
            # attente, en parallèle — jamais une par élément en série
            waits.append(wait_s)
            time.sleep(0.05)
            return False

        with vd.patched(mod, "_wait_engine", slow_wait):
            res = mod._run_batch({"type": "extract", "fields": ["modele", "date"]},
                                 [vd.DATA, vd.DATA], "test: ")
        assert [r["stage"] for r in res["results"]] == ["a→hub", "a→hub"], res
        assert res["ok"] is True and res["failed"] == [], res
        assert router.n == {"engine": 4, "fallback": 2}, router.calls
        assert waits == [mod.ENGINE_WAIT_SYNC_S] * 2, waits


def test_lot_plusieurs_vagues_pas_de_seconde_attente():
    """8 éléments = 2 vagues de JOB_CONCURRENCY threads : la 2e vague trouve le
    drapeau `engine_outage` déjà posé par la 1re. Elle ne repasse donc NI par
    `ensure_engine` (auto-guérison : jusqu'à 240 s en prod) NI par l'attente du
    rejeu — même règle qu'un job en fond (_run_tasks.one) : repli direct."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(vd.GOOD))
        paths = []
        real = mod.run_task

        def counting(t, allow_hub_fallback=False):
            paths.append(allow_hub_fallback)
            return real(t, allow_hub_fallback)

        mod.run_task = counting
        waits = []

        def slow_wait(wait_s):
            # assez lente pour que les 6 threads de la 1re vague entrent tous
            # dans l'attente avant que l'un d'eux pose le drapeau
            waits.append(wait_s)
            time.sleep(0.05)
            return False

        with vd.patched(mod, "_wait_engine", slow_wait):
            res = mod._run_batch(EXTRACT, [vd.DATA] * 8, "test: ")
        assert [r["stage"] for r in res["results"]] == ["a→hub"] * 8, res
        assert [r["item"] for r in res["results"]] == list(range(8)), res
        assert paths.count(True) == 8, paths
        assert paths.count(False) == mod.JOB_CONCURRENCY, (
            f"{paths.count(False)} passages par le chemin nominal : une vague "
            f"suivante a repaie l'auto-guérison d'ensure_engine")
        assert len(waits) == mod.JOB_CONCURRENCY, waits
        assert router.n["fallback"] == 8, router.calls


def test_le_compteur_range_le_repli_sous_son_etage():
    with scratch() as d:
        mod = vd.load_module(d)
        mod._bump_usage("extract", True, stage="a→hub")
        mod._bump_usage("extract", False, stage="engine-error")
        u = vd.read_usage(mod)
        assert u["by_stage"] == {"a→hub": {"n": 1, "ok": 1},
                                 "engine-error": {"n": 1, "ok": 0}}, u
        assert mod._RESULT_SCHEMA["properties"]["stage"]["enum"].count("a→hub") == 1
        assert "VOLTRON_FALLBACK_MODEL" in mod.CAPABILITIES["chain"]


def test_http_et_job_portent_le_stage_a_hub():
    """Instance À PART (port éphémère de boucle locale, routeur à la place de
    `chat`) : /v1/task, /v1/tasks, /v1/jobs et le compte /v1/usage."""
    with scratch() as d:
        mod = vd.load_module(d)
        arm_fb(mod, dying, vd.static(vd.GOOD))
        mod.Handler.log_message = lambda self, fmt, *args: None
        srv = mod.ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            port = srv.server_address[1]
            with moteur_muet(mod):
                res = vd._post(port, "/v1/task", vd.extract_task())
                assert res["stage"] == "a→hub" and res["ok"] is True, res
                chat = {"model": mod.FACADE_MODEL, "messages": [
                    {"role": "user", "content": json.dumps(vd.extract_task())}]}
                res = vd._post(port, "/v1/chat/completions", chat)
                assert json.loads(res["choices"][0]["message"]["content"])["stage"] == "a→hub", res
                lot = {"type": "extract", "fields": ["modele", "date"],
                       "items": [vd.DATA, vd.DATA]}
                res = vd._post(port, "/v1/tasks", lot)
                assert [r["stage"] for r in res["results"]] == ["a→hub", "a→hub"], res
                job = vd._post(port, "/v1/jobs", {"name": "fb", "tasks": [vd.extract_task(),
                                                                         vd.extract_task()]})
                for _ in range(200):
                    if mod._jobs[job["job_id"]]["status"] == "done":
                        break
                    time.sleep(0.05)
                done = mod._jobs[job["job_id"]]
                assert [r["stage"] for r in done["results"]] == ["a→hub", "a→hub"], done["results"]
            u = vd.read_usage(mod)
            assert u["by_stage"] == {"a→hub": {"n": 6, "ok": 6}}, u
            assert u["job_tasks"] == 2 and u["ok"] == 6, u
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/usage",
                                        timeout=10) as r:
                assert json.load(r)["by_stage"] == u["by_stage"]
        finally:
            srv.shutdown()
            srv.server_close()


def test_la_garde_de_boucle_couvre_aussi_le_repli():
    """VOLTRON_FALLBACK_MODEL=voltron-harness se renverrait la tâche à soi-même."""
    with scratch() as d:
        mod = vd.load_module(d)

        def _no_bind(*args, **kwargs):
            raise AssertionError("le serveur a démarré : la garde de boucle n'a pas tenu")

        with vd.patched(mod, "FALLBACK_MODEL", mod.FACADE_MODEL), \
                vd.patched(mod, "ThreadingHTTPServer", _no_bind):
            try:
                mod.main()
            except SystemExit as exc:
                assert exc.code == 2, exc.code
            else:
                raise AssertionError("FALLBACK_MODEL=voltron-harness : démarré sans refus")


# ------------------------------------------------------- 9 : charge côté hub

EXTRACT = {"type": "extract", "fields": ["modele", "date"]}


def test_un_seul_appel_de_repli_en_vol():
    """Mellum plafonne à 2 au hub et ce plafond est partagé avec son siège : le
    repli n'en occupe qu'UN — les tâches d'un lot font la queue."""
    with scratch() as d:
        mod = vd.load_module(d)
        inflight, peak, lock = [0], [0], threading.Lock()

        def slow(n, call):
            with lock:
                inflight[0] += 1
                peak[0] = max(peak[0], inflight[0])
            time.sleep(0.08)
            with lock:
                inflight[0] -= 1
            return vd.GOOD

        router = arm_fb(mod, dying, slow)
        with moteur_muet(mod):
            res = mod._run_batch(EXTRACT, [vd.DATA] * 6, "test: ")
        assert [r["stage"] for r in res["results"]] == ["a→hub"] * 6, res
        assert peak[0] == 1, f"{peak[0]} appels de repli en vol : plafond dépassé"
        assert router.n["fallback"] == 6, router.calls

        # le nombre de slots est un réglage : 3 slots → 3 en vol, jamais plus
        three = threading.Event()

        def until_three(n, call):
            with lock:
                inflight[0] += 1
                peak[0] = max(peak[0], inflight[0])
                if inflight[0] >= 3:
                    three.set()
            three.wait(5)  # seul un 3e appel simultané ouvre la porte
            with lock:
                inflight[0] -= 1
            return vd.GOOD

        peak[0] = 0
        mod._fallback_gate = threading.Semaphore(3)
        router = arm_fb(mod, dying, until_three)
        with moteur_muet(mod):
            res = mod._run_batch(EXTRACT, [vd.DATA] * 6, "test: ")
        assert [r["stage"] for r in res["results"]] == ["a→hub"] * 6, res
        assert peak[0] == 3 and three.is_set(), (peak[0], three.is_set())


def test_queue_bornee_un_repli_sature_reste_un_echec_transitoire():
    """La queue du repli a une borne : plutôt que d'empiler les threads sur le
    modèle du voisin, la tâche rend son échec d'engine, transitoire."""
    with scratch() as d:
        mod = vd.load_module(d)

        def slow(n, call):
            time.sleep(0.5)
            return vd.GOOD

        router = arm_fb(mod, dying, slow)
        with moteur_muet(mod), vd.patched(mod, "FALLBACK_QUEUE_WAIT_S", 0.1):
            res = mod._run_batch(EXTRACT, [vd.DATA] * 3, "test: ")
        stages = [r["stage"] for r in res["results"]]
        assert stages.count("a→hub") == 1 and stages.count("engine-error") == 2, res
        for r in res["results"]:
            if not r["ok"]:
                assert r["transient"] is True and "aucun slot libre" in r["detail"], r
                assert "appel engine échoué" in r["detail"], r
        assert router.n["fallback"] == 1, "les tâches saturées n'ont pas appelé le hub"


def test_plafond_de_repli_par_job():
    """Le repli garde une requête vivante, il ne délocalise pas un lot entier."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(vd.GOOD))
        healthy = [True]
        mod.engine_healthy = lambda timeout=2: healthy[0]
        jid, tasks = _job(mod, 4)
        with moteur_muet(mod), vd.patched(mod, "FALLBACK_JOB_CAP", 2):
            mod._run_tasks(jid, [(0, tasks[0])])
            healthy[0] = False
            mod._run_tasks(jid, [(1, tasks[1]), (2, tasks[2]), (3, tasks[3])])
        results = {r["task"]: r for r in mod._jobs[jid]["results"]}
        assert {i: r["stage"] for i, r in results.items()} == {
            0: "a→hub", 1: "a→hub", 2: "engine-down", 3: "engine-down"}, results
        assert router.n == {"engine": 2, "fallback": 2}, router.calls
        for i in (2, 3):
            r = results[i]
            assert r["transient"] is True, r
            assert "plafond de 2 tâches par job atteint" in r["detail"], r
        assert mod._jobs[jid]["fallback_used"] == 2

        # même garde quand la tâche épuise SON PROPRE budget d'attente
        healthy[0] = True  # moteur « revenu » : le job repart par le chemin normal
        jid, tasks = _job(mod, 2)
        with moteur_muet(mod), vd.patched(mod, "FALLBACK_JOB_CAP", 1):
            mod._run_tasks(jid, [(0, tasks[0])])
            mod._run_tasks(jid, [(1, tasks[1])])  # moteur « revenu » puis muet
        results = {r["task"]: r for r in mod._jobs[jid]["results"]}
        assert results[0]["stage"] == "a→hub", results
        assert results[1]["stage"] == "engine-error" and results[1]["transient"] is True, results
        assert "plafond de 1 tâches par job atteint" in results[1]["detail"], results
        assert router.n["fallback"] == 3, router.calls

        # 0 = sans plafond
        jid, tasks = _job(mod, 3)
        healthy[0] = True
        with moteur_muet(mod), vd.patched(mod, "FALLBACK_JOB_CAP", 0):
            mod._run_tasks(jid, [(0, tasks[0])])
            healthy[0] = False
            mod._run_tasks(jid, [(1, tasks[1]), (2, tasks[2])])
        assert [r["stage"] for r in mod._jobs[jid]["results"]] == ["a→hub"] * 3
        assert router.n["fallback"] == 6, router.calls


def test_job_l_echec_du_repli_reste_lisible():
    """Moteur muet ET repli muet : la tâche du job n'est pas perdue, son résultat
    dit pourquoi le repli ne l'a pas sauvée."""
    with scratch() as d:
        mod = vd.load_module(d)
        router = arm_fb(mod, dying, vd.static(BLIP))
        mod.engine_healthy = lambda timeout=2: False
        jid, tasks = _job(mod, 2)
        mod._jobs[jid]["engine_outage"] = True
        with moteur_muet(mod) as waits:
            # tâche d'indice 1 : le résultat doit rester attaché à LA tâche 1
            mod._run_tasks(jid, [(1, tasks[1])], count_usage=False)
        r = mod._jobs[jid]["results"][0]
        assert r["stage"] == "engine-down" and r["ok"] is False, r
        assert r["transient"] is True, "l'appelant re-POSTe une fois le moteur revenu"
        assert r["detail"].startswith("tâche 1: attente d'engine épuisée pour ce job"), r
        assert r["detail"].count("repli hub mellum-test échoué") == 1, r
        assert r["task"] == 1, "l'index de tâche ne doit pas être écrasé par le motif"
        assert router.n == {"fallback": 1} and waits == [], (router.calls, waits)

        # même garde sur le SUCCÈS du repli : le résultat est celui de la tâche 1
        router = arm_fb(mod, dying, vd.static(vd.GOOD))
        mod._run_tasks(jid, [(0, tasks[0])], count_usage=False)
        assert [(r["task"], r["stage"]) for r in mod._jobs[jid]["results"]] == [
            (1, "engine-down"), (0, "a→hub")], mod._jobs[jid]["results"]


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))
