#!/usr/bin/env python3
"""vigie_po2026_unattended.py read without the network: the rules, the words, the posts.

  python -I -m pytest myia_vllm/scripts/testing/test_vigie_po2026_unattended.py -q -p no:cacheprovider --rootdir myia_vllm/scripts/testing

The probe is a fake that prints recorded lines shaped like the real probe's; the store is a
fake that answers what a test tells it to. Nothing outside tmp_path is written, no address is
called, no key is read.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('vigie_po2026_unattended', HERE / 'vigie_po2026_unattended.py')
u = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(u)

T0 = '2026-12-29T19:00:00Z'          # an afternoon: outside the quiet window
J = ('JAUNE', ['lan-warm-latency-613ms'])
V = ('VERT', [])
R = ('ROUGE', ['embeddings-both-routes-down'])
REFUSAL = ('Paramètre "author" refusé : la machine « myia-po-2026 » n\'est pas assertable sur ce '
           'process (ROOSYNC_TRUSTED_CALLER_IDS ne la liste pas).')
STORE = 'https://store.invalid'      # an address no test ever calls
# Every reason the probe can print (vigie_po2026_probe.py, 29/12) and the ones this wrapper adds.
PROBE_REASONS = [
    'public-no-key-control-200', 'lan-no-key-control-200', 'embeddings-both-routes-down',
    'embeddings-one-route-down', 'lan-warm-latency-613ms', 'qdrant-both-routes-down',
    'qdrant-one-route-down', 'qdrant-roo-tasks-unreadable', 'ws-unreadable-3', 'ws-total-zero',
    'ws-total-collapse-8438850->4000000', 'vector-search-embedding-failed', 'vector-search-first-500',
    'vector-search-0', 'vector-search-slow-58.7s', 'mellum-lan-wrong-answer',
    'mellum-loopback-unparsable', 'mellum-lan-no-key-control-200', 'counter-decreased',
    'cadence-0ptsph', 'trend-2h-negative', 'trend-2h-cadence-40ptsph', 'trend-frozen-30min',
    'unstable: 3 isolated JAUNE in 2 h',
]


def at(minutes, start=T0):
    """`start` + `minutes`, as the ISO reading time the rules take."""
    return u.stamp(u.now_dt(start) + dt.timedelta(minutes=minutes))


def probe_output(verdict='VERT', reasons=None, lan_warm=197, pts=32404083, prev=None):
    """What one probe pass prints (the lines this wrapper reads, in the probe's own format)."""
    lines = [
        '# vigie po-2026 utc=2026-12-29T19:00:00Z keys: emb=True qdrant=True mellum=True',
        'emb public 0: HTTP 200 605 ms dims=2560',
        'emb public summary: first=605 ms warm=608 ms series=[605, 557, 585, 608, 611]',
        'emb public no-key control: HTTP 401',
        'emb lan summary: first=178 ms warm=%d ms series=[178, 175, 179, 208, %d]' % (lan_warm, lan_warm),
        'emb lan no-key control: HTTP 401',
        'qdrant lan /healthz: HTTP 200 74 ms b"All shards are ready"',
        'qdrant proxy /healthz: HTTP 200 491 ms b"All shards are ready"',
        'qdrant lan /readyz: HTTP 200',
        'qdrant roo_tasks: HTTP 200 status=green points=%d indexed=32425237 vdim=2560' % pts,
        'qdrant collections total=120 ws_count=66 ws_total=8438850 unreadable=0 (0.1 s)',
        'qdrant vector-search roo_tasks: HTTP 200 0.58 s hits=3',
        "mellum lan /models: HTTP 200 3 ms ids=['alpie-seed-q4']",
        'mellum lan generation: HTTP 200 0.46 s match=True finish=stop completion_tokens=1 reasoning_tokens=0',
        'mellum lan no-key control: HTTP 401',
        "mellum loopback /models: HTTP 200 3 ms ids=['alpie-seed-q4']",
        'mellum loopback generation: HTTP 200 0.09 s match=True finish=stop completion_tokens=1 reasoning_tokens=0',
        'mellum loopback no-key control: HTTP 401',
    ]
    if prev is None:
        lines.append('cadence: no previous point (first run) - no rate, no verdict on it')
    else:
        lines.append('cadence: roo_tasks %d -> %d (delta %d) over 0.25 h = %d pts/h'
                     % (prev, pts, pts - prev, (pts - prev) * 4))
    lines.append('state written: C:\\tmp\\state.probe.json')
    lines.append('VERDICT=%s exit=%d reasons=%r' % (verdict, u.CODES[verdict], reasons or ['none']))
    return '\n'.join(lines) + '\n'


def jaune_output(reason='lan-warm-latency-613ms', **kw):
    return probe_output(verdict='JAUNE', reasons=[reason], **kw)


class FakeProbe:
    """Prints the recorded outputs in turn. `grow`: every pass reads 7 500 points more than the
    previous one (15 min of indexing): a counter that stands still is a stall, not a default."""

    def __init__(self, outputs, grow=True):
        self.outputs = list(outputs)
        self.grow = grow
        self.passes = 0
        self.argv_seen = []

    def main(self):
        self.argv_seen.append(list(sys.argv))
        text = self.outputs.pop(0)
        if self.grow:
            more = 7500 * self.passes
            text = re.sub(r'points=(\d+)', lambda m: 'points=%d' % (int(m.group(1)) + more), text)
        self.passes += 1
        sys.stdout.write(text)
        return 0


class Seat:
    """One seat under tmp_path: a fake probe, a fake store, the lock, the clock in the tests' hand."""

    def __init__(self, tmp_path, monkeypatch, outputs=(), store=None, grow=True, name='vigie'):
        self.state = tmp_path / (name + '.json')
        self.journal = Path(str(self.state) + '.jsonl')
        self.lock = Path(str(self.state) + '.lock')
        self.probe = FakeProbe(outputs, grow)
        self.sent = []                  # the arguments of every call the wrapper made to the store
        self.store = store if store is not None else (lambda arguments: {})
        self.sleeps = []
        monkeypatch.setattr(u, 'load_probe', lambda path=u.PROBE: self.probe)
        monkeypatch.setattr(u, 'wait', lambda seconds: self.sleeps.append(seconds))
        monkeypatch.setattr(u, 'store_config', lambda root, env_file=None: (
            self.call, STORE, 'test-bearer', 'test env file', None))

    def call(self, arguments, url, bearer, timeout, client, return_rejected_text):
        assert (url, bearer, client, return_rejected_text) == (STORE, 'test-bearer', u.CLIENT, True)
        self.sent.append(dict(arguments))
        return self.store(arguments)

    def run(self, now, *more, probe=()):
        argv = ['--state', str(self.state), '--now', now, *more]
        if probe:
            argv += ['--', *probe]
        code = u.main(argv)
        return code, self.last()

    def last(self):
        return json.loads(self.journal.read_text(encoding='utf-8').splitlines()[-1])


def feed(readings, start=None, remind_s=12 * 3600.0, first=0):
    """Readings every 15 min through the pure rule: (the actions of each, the last state).
    An `alert` or a `remind` is taken as announced (a run marks it so when the store took it).
    `first`: the rank of the first reading, to go on from a state read at `first * 15` min."""
    state = start or u.new_state()
    acts = []
    for i, (verdict, reasons) in enumerate(readings):
        reading = at(15 * (first + i))
        now_s = u.now_dt(reading).timestamp()
        actions, state, _ = u.decide(state, verdict, reasons, reading, now_s, remind_s)
        if state['alert'] and ('alert' in actions or 'remind' in actions):
            state['alert']['posted_s'] = now_s
        acts.append(actions)
    return acts, state


# ---------------------------------------------------------------- the rule
def test_two_green_readings_command_nothing():
    acts, state = feed([V, V, V])
    assert acts == [[], [], []]
    assert state['alert'] is None and state['isolated'] == [] and state['runs'] == 3


def test_a_yellow_reading_is_confirmed_before_it_is_announced():
    acts, state = feed([J, J, J, V, V])
    assert acts == [['confirm'], ['alert'], [], ['watch'], ['recover']]
    assert state['alert'] is None
    assert state['last_closed']['level'] == 'JAUNE'
    assert state['last_closed']['first'] == ['lan-warm-latency-613ms']
    assert (state['last_closed']['end'], state['last_closed']['closed']) == (at(45), at(60))


def test_an_announced_episode_ends_on_the_second_green_only():
    """30 Dec 00:15Z: one green reading closed an episode 75 s before a yellow one."""
    acts, state = feed([J, J, V, J, V, V])
    assert acts == [['confirm'], ['alert'], ['watch'], [], ['watch'], ['recover']]
    assert state['last_closed']['end'] == at(60) and state['last_closed']['closed'] == at(75)
    assert state['last_closed']['vert'] == at(60)          # the yellow in between forgot the first one


def test_an_episode_never_announced_ends_on_the_first_green():
    acts, state, _ = u.decide(u.new_state(), *J, at(0), 0.0, 1e9)
    acts, state, _ = u.decide(state, *J, at(2), 120.0, 1e9)
    acts, state, _ = u.decide(state, *V, at(17), 1020.0, 1e9)
    assert acts == ['recover'] and state['alert'] is None
    assert (state['last_closed']['end'], state['last_closed']['closed']) == (at(17), at(17))


def test_one_yellow_between_two_green_is_written_not_announced():
    other = ('JAUNE', ['vector-search-slow-58.7s'])
    acts, state = feed([other, V, V])
    assert acts == [['confirm'], ['isolated'], []]
    assert len(state['isolated']) == 1 and state['alert'] is None


def test_two_isolated_yellow_more_than_two_hours_apart_stay_isolated():
    slow = ('JAUNE', ['vector-search-first-500'])
    acts, state = feed([slow, V, V, V, V, V, V, V, V, V, slow, V])
    assert acts == [['confirm'], ['isolated']] + [[]] * 8 + [['confirm'], ['isolated']]
    assert len(state['isolated']) == 1 and state['alert'] is None


def test_red_is_announced_at_once_and_ends_on_the_second_green():
    acts, state = feed([R, V, V])
    assert acts == [['alert'], ['watch'], ['recover']]
    assert state['last_closed']['level'] == 'ROUGE'
    assert (state['last_closed']['end'], state['last_closed']['closed']) == (at(15), at(30))


def test_an_announced_yellow_that_turns_red_is_announced_again():
    acts, state = feed([J, J, R, V, V])
    assert acts == [['confirm'], ['alert'], ['alert'], ['watch'], ['recover']]
    assert state['last_closed']['level'] == 'ROUGE' and state['last_closed']['worse'] is True


def test_an_episode_opened_after_a_closed_one_follows_the_same_rule():
    acts, state = feed([J, J, V, V, R, V, V])
    assert acts == [['confirm'], ['alert'], ['watch'], ['recover'], ['alert'], ['watch'], ['recover']]
    assert state['last_closed']['level'] == 'ROUGE' and 'worse' not in state['last_closed']


def test_an_announced_episode_is_recalled_after_the_delay_only():
    acts, state, _ = u.decide(u.new_state(), *J, at(0), 0.0, 4 * 3600.0)
    acts, state, _ = u.decide(state, *J, at(2), 120.0, 4 * 3600.0)
    state['alert']['posted_s'] = 120.0                 # announced at the second reading
    later = [u.decide(state, *J, at(m), m * 60.0, 4 * 3600.0)[0] for m in (60, 240, 252)]
    assert later == [[], [], ['remind']]


def test_an_alert_never_announced_is_commanded_again_until_it_is():
    acts, state, _ = u.decide(u.new_state(), *J, at(0), 0.0, 1e9)
    assert acts == ['confirm']
    acts, state, _ = u.decide(state, *J, at(2), 120.0, 1e9)
    assert acts == ['alert'] and state['alert']['posted_s'] is None
    acts, state, _ = u.decide(state, *J, at(17), 1020.0, 1e9)
    assert acts == ['alert'] and state['alert']['posted_s'] is None
    state['alert']['posted_s'] = 1020.0
    acts, state, notes = u.decide(state, *J, at(32), 1920.0, 1e9)
    assert acts == [] and notes == ['still degraded: JAUNE announced, JAUNE now (lan-warm-latency-613ms)']


def test_three_isolated_yellow_in_two_hours_are_an_unstable_episode():
    blip = ('JAUNE', ['vector-search-first-500'])
    acts, state = feed([blip, V, blip, V, blip, V, V, V, V, V])
    assert acts == [['confirm'], ['isolated'], ['confirm'], ['isolated'], ['confirm'], ['alert'],
                    ['watch'], ['watch'], ['watch'], ['recover']]
    assert state['last_closed']['unstable'] is True
    assert state['last_closed']['since'] == at(15)


def test_a_closed_unstable_episode_is_not_reopened_by_the_readings_that_opened_it():
    blip = ('JAUNE', ['vector-search-first-500'])
    acts, state = feed([blip, V] * 9)              # a blip every 30 min for four hours and a half
    # Three blips (their green confirmations at 15, 45 and 75 min) open an episode at 75 min. It
    # stays open until 135 min, one window after its first reading, whatever it reads, and closes
    # on the green of 135 min. Three new blips, confirmed at 165, 195 and 225 min, open the next
    # episode at 225 min. Until 30 Dec the readings at 45 and 75 min were still counted once the
    # episode had closed: the blip confirmed at 165 min opened a new episode on them.
    assert acts == [['confirm'], ['isolated']] * 2 + [['confirm'], ['alert'], [], ['watch'], [], ['recover']] \
        + [['confirm'], ['isolated']] * 2 + [['confirm'], ['alert'], [], ['watch']]
    assert state['alert']['unstable'] is True and state['alert']['since'] == at(165)


def test_an_announced_episode_leaves_the_isolated_readings_it_did_not_open():
    blip = ('JAUNE', ['vector-search-first-500'])
    acts, state = feed([blip, V, blip, V, J, J, V, V, blip, V])
    # Two blips, then a confirmed episode (60 to 105 min) that did not come from them: they stay,
    # and the blip confirmed at 135 min is the third isolated reading in two hours
    assert acts == [['confirm'], ['isolated'], ['confirm'], ['isolated'], ['confirm'], ['alert'],
                    ['watch'], ['recover'], ['confirm'], ['alert']]
    assert state['alert']['unstable'] is True and state['alert']['since'] == at(15)


def test_the_old_state_file_gets_the_new_fields():
    acts, state, _ = u.decide({'alert': None}, *J, at(0), 0.0, 1e9)
    assert acts == ['confirm'] and state['isolated'] == [] and state['runs'] == 1


# ---------------------------------------------------------------- trend
def points_at(readings, start=T0):
    base = u.now_dt(start).timestamp()
    return [[base + m * 60, c, 8438850] for m, c in readings]


def test_nothing_is_said_before_an_hour_of_points():
    now = u.now_dt(T0).timestamp()
    assert u.trend(points_at([(0, 100)]), now, 100) is None
    young = u.trend(points_at([(-15, 100), (0, 100)]), now, 100)
    assert young['readable'] is False and young['same'] == 2 and young['same_min'] == 15
    # the last point is missing (roo_tasks unreadable): the window says nothing
    assert u.trend(points_at([(-120, 100), (0, None)]), now, 100) is None


def test_the_trend_reads_the_last_two_hours():
    now = u.now_dt(T0).timestamp()
    good = u.trend(points_at([(-150, 0), (-120, 1000), (-15, 31000), (0, 61000)]), now, 100)
    assert (good['delta'], good['rate'], good['ok'], good['readable']) == (60000, 30000, True, True)
    down = u.trend(points_at([(-120, 1000), (-60, 700), (0, 700)]), now, 100)
    assert (down['delta'], down['rate'], down['ok']) == (-300, -150, False)
    slow = u.trend(points_at([(-120, 1000), (0, 1200)]), now, 100)
    assert (slow['rate'], slow['ok']) == (100, True)       # the floor is a floor: 100 pts/h passes
    edge = u.trend(points_at([(-121, 0), (-119, 100), (0, 500)]), now, 100)
    assert edge['delta'] == 400                             # 121 min old: outside, not read


def test_trend_motives_follow_two_hours_not_fifteen_minutes():
    young = {'readable': False, 'hours': 0.25, 'delta': 0, 'rate': 0, 'ok': True, 'same': 1, 'same_min': 0}
    low = {'readable': True, 'hours': 2.0, 'delta': 300, 'rate': 150, 'ok': False, 'same': 1, 'same_min': 0}
    down = {'readable': True, 'hours': 2.0, 'delta': -300, 'rate': -150, 'ok': False, 'same': 1, 'same_min': 0}
    good = {'readable': True, 'hours': 2.0, 'delta': 60000, 'rate': 30000, 'ok': True, 'same': 1, 'same_min': 0}
    assert u.adjust('VERT', ['none'], young, False, 3, 20.0) == ('VERT', [], [])
    assert u.adjust('VERT', ['none'], dict(young, same=3, same_min=30), False, 3, 20.0) == (
        'JAUNE', ['trend-frozen-30min'], [])          # a motive added here turns the reading yellow
    assert u.adjust('JAUNE', ['cadence-0ptsph'], young, False, 3, 20.0) == ('VERT', [], ['cadence-0ptsph'])
    assert u.adjust('JAUNE', ['cadence-40ptsph'], good, False, 3, 20.0) == ('VERT', [], ['cadence-40ptsph'])
    assert u.adjust('JAUNE', ['cadence-40ptsph'], low, False, 3, 20.0) == (
        'JAUNE', ['trend-2h-cadence-150ptsph'], ['cadence-40ptsph'])
    assert u.adjust('JAUNE', ['counter-decreased'], down, False, 3, 20.0) == (
        'JAUNE', ['trend-2h-negative'], ['counter-decreased'])
    assert u.adjust('JAUNE', ['cadence-0ptsph'], down, False, 3, 20.0) == (
        'JAUNE', ['trend-2h-negative'], ['cadence-0ptsph'])
    assert u.adjust('JAUNE', ['counter-decreased'], good, False, 3, 20.0) == ('VERT', [], ['counter-decreased'])
    kept = ['lan-warm-latency-613ms']
    assert u.adjust('JAUNE', ['cadence-0ptsph'] + kept, young, False, 3, 20.0) == ('JAUNE', kept, ['cadence-0ptsph'])
    assert u.adjust('JAUNE', ['cadence-0ptsph'], None, False, 3, 20.0) == ('VERT', [], ['cadence-0ptsph'])


def test_red_reasons_are_never_touched():
    young = {'readable': False, 'hours': 0.25, 'delta': 0, 'rate': 0, 'ok': True, 'same': 1, 'same_min': 0}
    assert u.adjust('ROUGE', ['ws-total-collapse-8438850->4000000'], young, False, 3, 20.0) == (
        'ROUGE', ['ws-total-collapse-8438850->4000000'], [])
    assert u.adjust('ROUGE', ['ws-total-zero', 'cadence-0ptsph'], young, False, 3, 20.0) == (
        'ROUGE', ['ws-total-zero'], ['cadence-0ptsph'])
    assert u.adjust('ROUGE', ['ws-total-zero'], None, True, 0, 20.0) == ('ROUGE', ['ws-total-zero'], [])


def test_a_frozen_counter_is_a_stall_outside_the_quiet_window():
    frozen = {'readable': False, 'hours': 0.5, 'delta': 0, 'rate': 0, 'ok': True, 'same': 3, 'same_min': 30}
    assert u.adjust('JAUNE', ['cadence-0ptsph'], frozen, False, 3, 20.0) == (
        'JAUNE', ['trend-frozen-30min'], ['cadence-0ptsph'])
    assert u.adjust('JAUNE', ['cadence-0ptsph'], frozen, True, 3, 20.0) == ('VERT', [], ['cadence-0ptsph'])
    assert u.adjust('JAUNE', ['cadence-0ptsph'], frozen, False, 0, 20.0) == ('VERT', [], ['cadence-0ptsph'])
    assert u.adjust('JAUNE', ['cadence-0ptsph'], dict(frozen, same=2), False, 3, 20.0)[0] == 'VERT'
    assert u.adjust('JAUNE', ['cadence-0ptsph'], dict(frozen, same_min=17), False, 3, 20.0)[0] == 'VERT'


def test_quiet_window_bounds():
    inside = u.now_dt('2026-12-29T03:00:00Z')
    start, end = u.quiet_bounds(inside, '01:10-06:40')
    assert (u.stamp(start), u.stamp(end)) == ('2026-12-29T01:10:00Z', '2026-12-29T06:40:00Z')
    assert u.stamp(u.quiet_bounds(u.now_dt('2026-12-29T00:30:00Z'), '01:10-06:40')[0]) == '2026-12-28T01:10:00Z'
    assert u.quiet_bounds(inside, '') is None
    start, end = u.quiet_bounds(u.now_dt('2026-12-29T02:00:00Z'), '23:30-02:00')     # across midnight
    assert (u.stamp(start), u.stamp(end)) == ('2026-12-28T23:30:00Z', '2026-12-29T02:00:00Z')


def test_the_trend_starts_after_the_quiet_window():
    """07:10Z: two hours of points would hold the nightly freeze; the window starts at 06:40."""
    moment = u.now_dt('2026-12-29T07:10:00Z')
    points = points_at([(-100, 1000), (-15, 1000), (0, 1100)], start='2026-12-29T07:10:00Z')
    bounds = u.quiet_bounds(moment, '01:10-06:40')
    after = u.trend(points, moment.timestamp(), 100, bounds[1].timestamp())
    assert after['readable'] is False and after['delta'] == 100     # 15 min of points: nothing is said
    plain = u.trend(points, moment.timestamp(), 100)
    assert (plain['readable'], plain['ok'], plain['rate']) == (True, False, 60)   # the freeze would count


# ---------------------------------------------------------------- words
def test_reasons_are_explained_in_french():
    words = {
        'lan-warm-latency-613ms': 'voie LAN tiède trop lente (613 ms, plafond 300 ms)',
        'vector-search-slow-58.7s': 'recherche vectorielle lente (58,7 s, plafond 20 s)',
        'mellum-loopback-wrong-answer': 'modèle du siège : réponse fausse (bouclage)',
        'ws-total-collapse-8438850->4000000': 'effondrement des points des espaces de travail (8438850 vers 4000000)',
        'unstable: 3 isolated JAUNE in 2 h': '3 lectures jaunes isolées en 2 h',
        'lan-no-key-control-200': 'embeddings : répond sans clé (voie LAN, HTTP 200)',
    }
    for reason, expected in words.items():
        assert u.explain(reason) == expected
    assert u.explain('something-new') == 'something-new'


def test_every_reason_has_french_words():
    assert all(u.explain(reason) != reason for reason in PROBE_REASONS)


def test_the_summary_names_measures_not_addresses():
    text = ' ; '.join(u.summarize(probe_output().splitlines()))
    assert 'voie LAN : tiède 197 ms (série 178/175/179/208/197)' in text
    assert 'voie publique : tiède 608 ms (série 605/557/585/608/611)' in text
    assert 'roo_tasks : HTTP 200, green, 32\u202f404\u202f083 points' in text
    assert 'Qdrant santé LAN : HTTP 200 en 74 ms' in text
    assert 'recherche vectorielle : HTTP 200 en 0,58 s' in text
    assert 'modèle du siège (voie LAN) : HTTP 200 en 0,46 s, réponse juste' in text
    assert not re.search(r'192\.168|http|Bearer|myia\.io', text)
    failed = u.summarize(['emb public 3: HTTP 502 12 ms body=b\'<html>\'', 'emb public 4: HTTP 200 600 ms'])
    assert failed == ["échec lu : emb public 3: HTTP 502 12 ms body=b'<html>'"]


def hours_words(minutes):
    whole, rest = divmod(int(minutes), 60)
    if whole == 0:
        return '%d min' % rest
    if rest == 0:
        return '%d h' % whole
    return '%d h %02d' % (whole, rest)


def test_hours_in_words():
    assert (u.hours_words(45), u.hours_words(120), u.hours_words(125)) == ('45 min', '2 h', '2 h 05')


def test_minutes_between_readings():
    assert u.minutes_between('2026-12-29T19:00:00Z', '2026-12-29T19:03:00Z') == 3
    assert u.minutes_between('2026-12-29T19:00:00Z', '2026-12-29T19:00:20Z') == 0
    assert u.minutes_between('2026-12-29T19:59:30Z', '2026-12-29T20:00:29Z') == 1


# ---------------------------------------------------------------- posts
def announced(level='JAUNE', **more):
    state = u.new_state()
    state['alert'] = dict({'level': level, 'since': T0, 'first': ['lan-warm-latency-613ms'],
                           'posted_s': None}, **more)
    return state


def test_post_shape_yellow():
    lines = probe_output().splitlines()
    a = u.build_post('alert', announced(), lines, T0, J[1], 'myia-po-2026', 'vllm', 120.0)
    first, body = a['content'].split('\n', 1)
    assert (a['action'], a['type'], a['workspace'], a['tags']) == ('append', 'workspace', 'vllm', ['WARN'])
    assert 'crossPost' not in a and 'author' not in a
    assert a['messageId'] == 'po2026-vllm-unattended-alert-20261229t190000z'
    assert first == '[WARN] myia-po-2026:vllm — surveillance sans modèle : vigie du siège au jaune, confirmé'
    assert not re.search(r'\d\d:\d\dZ', first)
    assert 'Deux passages de la vigie à 2 min d\'écart ont lu le jaune (le premier le 29/12 à 19:00Z).' in body
    assert 'Motifs : voie LAN tiède trop lente (613 ms, plafond 300 ms).' in body
    assert 'Mesure à 19:00Z : voie publique : tiède 608 ms' in body
    assert body.endswith('Post écrit par un script, sans modèle — vigie_po2026_unattended.py.\n'
                         'Lane: myia-po-2026:vllm')
    assert not re.search(r'192\.168|http', body)


def test_post_shape_red_green_and_reminder():
    lines = probe_output().splitlines()
    red = u.build_post('alert', announced('ROUGE', first=R[1]), lines, T0, R[1], 'myia-po-2026', 'vllm', 120.0)
    assert red['tags'] == ['ERROR'] and red['crossPost'] == [{'type': 'global'}]
    assert red['content'].startswith('[ERROR] myia-po-2026:vllm — surveillance sans modèle : vigie du siège au rouge\n\n'
                                     'Ce qui se passe : La vigie a lu ROUGE à 19:00Z.')
    worse = u.build_post('alert', announced('ROUGE', worse=True), lines, at(20), R[1], 'myia-po-2026', 'vllm', 120.0)
    assert "L'épisode jaune ouvert le 29/12 à 19:00Z s'aggrave : la vigie lit ROUGE à 19:20Z." in worse['content']
    unstable = u.build_post('alert', announced(unstable=True, first=['unstable: 3 isolated JAUNE in 2 h']),
                            lines, at(75), [], 'myia-po-2026', 'vllm', 120.0)
    assert 'au jaune, service instable' in unstable['content'].split('\n')[0]
    assert '3 lectures jaunes isolées en 2 h' in unstable['content']
    again = u.build_post('remind', announced(posted_s=0.0), lines, at(13 * 60), J[1], 'myia-po-2026', 'vllm', 120.0)
    assert again['tags'] == ['WARN'] and 'crossPost' not in again
    assert "L'épisode jaune ouvert le 29/12 à 19:00Z dure depuis 13 h : la vigie lit encore JAUNE à 08:00Z." \
        in again['content']
    state = announced(posted_s=0.0)
    state['last_closed'] = dict(state['alert'], end=at(75))
    back = u.build_post('recover', state, lines, at(75), [], 'myia-po-2026', 'vllm', 120.0)
    assert back['tags'] == ['INFO'] and 'crossPost' not in back
    assert back['content'].startswith('[INFO] myia-po-2026:vllm — surveillance sans modèle : vigie du siège de retour au vert\n\n'
                                     "L'épisode jaune ouvert le 29/12 à 19:00Z est terminé : la vigie a lu VERT à 20:15Z, "
                                     '1 h 15 après son début.')
    state['last_closed'] = dict(state['alert'], end=at(60), closed=at(75))
    twice = u.build_post('recover', state, lines, at(75), [], 'myia-po-2026', 'vllm', 120.0)
    assert ("L'épisode jaune ouvert le 29/12 à 19:00Z est terminé : la vigie a lu VERT à 20:00Z, "
            'puis à 20:15Z, 1 h après son début.') in twice['content']
    assert twice['messageId'] == 'po2026-vllm-unattended-recover-20261229t201500z'


def test_post_is_signed_then_unsigned_on_that_refusal_only():
    calls = []

    def call(arguments, *rest, **named):
        calls.append(dict(arguments))
        return REFUSAL if 'author' in arguments else {'content': [{'type': 'text', 'text': '{"ok": true}'}]}

    assert u.post(call, STORE, 'b', {'messageId': 'm'}, 'myia-po-2026', 'vllm') == ('posted', None)
    assert [c.get('author') for c in calls] == [{'machineId': 'myia-po-2026', 'workspace': 'vllm'}, None]
    assert [c['messageId'] for c in calls] == ['m', 'm']


def test_post_stays_unwritten_on_any_other_refusal_or_on_silence():
    for answer, mark, calls in ((REFUSAL, 'refused without author: ', 2),
                                ('Paramètre "tags" refusé : valeur inconnue', 'refused: ', 1),
                                (None, 'no answer from the store', 1)):
        seen = []

        def call(arguments, *rest, answer=answer, **named):
            seen.append(dict(arguments))
            return answer

        outcome, why = u.post(call, STORE, 'b', {'messageId': 'm'}, 'myia-po-2026', 'vllm')
        assert outcome is None and why.startswith(mark) and len(seen) == calls


def test_a_message_the_store_already_served_is_not_a_second_post():
    def served(*rest, **named):
        return {'content': [{'type': 'text', 'text': '{"deduplicated": true, "id": "x"}'}]}

    def plain(*rest, **named):
        return {'content': []}

    assert u.post(served, STORE, 'b', {'messageId': 'm'}, 'myia-po-2026', 'vllm')[0] == 'deduplicated'
    assert u.post(plain, STORE, 'b', {'messageId': 'm'}, 'myia-po-2026', 'vllm')[0] == 'posted'


def test_without_the_transport_checkout_there_is_no_store(tmp_path):
    call, url, bearer, why, warning = u.store_config(tmp_path)
    assert (call, url, bearer) == (None, None, None) and 'FileNotFoundError' in why


# ---------------------------------------------------------------- one run
def test_a_green_run_journals_one_line_and_leaves_no_lock(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [probe_output()])
    code, entry = seat.run(T0)
    assert code == 0 and (entry['verdict'], entry['actions'], entry['posts']) == ('VERT', [], [])
    assert seat.sleeps == [] and seat.sent == []
    assert entry['run1']['verdict_read'] == 'VERT' and entry['run1']['ts'] == T0
    assert entry['run1']['lines'][0].startswith('emb public summary')
    assert not seat.lock.exists()
    state = json.loads(seat.state.read_text(encoding='utf-8'))
    assert state['last_reading'] == T0 and len(state['points']) == 1 and state['points'][0][1] == 32404083


def test_a_confirmed_yellow_is_posted_once_then_the_return_to_green(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [jaune_output(lan_warm=613)] * 3 + [probe_output()] * 2)
    code, entry = seat.run(T0, '--post')
    assert code == 1 and entry['actions'] == ['confirm', 'alert'] and seat.sleeps == [120.0]
    assert entry['run1']['verdict_read'] == 'JAUNE' and entry['run2']['ts'] == '2026-12-29T19:02:00Z'
    assert [(s['tags'], s['messageId']) for s in seat.sent] == [(['WARN'], 'po2026-vllm-unattended-alert-20261229t190200z')]
    assert entry['posts'][0]['outcome'] == 'posted' and entry['store'] == 'test env file'
    code, entry = seat.run(at(15), '--post')                 # still yellow: nothing more
    assert code == 1 and entry['actions'] == [] and entry['posts'] == [] and len(seat.sent) == 1
    assert entry['notes'] == ['still degraded: JAUNE announced, JAUNE now (lan-warm-latency-613ms)']
    code, entry = seat.run(at(30), '--post')                 # first green: written, not announced
    assert code == 0 and entry['actions'] == ['watch'] and entry['posts'] == [] and len(seat.sent) == 1
    assert entry['notes'] == ['first VERT since the announcement: JAUNE announced, the episode stays '
                              'open until the next reading']
    assert json.loads(seat.state.read_text(encoding='utf-8'))['alert']['vert'] == at(30)
    code, entry = seat.run(at(45), '--post')                 # green twice: one line
    assert code == 0 and entry['actions'] == ['recover']
    assert seat.sent[-1]['tags'] == ['INFO'] and 'de retour au vert' in seat.sent[-1]['content']
    assert 'la vigie a lu VERT à 19:30Z, puis à 19:45Z, 30 min après son début.' in seat.sent[-1]['content']
    assert '20:45Z' not in seat.sent[-1]['content'].split('\n')[0]
    assert json.loads(seat.state.read_text(encoding='utf-8'))['alert'] is None
    assert not seat.lock.exists()
    assert seat.journal.read_text(encoding='utf-8').count('\n') == 4


def test_journal_only_mode_writes_what_would_have_been_posted(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [jaune_output()] * 2)
    code, entry = seat.run(T0)
    assert code == 1 and entry['actions'] == ['confirm', 'alert'] and seat.sent == []
    assert entry['post_mode'] is False and entry['posts'][0]['outcome'] == 'dry'
    assert 'au jaune, confirmé' in entry['posts'][0]['content']


def test_an_isolated_yellow_is_only_journaled(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [jaune_output('vector-search-slow-58.7s'), probe_output(), probe_output()])
    code, entry = seat.run(T0)                 # yellow, green two minutes later: the run ends green
    assert code == 0 and entry['actions'] == ['confirm', 'isolated'] and entry['posts'] == []
    assert entry['notes'] == ['isolated: JAUNE at %s (vector-search-slow-58.7s), VERT at %s' % (T0, at(2))]
    assert seat.sleeps == [120.0] and seat.sent == []
    code, entry = seat.run(at(15))
    assert code == 0 and entry['actions'] == []


def test_red_is_posted_at_once_and_cross_posted(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [probe_output(verdict='ROUGE', reasons=R[1])])
    code, entry = seat.run(T0, '--post')
    assert code == 2 and seat.sleeps == [] and entry['actions'] == ['alert']
    assert seat.sent[0]['tags'] == ['ERROR'] and seat.sent[0]['crossPost'] == [{'type': 'global'}]


def test_a_post_that_fails_is_an_error_and_is_tried_again_next_run(tmp_path, monkeypatch):
    answers = [None, {}]
    seat = Seat(tmp_path, monkeypatch, [jaune_output()] * 3, store=lambda arguments: answers.pop(0))
    code, entry = seat.run(T0, '--post')
    assert code == 3 and entry['actions'] == ['confirm', 'alert'] and entry['posts'][0]['outcome'] == 'failed'
    assert entry['posts'][0]['error'] == 'no answer from the store'
    state = json.loads(seat.state.read_text(encoding='utf-8'))
    assert state['alert']['posted_s'] is None and state['day']['posts'] == 0
    code, entry = seat.run(at(15), '--post')
    assert code == 1 and entry['actions'] == ['alert'] and entry['posts'][0]['outcome'] == 'posted'
    state = json.loads(seat.state.read_text(encoding='utf-8'))
    assert state['alert']['posted_s'] == u.now_dt(at(15)).timestamp() and state['day']['posts'] == 1


def test_the_recovery_of_an_episode_never_announced_writes_nothing(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [jaune_output()] * 3 + [probe_output()], store=lambda arguments: None)
    assert seat.run(T0, '--post')[0] == 3
    code, entry = seat.run(at(15), '--post')
    assert code == 3 and entry['actions'] == ['alert'] and len(seat.sent) == 2
    code, entry = seat.run(at(30), '--post')
    assert code == 0 and entry['actions'] == ['recover'] and entry['posts'] == []
    assert entry['notes'] == ['recovered before the episode was announced: nothing to write']
    assert len(seat.sent) == 2


def test_the_daily_cap_stops_the_alerts_never_the_end_of_an_episode(tmp_path, monkeypatch):
    yellow = [jaune_output()] * 2
    cap = ('--max-posts-per-day', '1')
    seat = Seat(tmp_path, monkeypatch, yellow + [probe_output()] * 2 + yellow + [probe_output()])
    assert seat.run(T0, '--post', *cap)[1]['actions'] == ['confirm', 'alert']     # the day's one post
    assert seat.run(at(15), '--post', *cap)[1]['actions'] == ['watch']
    code, entry = seat.run(at(30), '--post', *cap)                # the cap is reached: still written
    assert code == 0 and entry['actions'] == ['recover'] and entry['notes'] == []
    assert [(p['kind'], p['outcome']) for p in entry['posts']] == [('recover', 'posted')]
    assert len(seat.sent) == 2
    # a second episode the same day: its alert is not announced, so its end is not written either
    code, entry = seat.run(at(45), '--post', *cap)
    assert code == 1 and entry['actions'] == ['confirm', 'alert'] and entry['posts'] == []
    assert entry['notes'] == ['not announced (alert): the daily cap of 1 is reached']
    code, entry = seat.run(at(60), '--post', *cap)
    assert code == 0 and entry['actions'] == ['recover'] and entry['posts'] == []
    assert entry['notes'] == ['recovered before the episode was announced: nothing to write']
    assert len(seat.sent) == 2
    assert json.loads(seat.state.read_text(encoding='utf-8'))['day']['posts'] == 1
    # the counter starts again on the next UTC day (a second seat: its own state file)
    seat2 = Seat(tmp_path, monkeypatch, yellow + [probe_output()] * 2 + yellow + [probe_output()] * 2
                 + yellow + [probe_output()], name='day-change')
    seat2.run('2026-12-29T23:50:00Z', '--post', *cap)
    assert seat2.run('2026-12-30T00:05:00Z', '--post', *cap)[1]['actions'] == ['watch']
    assert seat2.run('2026-12-30T00:20:00Z', '--post', *cap)[1]['actions'] == ['recover']
    assert seat2.run('2026-12-30T00:35:00Z', '--post', *cap)[1]['actions'] == ['confirm', 'alert']
    assert seat2.run('2026-12-30T00:50:00Z', '--post', *cap)[1]['actions'] == ['watch']
    assert seat2.run('2026-12-30T01:05:00Z', '--post', *cap)[1]['actions'] == ['recover']
    code, entry = seat2.run('2026-12-30T01:20:00Z', '--post', *cap)
    assert code == 1 and entry['posts'] == [] and len(seat2.sent) == 4
    assert [s['tags'][0] for s in seat2.sent] == ['WARN', 'INFO', 'WARN', 'INFO']


JOURNAL = HERE / 'corpus' / 'vigie_unattended_journal_20261229-30.json'
# What the readings of that day announce: three episodes, each opened and closed. The first two are
# the 8th and the 9th episode of the embeddings service; the third opens at 07:15Z on the isolated
# readings confirmed at 06:15Z and 07:00Z.
EXPECTED_POSTS = [
    ('2026-12-29T23:45:02Z', 'alert'), ('2026-12-30T00:30:02Z', 'recover'),
    ('2026-12-30T04:45:01Z', 'alert'), ('2026-12-30T05:45:02Z', 'recover'),
    ('2026-12-30T07:15:02Z', 'alert'), ('2026-12-30T08:30:02Z', 'recover'),
]


def test_the_readings_of_29_and_30_december_give_three_closed_episodes(tmp_path, monkeypatch):
    """The seat's first 24 h (29/12 20:08Z -> 30/12 20:30Z, 99 runs) played again through whole
    runs, announcements posted to a fake store. The readings are handed to the rules as the journal
    holds them: the trend of the counter is not replayed here. On the seat, the rule of that day
    wrote 10 announcements (5 alerts, 4 of them `unstable`, three on readings already announced);
    the rule of `main` without the correction writes 7 and drops the end of the third episode."""
    monkeypatch.setattr(u, 'adjust', lambda verdict, reasons, *rest: (verdict, list(reasons), []))
    seat = Seat(tmp_path, monkeypatch, [], store=lambda arguments: {})
    for start, verdict, reasons, second in json.loads(JOURNAL.read_text(encoding='utf-8')):
        seat.probe.outputs = [probe_output(verdict, reasons)]
        more = []
        if second:
            seat.probe.outputs.append(probe_output(second[1], second[2]))
            more = ['--confirm-wait', str(second[3])]
        seat.run(start, '--post', *more)
    lines = [json.loads(x) for x in seat.journal.read_text(encoding='utf-8').splitlines()]
    assert len(lines) == 99 and sum(1 for e in lines if e['verdict'] == 'JAUNE') == 3
    assert sum(1 for e in lines if 'isolated' in e['actions']) == 6
    assert sum(1 for e in lines if 'alert' in e['actions']) == 3
    assert sum(1 for e in lines if 'recover' in e['actions']) == 3
    posts = [(e['ts'], p['kind']) for e in lines for p in e['posts']]
    assert posts == EXPECTED_POSTS
    assert {p['outcome'] for e in lines for p in e['posts']} == {'posted'}
    assert [n for e in lines for n in e['notes'] if 'daily cap' in n] == []
    state = json.loads(seat.state.read_text(encoding='utf-8'))
    assert state['alert'] is None and len(state['isolated']) == 1          # the reading of 15:45Z
    assert state['day'] == {'date': '2026-12-30', 'posts': 2} and not seat.lock.exists()
    assert [s['tags'][0] for s in seat.sent] == ['WARN', 'INFO'] * 3


def test_everything_after_the_separator_goes_to_the_probe(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [probe_output()])
    assert seat.run(T0, '--', '--skip-mellum', '--skip-ws', probe=())[0] == 0
    assert seat.probe.argv_seen == [[str(u.PROBE), '--state', str(seat.state) + '.probe.json',
                                     '--skip-mellum', '--skip-ws']]


def test_a_fresh_lock_skips_the_run_and_a_stale_one_is_taken(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, [probe_output(), probe_output()])
    seat.lock.write_text('4242', encoding='utf-8')
    assert u.main(['--state', str(seat.state), '--now', T0]) == 4
    assert seat.probe.argv_seen == [] and seat.lock.read_text() == '4242' and not seat.journal.exists()
    old = time.time() - 3600
    os.utime(seat.lock, (old, old))
    assert seat.run(T0)[0] == 0 and not seat.lock.exists()


def test_a_probe_that_raises_is_journaled(tmp_path, monkeypatch):
    seat = Seat(tmp_path, monkeypatch, ['no verdict here\n'])
    code, entry = seat.run(T0)
    assert code == 5 and 'no verdict' in entry['error'] and not seat.lock.exists()
    seat = Seat(tmp_path, monkeypatch, [probe_output()])
    monkeypatch.setattr(u, 'load_probe', lambda path=u.PROBE: object())
    code = u.main(['--state', str(seat.state), '--now', T0])
    assert code == 5 and 'AttributeError' in seat.last()['error'] and not seat.lock.exists()


def test_the_nightly_freeze_is_not_an_episode_but_a_daily_stall_is(tmp_path, monkeypatch):
    night = '2026-12-29T03:%02d:00Z'
    frozen = [jaune_output('cadence-0ptsph', pts=1000, prev=1000)] * 7
    seat = Seat(tmp_path, monkeypatch, frozen, grow=False)
    for i, minute in enumerate((0, 15, 30)):
        code, entry = seat.run(night % minute)
        assert code == 0 and entry['verdict'] == 'VERT' and entry['actions'] == []
        assert (entry['run1']['quiet'], entry['run1']['dropped']) == (True, ['cadence-0ptsph'])
    day = '2026-12-29T12:%02d:00Z'
    for minute in (0, 15):
        code, entry = seat.run(day % minute)
        assert code == 0 and entry['verdict'] == 'VERT'
    code, entry = seat.run(day % 30)
    assert code == 1 and entry['actions'] == ['confirm', 'alert']
    assert entry['run1']['reasons'] == ['trend-frozen-30min'] and entry['run1']['quiet'] is False
    assert entry['posts'][0]['outcome'] == 'dry'


def test_the_report_reads_the_journal_since_a_time(tmp_path, monkeypatch, capsys):
    seat = Seat(tmp_path, monkeypatch, [jaune_output(), probe_output(), probe_output(), probe_output()])
    seat.run(T0)
    seat.run(at(15))
    seat.run(at(30))
    capsys.readouterr()
    assert u.main(['--state', str(seat.state), '--since', T0]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        '2026-12-29 19:00 | VERT | 19:00 JAUNE lan-warm-latency-613ms -> 19:02 VERT | confirm,isolated',
        '2026-12-29 19:15 | VERT | 19:15 VERT | -',
        '2026-12-29 19:30 | VERT | 19:30 VERT | -',
        'REPORT since=%s: 3 passages, VERT 3 / JAUNE 0 / ROUGE 0, annoncés 0, en échec 0, erreurs 0, '
        'dernière lecture %s' % (T0, at(30)),
    ]
    capsys.readouterr()
    u.main(['--state', str(seat.state), '--since', at(31)])
    assert '0 passages' in capsys.readouterr().out
    capsys.readouterr()
    u.main(['--state', str(tmp_path / 'never-written.json'), '--since', T0])
    assert '0 passages' in capsys.readouterr().out


def test_the_report_tells_a_failed_announcement(tmp_path, monkeypatch, capsys):
    seat = Seat(tmp_path, monkeypatch, [jaune_output()] * 2, store=lambda arguments: None)
    seat.run(T0, '--post')
    capsys.readouterr()
    u.main(['--state', str(seat.state), '--since', T0])
    out = capsys.readouterr().out.splitlines()
    assert out[0].endswith('| confirm,alert | annoncé: alert:failed')
    assert out[1] == ('REPORT since=%s: 1 passages, VERT 0 / JAUNE 1 / ROUGE 0, annoncés 0, en échec 1, '
                      'erreurs 0, dernière lecture %s' % (T0, T0))


def test_the_log_file_receives_the_same_lines(tmp_path, monkeypatch, capsys):
    seat = Seat(tmp_path, monkeypatch, [probe_output()])
    log = tmp_path / 'vigie.log'
    u.main(['--state', str(seat.state), '--now', T0, '--log', str(log)])
    text = log.read_text(encoding='utf-8')
    assert '# vigie sans modèle %s pid=%d' % (T0, os.getpid()) in text
    assert text.rstrip().endswith('UNATTENDED verdict=VERT commands=[] announced=[] exit=0')
    assert text.count('RUN 1 %s verdict=VERT' % T0) == 1
    assert not text.startswith('\ufeff')
