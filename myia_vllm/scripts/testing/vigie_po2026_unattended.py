#!/usr/bin/env python3
"""vigie_po2026_unattended.py -- the seat's vigie between two agent cycles, without any model.

The agent's cycle runs `vigie_po2026_probe.py` every 2 h (Q-CADENCE asks whether 4 h). Between two
cycles nobody looks: an episode that starts at :05 is read at the next tir, up to 2 h (4 h) later.
This wrapper runs the same probe on a schedule, so the alert delay no longer depends on the cadence.

Standard library only. Read-only on the watched services. Without `--post` nothing leaves the seat.

What one run does
  1. takes the lock and releases it at the end (a run that finds it fresh exits 4; a lock older
     than `--lock-stale-min` belongs to a dead run);
  2. runs the probe in process -- same keys, same User-Agent, its OWN state file, so the agent's
     cadence measure (seeded from its previous cycle) is not disturbed by 15-minute points;
  3. reads the verdict with the seat's rules:
       - ROUGE is announced at once; JAUNE only after a second JAUNE run (`--confirm-wait` seconds
         later, same invocation). One JAUNE between two VERT is an isolated reading, written to the
         journal as such -- except three of them in 2 h: the service is unstable, that is announced;
         that episode spends the three readings: closed, the count starts again (until 30 Dec each
         new isolated reading opened a new episode on the readings of the last one);
       - `cadence-*` and `counter-decreased` follow 2 h of points, never 15 min; a counter that
         gives the same reading `--freeze-readings` times is a stall (`trend-frozen-<n>min`); in
         `--quiet-cadence` (the nightly snapshot, where the counter is expected to freeze) neither
         is decided;
       - an announced episode ends on the second VERT in a row: the first keeps it open, written
         only (30 Dec 00:15Z, one green reading closed an episode 75 s before a yellow one); an
         episode never announced ends on the first VERT; while it lasts the episode is recalled at
         most once every `--remind-after-h` hours; an announcement that failed is retried next run;
  4. appends one JSON line to the journal, whatever the verdict. The agent reads them at each tir:
       python -I vigie_po2026_unattended.py --state <file.json> --since 2026-12-29T17:25:00Z
  5. with `--post` only: writes the announcement on the workspace dashboard (ROUGE also on the
     global one), at most `--max-posts-per-day` times a day -- the end of an announced episode is
     always written and is not counted: an alert would else stay open without its end (30 Dec, the
     journal replayed with the cap of 6). The post goes through the fleet's one
     dashboard transport (roo-extensions `detect-approval-stalls.py`); the seat's organ env file is
     read in process: no secret is printed and none is on a command line.

Exit code  0 VERT, nothing announced · 1 JAUNE · 2 ROUGE · 3 an announcement could not be posted
          4 skipped: the lock is held · 5 the probe itself raised.

Usage
  python -I vigie_po2026_unattended.py --state <file.json>              # journal only
  python -I vigie_po2026_unattended.py --state <file.json> --post       # journal + announcements
  Everything after `--` goes to the probe (e.g. `-- --skip-mellum`).

Not read quickly by a hanging service: the probe waits up to 90 s per embeddings call, so a
service that stops answering without refusing is read about 15 min after it stops; one that
refuses at once is read in seconds. The launcher of the scheduled task never waits (VBS): the
journal's last line is the health signal, not the task's LastTaskResult.

Deployment: `scripts/monitoring/register_vigie_unattended.ps1` copies this file and the probe
outside the tree and registers a user-level task; dry-run by default, journal-only unless `-Post`.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = HERE / 'vigie_po2026_probe.py'
UTC = dt.timezone.utc
CODES = {'VERT': 0, 'JAUNE': 1, 'ROUGE': 2}
TREND_PREFIXES = ('cadence-', 'counter-decreased')
KEEP = ('emb public summary', 'emb lan summary', 'qdrant lan /healthz', 'qdrant proxy /healthz',
        'qdrant roo_tasks', 'qdrant vector-search', 'qdrant collections',
        'mellum lan generation', 'mellum loopback generation', 'cadence')
BAD_HTTP = re.compile(r'HTTP (?!200\b|401\b)\d{3}')
VERDICT_LINE = re.compile(r'^VERDICT=(\w+) exit=(\d+) reasons=(\[.*\])$')
READING_UTC = re.compile(r'utc=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)')
TREND_WINDOW_S = 2 * 3600.0          # the trend motives are read over this span of points
TREND_MIN_SPAN_S = 3600.0            # below it a rate says nothing
POINTS_KEEP_S = 26 * 3600.0          # points kept in the state file
ISOLATED_WINDOW_S = 2 * 3600.0       # isolated JAUNE are counted over this span
ISOLATED_UNSTABLE = 3                # this many in the window: unstable, announced
ANNOUNCED = ('alert', 'recover', 'remind')
CLIENT = 'vigie-po2026-unattended'
MOTIVES = [  # (regular expression on one reason, French words with the captured groups)
    (r'^lan-warm-latency-([\d.]+)ms$', r'voie LAN tiède trop lente ({0} ms, plafond 300 ms)'),
    (r'^embeddings-one-route-down$', r'une des deux voies des embeddings ne répond pas'),
    (r'^embeddings-both-routes-down$', r'les deux voies des embeddings ne répondent pas'),
    (r'^qdrant-one-route-down$', r'une des deux voies de Qdrant ne répond pas'),
    (r'^qdrant-both-routes-down$', r'les deux voies de Qdrant ne répondent pas'),
    (r'^qdrant-roo-tasks-unreadable$', r'la collection roo_tasks est illisible'),
    (r'^ws-unreadable-(\d+)$', r'{0} espaces de travail illisibles dans Qdrant'),
    (r'^ws-total-zero$', r'plus aucun point dans les espaces de travail'),
    (r'^ws-total-collapse-(\d+)->(\d+)$', r'effondrement des points des espaces de travail ({0} vers {1})'),
    (r'^vector-search-slow-([\d.]+)s$', r'recherche vectorielle lente ({0} s, plafond 20 s)'),
    (r'^vector-search-first-(\d+)$', r'recherche vectorielle refusée au premier essai (HTTP {0})'),
    (r'^vector-search-(\d+)$', r'recherche vectorielle refusée (HTTP {0})'),
    (r'^vector-search-embedding-failed$', r'recherche vectorielle : les embeddings ne répondent pas'),
    (r'^mellum-(lan|loopback)-unparsable$', r'modèle du siège : réponse illisible ({0})'),
    (r'^mellum-(lan|loopback)-wrong-answer$', r'modèle du siège : réponse fausse ({0})'),
    (r'^mellum-(lan|loopback)-no-key-control-(\d+)$', r'modèle du siège : répond sans clé ({0}, HTTP {1})'),
    (r'^(public|lan)-no-key-control-(\d+)$', r'embeddings : répond sans clé ({0}, HTTP {1})'),
    (r'^trend-2h-negative$', r'le compteur roo_tasks baisse sur 2 h'),
    (r'^trend-2h-cadence-(\d+)ptsph$', r'indexation trop lente sur 2 h ({0} points par heure, plancher 100)'),
    (r'^trend-frozen-(\d+)min$', r'le compteur roo_tasks ne bouge plus depuis {0} min'),
    (r'^counter-decreased$', r'le compteur roo_tasks a baissé entre deux lectures'),
    (r'^cadence-(\d+)ptsph$', r'indexation lente entre deux lectures ({0} points par heure)'),
    (r'^unstable: (\d+) isolated JAUNE in (\d+) h$', r'{0} lectures jaunes isolées en {1} h'),
]
ROUTE_WORDS = {'lan': 'voie LAN', 'loopback': 'bouclage', 'public': 'voie publique'}
_LOG = None


# ---------------------------------------------------------------- clocks, files, lock
def now_dt(text=None):
    if text:
        return dt.datetime.fromisoformat(text.replace('Z', '+00:00'))
    return dt.datetime.now(UTC)


def stamp(moment):
    return moment.strftime('%Y-%m-%dT%H:%M:%SZ')


def clock(moment):
    return moment.strftime('%H:%MZ')


def day(moment):
    return moment.strftime('%d/%m')


def num(value):
    """32 404 535 -- the separator of the seat's reports."""
    return '{:,}'.format(int(value)).replace(',', '\u202f')


def new_state():
    return {'pending': None, 'alert': None, 'isolated': [], 'points': [], 'day': None, 'runs': 0}


def read_json(path, default):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    """Written whole, then moved in place: a run cut short leaves the previous state."""
    tmp = str(path) + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def append_line(path, data):
    with open(path, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(data, ensure_ascii=False) + '\n')


def say(text):
    print(text)
    if _LOG is not None:
        _LOG.write(text + '\n')
        _LOG.flush()


def take_lock(path, stale_s):
    """True when this run holds the lock. A lock older than `stale_s` belongs to a dead run."""
    try:
        age = time.time() - os.path.getmtime(path)
    except OSError:
        age = None
    if age is not None and age < stale_s:
        return False
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(str(os.getpid()))
    return True


def release_lock(path):
    """Removes the lock of THIS run only (its own pid written in it)."""
    try:
        with open(path, encoding='utf-8') as fh:
            mine = fh.read().strip() == str(os.getpid())
        if mine:
            os.remove(path)
    except OSError:
        pass


def wait(seconds):
    time.sleep(seconds)


# ---------------------------------------------------------------- the probe
def load_probe(path=PROBE):
    spec = importlib.util.spec_from_file_location('vigie_po2026_probe', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_probe(probe, probe_state, extra, probe_path=PROBE):
    """One probe pass in process: (verdict, reasons, the lines worth keeping, reading time)."""
    argv, out = sys.argv, io.StringIO()
    sys.argv = [str(probe_path), '--state', str(probe_state), *extra]
    try:
        with contextlib.redirect_stdout(out):
            probe.main()
    finally:
        sys.argv = argv
    lines = out.getvalue().splitlines()
    verdict = reasons = None
    for line in lines:
        m = VERDICT_LINE.match(line)
        if m:
            verdict, reasons = m.group(1), [str(r) for r in ast.literal_eval(m.group(3))]
    if verdict not in CODES:
        raise RuntimeError('the probe printed no verdict (last line: %r)'
                           % (lines[-1][:120] if lines else ''))
    reasons = [] if reasons == ['none'] else reasons      # the probe's way to say "no reason"
    read = READING_UTC.search(lines[0]) if lines else None
    kept = [l for l in lines if l.startswith(KEEP) or BAD_HTTP.search(l)]
    return verdict, reasons, kept, (read.group(1) if read else None)


def parse_point(lines, moment):
    """[epoch, roo_tasks points, ws_total points] -- None where the line is absent."""
    pts = ws = None
    for line in lines:
        m = re.search(r'roo_tasks: HTTP 200 \S+ points=(\d+)', line)
        if m:
            pts = int(m.group(1))
        m = re.match(r'qdrant collections total=\d+ ws_count=\d+ ws_total=(\d+)', line)
        if m:
            ws = int(m.group(1))
    return [round(moment.timestamp(), 3), pts, ws]


# ---------------------------------------------------------------- reading rules
def quiet_bounds(moment, window):
    """(start, end) in UTC of the daily quiet window HH:MM-HH:MM around or before `moment`."""
    if not window:
        return None
    try:
        (sh, sm), (eh, em) = [tuple(int(x) for x in part.split(':')) for part in window.split('-')]
    except ValueError:
        raise SystemExit('--quiet-cadence must read HH:MM-HH:MM (UTC), or be empty')
    start = moment.replace(hour=sh, minute=sm, second=0, microsecond=0)
    if start > moment:
        start -= dt.timedelta(days=1)
    minutes = (eh * 60 + em - sh * 60 - sm) % (24 * 60)
    return start, start + dt.timedelta(minutes=minutes or 1440)


def trend(points, now_s, floor_pts_h, quiet_end_s=0.0):
    """What the last 2 h of points say about roo_tasks (None: fewer than two points).

    `readable`: the window spans an hour at least -- below it a rate says nothing.
    `ok`: the counter grew, at `floor_pts_h` at least.
    `same`, `same_min`: how many consecutive readings give the same count, over how long.
    The window starts after `quiet_end_s`: the expected nightly freeze is not a stall.
    """
    start = max(now_s - TREND_WINDOW_S, quiet_end_s)
    window = [p for p in points if start <= p[0] <= now_s + 60 and isinstance(p[1], int)]
    if len(window) < 2 or window[-1][0] < now_s - 120:
        return None
    hours = (window[-1][0] - window[0][0]) / 3600.0
    delta = window[-1][1] - window[0][1]
    same = 0
    for point in reversed(window):
        if point[1] != window[-1][1]:
            break
        same += 1
    return {'readable': hours >= TREND_MIN_SPAN_S / 3600.0, 'hours': round(hours, 2),
            'delta': delta, 'rate': round(delta / hours) if hours > 0 else None,
            'ok': (delta >= 0 and delta / hours >= floor_pts_h) if hours > 0 else True,
            'same': same, 'same_min': round((window[-1][0] - window[-same][0]) / 60.0)}


def adjust(verdict, reasons, trend_, in_quiet, freeze_readings, freeze_min):
    """The unattended verdict: (verdict, reasons kept, probe reasons dropped). ROUGE reasons
    are never touched; a trend motive follows the 2 h trend, or is dropped when the window
    cannot be read yet, or inside the quiet window."""
    dropped = [r for r in reasons if r.startswith(TREND_PREFIXES)]
    kept = [r for r in reasons if not r.startswith(TREND_PREFIXES) and r != 'none']
    if trend_ is not None and not in_quiet:
        if trend_['readable'] and not trend_['ok']:
            kept.append('trend-2h-negative' if trend_['delta'] < 0
                        else 'trend-2h-cadence-%dptsph' % trend_['rate'])
        elif freeze_readings and trend_['same'] >= freeze_readings and trend_['same_min'] >= freeze_min:
            kept.append('trend-frozen-%dmin' % trend_['same_min'])
    if kept and verdict == 'VERT':
        verdict = 'JAUNE'                   # a motive added here makes the reading yellow
    if not kept and verdict != 'ROUGE':
        return 'VERT', [], dropped
    return verdict, kept, dropped


def decide(state, verdict, reasons, reading, now_s, remind_after_s):
    """What one reading commands: (actions, new state, notes). Pure.

    `confirm`: a second run decides. `isolated`: one JAUNE between two VERT, written only.
    `alert`: announce -- also again when the episode gets worse or was never announced.
    `watch`: an unstable episode stays open on a VERT reading, and so does an announced episode on
    its first VERT (`alert['vert']` holds that reading). `remind`: recall it.
    `recover`: the second VERT in a row ends an announced episode, the first ends one never announced.
    An unstable episode spends the isolated readings that opened it: closed, they are not counted
    again (until 30 Dec each new isolated reading opened a new episode on the readings of the last one).
    """
    st = json.loads(json.dumps(state))
    st.setdefault('isolated', [])
    acts, notes = [], []
    alert, pending = st.get('alert'), st.get('pending')
    st['runs'] = st.get('runs', 0) + 1
    if verdict == 'VERT':
        if alert:
            since_s = now_dt(alert['since']).timestamp()
            if alert.get('unstable') and now_s - since_s < ISOLATED_WINDOW_S:
                acts.append('watch')
                notes.append('unstable episode opened at %s: VERT at %s, it stays open until %s'
                             % (alert['since'], reading, stamp(now_dt(alert['since'])
                                + dt.timedelta(seconds=ISOLATED_WINDOW_S))))
            elif alert.get('posted_s') is not None and not alert.get('unstable') \
                    and not alert.get('vert'):
                acts.append('watch')        # announced: one green reading does not end the episode
                alert['vert'] = reading
                notes.append('first VERT since the announcement: %s announced, the episode stays open '
                             'until the next reading' % alert['level'])
            else:
                acts.append('recover')
                st['last_closed'] = dict(alert, end=alert.get('vert') or reading, closed=reading)
                st['alert'] = None
                if st['last_closed'].get('unstable'):
                    st['isolated'] = []     # the episode accounted for the readings that opened it
        elif pending:
            st['isolated'] = [t for t in st['isolated'] if t >= now_s - ISOLATED_WINDOW_S] + [now_s]
            notes.append('isolated: JAUNE at %s (%s), VERT at %s'
                         % (pending['ts'], ', '.join(pending['reasons']), reading))
            if len(st['isolated']) >= ISOLATED_UNSTABLE:
                acts.append('alert')
                st['alert'] = {'level': 'JAUNE', 'unstable': True,
                               'since': stamp(dt.datetime.fromtimestamp(st['isolated'][0], UTC)),
                               'first': sorted(set(pending['reasons']))
                               + ['unstable: %d isolated JAUNE in %d h'
                                  % (len(st['isolated']), int(ISOLATED_WINDOW_S // 3600))],
                               'posted_s': None}
            else:
                acts.append('isolated')
        st['pending'] = None
    else:
        st['pending'] = None
        if alert:
            alert.pop('vert', None)         # a reading that is not VERT cancels the first green
            if verdict == 'ROUGE' and alert['level'] != 'ROUGE':
                acts.append('alert')
                notes.append('gets worse: %s announced, ROUGE now' % alert['level'])
                alert.update(level='ROUGE', worse=True)
            elif alert.get('posted_s') is None:
                acts.append('alert')          # never announced: said again at the next run
            elif now_s - alert['posted_s'] >= remind_after_s:
                acts.append('remind')
            if verdict == 'JAUNE':
                notes.append('still degraded: %s announced, JAUNE now (%s)'
                             % (alert['level'], ', '.join(reasons)))
        elif verdict == 'ROUGE':
            acts.append('alert')
            st['alert'] = {'level': 'ROUGE', 'since': reading, 'first': reasons, 'posted_s': None}
        elif pending and pending['verdict'] == 'JAUNE':
            acts.append('alert')
            st['alert'] = {'level': 'JAUNE', 'since': pending['ts'],
                           'first': sorted(set(pending['reasons'] + reasons)), 'posted_s': None}
        else:
            acts.append('confirm')
            st['pending'] = {'verdict': 'JAUNE', 'ts': reading, 'reasons': reasons}
    return acts, st, notes


# ---------------------------------------------------------------- words
def explain(reason):
    """One reason in plain French words; an unknown reason is given as it is."""
    for pattern, words in MOTIVES:
        m = re.match(pattern, reason)
        if m:
            groups = [ROUTE_WORDS.get(g, g) for g in m.groups()]
            return words.format(*[g.replace('.', ',') for g in groups])
    return reason


def summarize(lines):
    """The measures of one reading in plain French words: no address, no key."""
    out = []
    for line in lines:
        m = re.match(r'emb (public|lan) summary: first=(\d+) ms warm=(\d+) ms series=\[([^\]]*)\]', line)
        if m:
            out.append('%s : tiède %s ms (série %s)'
                       % ('voie publique' if m.group(1) == 'public' else 'voie LAN',
                          m.group(3), '/'.join(m.group(4).split(', '))))
            continue
        m = re.match(r'qdrant (lan|proxy) /healthz: HTTP (\d+) (\d+) ms', line)
        if m:
            out.append('Qdrant santé %s : HTTP %s en %s ms'
                       % ('LAN' if m.group(1) == 'lan' else 'voie publique', m.group(2), m.group(3)))
            continue
        m = re.match(r'qdrant roo_tasks: HTTP (\d+) status=(\w+) points=(\d+)', line)
        if m:
            out.append('roo_tasks : HTTP %s, %s, %s points' % (m.group(1), m.group(2), num(m.group(3))))
            continue
        m = re.match(r'qdrant vector-search roo_tasks: HTTP (\d+) ([\d.]+) s', line)
        if m:
            out.append('recherche vectorielle : HTTP %s en %s s'
                       % (m.group(1), m.group(2).replace('.', ',')))
            continue
        m = re.match(r'mellum (lan|loopback) generation: HTTP (\d+) ([\d.]+) s match=(\w+)', line)
        if m:
            out.append('modèle du siège (%s) : HTTP %s en %s s, réponse %s'
                       % (ROUTE_WORDS[m.group(1)], m.group(2), m.group(3).replace('.', ','),
                          'juste' if m.group(4) == 'True' else 'fausse'))
            continue
        if BAD_HTTP.search(line):
            out.append('échec lu : ' + line[:120])
    return out


def minutes_between(start, end):
    a = dt.datetime.fromisoformat(start.replace('Z', '+00:00'))
    b = dt.datetime.fromisoformat(end.replace('Z', '+00:00'))
    return int(round((b - a).total_seconds() / 60.0))


def hours_words(minutes):
    whole, rest = divmod(int(minutes), 60)
    if whole == 0:
        return '%d min' % rest
    if rest == 0:
        return '%d h' % whole
    return '%d h %02d' % (whole, rest)


def build_post(kind, state, lines, reading, reasons, machine, workspace, confirm_wait):
    """The dashboard arguments of one announcement. The first line carries no hour: it names
    the lane and says that a script, not a model, writes."""
    moment = now_dt(reading)
    lane = '%s:%s' % (machine, workspace)
    footer = ('Post écrit par un script, sans modèle — vigie_po2026_unattended.py.\nLane: %s' % lane)
    message_id = '%s-%s-unattended-%s-%s' % (
        machine.replace('myia-', '').replace('-', ''), workspace, kind,
        moment.strftime('%Y%m%dt%H%M%Sz'))
    measured = 'Mesure à %s : %s.' % (clock(moment), ' ; '.join(summarize(lines)) or 'aucune ligne de mesure')
    arguments = {'action': 'append', 'type': 'workspace', 'workspace': workspace,
                 'messageId': message_id}
    if kind == 'recover':
        closed = state['last_closed']
        began = now_dt(closed['since'])
        what = ('rouge' if closed['level'] == 'ROUGE' else 'jaune') + (', instable,' if closed.get('unstable') else '')
        again = closed.get('closed', reading) != closed.get('end', reading)
        read = 'la vigie a lu VERT à %s%s' % (
            clock(now_dt(closed.get('end', reading))), ', puis à %s' % clock(moment) if again else '')
        arguments.update(tags=['INFO'], content=(
            '[INFO] %s — surveillance sans modèle : vigie du siège de retour au vert\n\n'
            "L'épisode %s ouvert le %s à %s est terminé : %s, %s après son début.\n"
            'Motifs à l\'ouverture : %s.\n%s\n%s'
            % (lane, what, day(began), clock(began), read,
               hours_words(minutes_between(closed['since'], closed.get('end', reading))),
               ' ; '.join(explain(r) for r in closed['first']), measured, footer)))
        return arguments
    alert = state['alert']
    rouge = alert['level'] == 'ROUGE'
    began = now_dt(alert['since'])
    opened = 'le %s à %s' % (day(began), clock(began))
    if kind == 'remind':
        head = '[WARN] %s — surveillance sans modèle : vigie du siège toujours %s' % (
            lane, 'au rouge' if rouge else 'au jaune')
        what = ("L'épisode %s ouvert %s dure depuis %s : la vigie lit encore %s à %s."
                % ('rouge' if rouge else 'jaune', opened,
                   hours_words(minutes_between(alert['since'], reading)), alert['level'], clock(moment)))
        motives = reasons
    else:
        head = '[%s] %s — surveillance sans modèle : vigie du siège %s' % (
            'ERROR' if rouge else 'WARN', lane, 'au rouge' if rouge else 'au jaune, confirmé')
        motives = alert['first']
        if rouge and alert.get('worse'):
            what = "L'épisode jaune ouvert %s s'aggrave : la vigie lit ROUGE à %s." % (opened, clock(moment))
        elif rouge:
            what = 'La vigie a lu ROUGE à %s%s.' % (
                clock(moment), '' if alert['since'] == reading else ' (première lecture %s)' % opened)
        elif alert.get('unstable'):
            head = '[WARN] %s — surveillance sans modèle : vigie du siège au jaune, service instable' % lane
            what = ("Des lectures jaunes isolées se répètent depuis %s : la dernière lecture est "
                    'VERT à %s, l\'épisode reste ouvert 2 h au plus.' % (opened, clock(moment)))
        else:
            what = ('Deux passages de la vigie à %d min d\'écart ont lu le jaune (le premier %s).'
                    % (round(confirm_wait / 60.0), opened))
    arguments.update(tags=['ERROR' if rouge else 'WARN'], content=(
        '%s\n\nCe qui se passe : %s\nMotifs : %s.\n%s\n'
        'Ce script ne fait rien d\'autre : il mesure et prévient, il ne redémarre rien '
        "et n'écrit à personne.\n"
        'Suite : la lane %s relit son journal au prochain cycle et applique ses règles '
        '(écrire à po-2023:vllm si la voie LAN reste jaune, ou sur un 502 public relu).\n%s'
        % (head, what, ' ; '.join(explain(r) for r in motives), measured, lane, footer)))
    if rouge:
        arguments['crossPost'] = [{'type': 'global'}]
    return arguments


# ---------------------------------------------------------------- the store
def _load_module(path, name):
    if not Path(path).is_file():
        raise FileNotFoundError(str(path))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def store_config(root, env_file=None):
    """(call, url, bearer, source, warning) for the announcements, from the roo-extensions
    checkout and the seat's organ env file. `(None, None, None, why, None)` when it cannot be
    built. The values are returned to the caller, never printed."""
    try:
        diag = Path(root) / 'scripts' / 'diagnostic'
        organ = _load_module(diag / 'check-degraded-escalations.py', 'organ')
        stalls = _load_module(diag / 'detect-approval-stalls.py', 'detect_approval_stalls')
        path, source = organ.resolve_env_file(env_file)
        values, warning = organ.load_organ_env_file(path, explicit=(source == 'pointer'))
        url, bearer = organ.resolve_proxy_config(None, None, values)
    except (OSError, ImportError, SyntaxError, ValueError) as exc:
        return None, None, None, '%s: %s' % (type(exc).__name__, exc), None
    if not bearer:
        return None, url, None, 'no bearer in the organ env file (source %s)' % source, warning
    return stalls.call_dashboard_tool, url, bearer, 'organ env file (source %s)' % source, warning


def author_refused(text):
    """The measured refusal of the `author` field (roo-extensions #4135, #5041): the
    parameter is named and the reason is given."""
    return isinstance(text, str) and 'assertable' in text and '"author"' in text


def deduplicated(result):
    """The tool's answer says the message id was already served (nothing written twice)."""
    text = ''.join(i.get('text', '') for i in result.get('content', []) if isinstance(i, dict))
    try:
        return json.loads(text).get('deduplicated') is True
    except (ValueError, AttributeError):
        return re.search(r'"deduplicated"\s*:\s*true', text) is not None


def post(call, url, bearer, arguments, machine, workspace):
    """One announcement: ('posted' | 'deduplicated', None) or (None, why).

    Signed with the lane when the host accepts the stamp; a host that refuses the stamp gets
    the same message unsigned (the first line and the last name the lane anyway). Any other
    refusal, or no answer: nothing is written and the reason comes back.
    """
    def send(args):
        return call(args, url, bearer, timeout=15.0, client=CLIENT, return_rejected_text=True)

    result = send(dict(arguments, author={'machineId': machine, 'workspace': workspace}))
    if isinstance(result, str):
        if not author_refused(result):
            return None, 'refused: ' + result[:200]
        result = send(arguments)
        if isinstance(result, str):
            return None, 'refused without author: ' + result[:200]
    if result is None:
        return None, 'no answer from the store'
    return ('deduplicated' if deduplicated(result) else 'posted'), None


# ---------------------------------------------------------------- the journal
def report(journal, since):
    """One line per journal entry since `since` (ISO, UTC): what the scheduled runs read."""
    try:
        with open(journal, encoding='utf-8') as fh:
            entries = [json.loads(line) for line in fh if line.strip()]
    except (OSError, ValueError):
        entries = []
    lines = []
    counts = {'VERT': 0, 'JAUNE': 0, 'ROUGE': 0}
    announced = failed = errors = 0
    last = 'none'
    for entry in entries:
        if entry.get('ts', '') < since:
            continue
        runs = [entry[k] for k in sorted(k for k in entry if k.startswith('run'))]
        read = ' -> '.join('%s %s%s' % (r['ts'][11:16], r['verdict'],
                                        '' if r['reasons'] in ([], ['none']) else ' ' + ','.join(r['reasons']))
                           for r in runs if 'verdict' in r) or '(aucune lecture)'
        posts = ', '.join('%s:%s' % (p['kind'], p['outcome']) for p in entry.get('posts', []))
        tail = (' | annoncé: ' + posts if posts else '') + (
            ' | ERREUR ' + entry['error'][:160] if entry.get('error') else '')
        lines.append('%s %s | %s | %s | %s%s' % (
            entry['ts'][:10], entry['ts'][11:16], entry.get('verdict', '--'), read,
            ','.join(entry.get('actions', [])) or '-', tail))
        if entry.get('verdict') in counts:
            counts[entry['verdict']] += 1
        announced += sum(1 for p in entry.get('posts', []) if p['outcome'] not in ('dry', 'failed'))
        failed += sum(1 for p in entry.get('posts', []) if p['outcome'] == 'failed')
        errors += 1 if entry.get('error') else 0
        last = entry['ts']
    say('\n'.join(lines))
    say('REPORT since=%s: %d passages, VERT %d / JAUNE %d / ROUGE %d, annoncés %d, en échec %d, '
        'erreurs %d, dernière lecture %s' % (since, len(lines), counts['VERT'], counts['JAUNE'],
                                             counts['ROUGE'], announced, failed, errors, last))
    return len(lines)


# ---------------------------------------------------------------- one run
def run(args, journal, extra):
    state = read_json(args.state, None)
    state = {**new_state(), **(state if isinstance(state, dict) else {})}
    started = time.time()
    entry = {'ts': stamp(now_dt(args.now)), 'actions': [], 'notes': [], 'posts': [],
             'post_mode': bool(args.post)}
    final, runs = 'VERT', 0

    def reading(n):
        """One probe pass, read with the rules: what it commands is applied to `state`."""
        nonlocal final, runs
        verdict, reasons, lines, read = run_probe(probe, str(args.state) + '.probe.json', extra)
        moment = now_dt(args.now) if args.now else now_dt(read)
        moment += dt.timedelta(seconds=args.confirm_wait * (n - 1))
        read, now_s = stamp(moment), moment.timestamp()
        one = {'ts': read, 'verdict_read': verdict, 'reasons': reasons, 'lines': lines}
        entry['run%d' % n] = one
        runs = n
        state['points'] = [p for p in state['points'] if p[0] >= now_s - POINTS_KEEP_S] + [parse_point(lines, moment)]
        bounds = quiet_bounds(moment, args.quiet_cadence)
        in_quiet = bounds[0] <= moment < bounds[1] if bounds else False
        trend_ = trend(state['points'], now_s, args.min_cadence, bounds[1].timestamp() if bounds else 0.0)
        verdict, reasons, dropped = adjust(verdict, reasons, trend_, in_quiet,
                                           args.freeze_readings, args.freeze_min)
        one.update(verdict=verdict, reasons=reasons, dropped=dropped, trend=trend_, quiet=in_quiet)
        acts, decided, notes = decide(state, verdict, reasons, read, now_s,
                                      args.remind_after_h * 3600.0)
        state.clear()
        state.update(decided)
        entry['actions'] += acts
        entry['notes'] += notes
        final = verdict
        say('RUN %d %s verdict=%s reasons=%s commands=%s\n  %s'
            % (n, read, verdict, reasons, acts, '\n  '.join(lines)))
        return acts

    try:
        probe = load_probe()
        acts = reading(1)
        if 'confirm' in acts:
            wait(args.confirm_wait)
            reading(2)
    except Exception as exc:  # noqa: BLE001 - the probe's own failure is the measurement here
        entry['error'] = '%s: %s' % (type(exc).__name__, exc)
        append_line(journal, entry)
        say('UNATTENDED the probe raised: %s: %s exit=5' % (type(exc).__name__, exc))
        return 5

    last = entry['run%d' % runs]
    last_s = now_dt(last['ts']).timestamp()
    due = [a for a in entry['actions'] if a in ANNOUNCED]
    call = url = bearer = None
    if args.post and due:
        call, url, bearer, why, warning = store_config(args.roo_extensions, args.env_file)
        entry['store'] = why
        if warning:
            entry['store_warning'] = warning
    today = last['ts'][:10]
    if not state.get('day') or state['day']['date'] != today:
        state['day'] = {'date': today, 'posts': 0}
    error = None
    for kind in due:
        if kind == 'recover' and state['last_closed'].get('posted_s') is None:
            entry['notes'].append('recovered before the episode was announced: nothing to write')
            continue
        if kind != 'recover' and state['day']['posts'] >= args.max_posts_per_day:
            entry['notes'].append('not announced (%s): the daily cap of %d is reached'
                                  % (kind, args.max_posts_per_day))
            continue
        arguments = build_post(kind, state, last['lines'], last['ts'], last['reasons'],
                               args.machine, args.workspace, args.confirm_wait)
        record = {'kind': kind, 'messageId': arguments['messageId'],
                  'first_line': arguments['content'].split('\n')[0]}
        outcome, why = 'dry', None
        if not args.post:
            record['content'] = arguments['content']
        elif call is None:
            outcome, why = 'failed', 'store unavailable: %s' % entry.get('store')
        else:
            outcome, why = post(call, url, bearer, arguments, args.machine, args.workspace)
        outcome = outcome or 'failed'
        record.update(outcome=outcome, error=why)
        if outcome == 'failed':
            error = '%s not announced: %s' % (kind, why)
        else:
            if kind != 'recover':         # the end of an episode closes what a post opened: never capped
                if outcome != 'dry':
                    state['day']['posts'] += 1
                state['alert']['posted_s'] = last_s
        entry['posts'].append(record)
    state['last_verdict'] = final
    state['last_reading'] = last['ts']
    write_json(args.state, state)
    entry.update(verdict=final, alert=state['alert'], duration_s=round(time.time() - started, 1))
    append_line(journal, entry)
    code = 3 if error else CODES[final]
    say('UNATTENDED verdict=%s commands=%s announced=%s%s exit=%d'
        % (final, entry['actions'], [(p['kind'], p['outcome']) for p in entry['posts']],
           ' error=' + error if error else '', code))
    return code


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--state', required=True, help="this script's state file (JSON)")
    ap.add_argument('--journal', help='one JSON line per run (default: <state>.jsonl)')
    ap.add_argument('--since', help='no probe run: one line per journal entry since this UTC time (ISO)')
    ap.add_argument('--log', help='the same lines as an UTF-8 log file (append)')
    ap.add_argument('--post', action='store_true',
                    help='write the announcements on the dashboard (off: journal only)')
    ap.add_argument('--confirm-wait', type=float, default=120.0,
                    help='seconds before the run that confirms a JAUNE (default 120)')
    ap.add_argument('--remind-after-h', type=float, default=12.0,
                    help='an announced episode is recalled after this many hours (default 12)')
    ap.add_argument('--max-posts-per-day', type=int, default=6,
                    help='alerts and reminders per UTC day at most (default 6); the end of an '
                         'announced episode is always written and is not counted')
    ap.add_argument('--min-cadence', type=float, default=100.0,
                    help='pts/h, the floor of the 2 h trend (default 100)')
    ap.add_argument('--quiet-cadence', default='01:10-06:40',
                    help='UTC window HH:MM-HH:MM where the counter is expected to freeze (nightly '
                         'snapshot): no trend motive is decided there; empty switches it off')
    ap.add_argument('--freeze-readings', type=int, default=3,
                    help='this many identical consecutive readings of roo_tasks make a JAUNE motive '
                         '(0 switches it off)')
    ap.add_argument('--freeze-min', type=float, default=20.0,
                    help='... when they span this many minutes at least (default 20)')
    ap.add_argument('--roo-extensions', default=r'D:\Dev\roo-extensions',
                    help='checkout that holds the dashboard transport (only with --post)')
    ap.add_argument('--env-file', default=None,
                    help='the organ env file (default: the seat pointer, else the organ default)')
    ap.add_argument('--machine', default='myia-po-2026')
    ap.add_argument('--workspace', default='vllm')
    ap.add_argument('--lock-stale-min', type=float, default=30.0,
                    help='a lock older than this belongs to a dead run (default 30)')
    ap.add_argument('--now', default=None, help=argparse.SUPPRESS)   # tests and replays only
    ap.add_argument('probe_args', nargs=argparse.REMAINDER,
                    help='everything after -- goes to the probe (e.g. -- --skip-mellum)')
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):   # French words must not stop a run on a console page
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass
    journal = args.journal or str(args.state) + '.jsonl'
    if args.since:
        report(journal, args.since)
        return 0
    global _LOG
    log_fh = open(args.log, 'a', encoding='utf-8', newline='\n') if args.log else None
    _LOG = log_fh
    extra = [a for a in args.probe_args if a != '--']
    lock = str(args.state) + '.lock'
    say('# vigie sans modèle %s pid=%s' % (stamp(now_dt(args.now)), os.getpid()))
    if not take_lock(lock, args.lock_stale_min * 60.0):
        say('UNATTENDED skipped: the lock is held exit=4')
        return 4
    try:
        with contextlib.redirect_stderr(log_fh or sys.stderr):
            return run(args, journal, extra)
    finally:
        release_lock(lock)
        if log_fh is not None:
            log_fh.close()
            _LOG = None


if __name__ == '__main__':
    sys.exit(main())
