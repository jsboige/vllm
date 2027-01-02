"""No address of a seat in the public repository.

`jsboige/vllm` is public : no third-party name, no address (memory fiche `gotchas-public-repo-and-slow-probes`).
On 2027-01-01 a guard was written after two findings, and it reads what git tracks, not what a README says :

* seven kernel replay logs (`_iteration_log/nb_coder_lots/lot42/series42/replay_*.out`, `lot45/series45/…`)
  carried the .NET listener banner « Now listening on: ... » : four global IPv6 addresses of the
  seat, a private IPv4, the WSL and Hyper-V subnets. Scrubbed the same day.
* the nine public addresses of an old « known map » of October (the site, a desk, two machines, two visitors)
  were still in eleven tracked files, 184 lines. The lane's five documents were scrubbed (240 replacements) ;
  six files remain, listed in ``LEAKED_BASELINE`` (monitoring code and its registry, a test, a fixture, two
  seat documents of other lanes) : a dedicated task, not a guard's business.

Three readings, because the repository holds three different situations (measured 2027-01-01 19:10Z) :

1. **Listener banner, global / link-local / unique-local IPv6 : nowhere.** A global IPv6 address is
   reachable from the Internet ; no record needs one.
2. **The nine leaked public addresses (by fingerprint, never in clear here) : no NEW file.**
3. **RFC 1918 IPv4 (LAN and container subnets) : no NEW file.** 50 tracked files already carry one (seat
   docs, profiles, iteration logs of several lanes, tests). Emptying them is each owner's decision.

An entry of a baseline that no longer offends may be removed from it.

**A masked banner is not a banner** (measured 2027-01-02 08:00Z). The rule reads addresses, not
words : a line that quotes the shape of the banner with a **placeholder** for the host
(`` Now listening on: http://<adresse LAN du poste>:2054 ``) carries no address, and it made the
guard red on `main` on a line another lane had added the same day in
`docs/history/current-state-history.md`. The host must not be a ``<`` placeholder for the banner
to count ; the real addresses are caught by the two other readings whatever the wording.
"""
import hashlib
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "myia_vllm/"
# This file carries the shapes it tests, in synthetic form (documentation range 3fff::/20, RFC 9637, and the
# most common router address) : it is the one file its own scan skips.
SELF = Path(__file__).resolve().relative_to(ROOT).as_posix()

BANNER = re.compile(r"Now listening on:\s*https?://(?!<)")
IPV6_ADDRESS = re.compile(r"(?<![0-9A-Fa-f:.])(?!2001:db8:)(?:[23][0-9A-Fa-f]{3}|(?:fc|fd)[0-9A-Fa-f]{2}|fe80):"
                          r"(?:[0-9A-Fa-f]{0,4}:){1,6}[0-9A-Fa-f]{0,4}(?![0-9A-Fa-f])")
IPV4_PRIVATE = re.compile(r"(?<![\d.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}"
                          r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![\d.])")
IPV4_ANY = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")

# sha256[:12] of the nine public addresses of the old map (IPv6 in lower case).
LEAKED_FP = frozenset([
    "eaac5bfe34dd", "480cab459e33", "92d718ed48d6", "7018c3484a5d", "2babb92cda8b",
    "9010571bd015", "c85b05bbdd92", "da2e3256f884", "91a80dd23f14",
])
LEAKED_BASELINE = frozenset(PREFIX + p for p in (
    "configs/monitoring/traffic_identity_registry.json",
    "docs/seats/po2023-embeddings.md",
    "docs/seats/po2025-frognano.md",
    "scripts/monitoring/leaked_key_monitor.py",
    "scripts/testing/subject_diff/units.jsonl",
    "tests/monitoring/test_traffic_identity.py",
))

PRIVATE_IPV4_BASELINE = frozenset(PREFIX + p for p in """
.claude/skills/surveillance-embeddings/SKILL.md
CLAUDE.md
_iteration_log/alpie_seed_eval_po2026/NOTES.md
_iteration_log/genesis_tq_night_log.md
_iteration_log/harness_s1_po2026/NOTES.md
_iteration_log/inkling_sm89_gpu2/results/run4/guard.log
_iteration_log/nbcoder_wave12_rust_supply/NOTES.md
_iteration_log/thinking_default_fix_po2025/evidence_5003_window.txt
_iteration_log/v0320_fstier/NOTES.md
archives/2025/logs_missions_20251021/docker_cleanup_20251018.md
archives/2026/analysis_comparative_2026-03/patches_main_unique_commits.patch
configs/docker/profiles/mini-frognano-4b-po2025-bf16-rollback.yml
configs/monitoring/traffic_identity_registry.json
docs/adoption/swift-subagent-runbook.md
docs/history/current-state-history.md
docs/history/vllm-surveillance-spec-20261215.md
docs/history/vllm-surveillance-spec-20261223.md
docs/mini-appoint.md
docs/po2026-embeddings-lane-memory.md
docs/seats/po2023-embeddings.md
docs/seats/po2025-frognano.md
docs/seats/po2026-embeddings.md
docs/seats/po2026-local-model.md
docs/seats/po2028-vllm.md
docs/voltron-harness-adoption.md
middleware/error_source_capture.py
scripts/adoption/nb_coder/test_nb_coder_producer_label.py
scripts/adoption/swift_capacity_gate.py
scripts/adoption/t2_recursion_bench/presets_t1_ai01.json
scripts/monitoring/leaked_key_monitor.py
scripts/testing/bench_openai_contracts.py
scripts/testing/duo_bench.py
scripts/testing/embedding_path_reset_probe.py
scripts/testing/harness_select_run.py
scripts/testing/mini_appoint_rerank.py
scripts/testing/s1_stagnation.py
scripts/testing/subject_diff/units.jsonl
scripts/testing/test_vigie_po2026_probe.py
scripts/testing/test_voltron_bigtokens.py
scripts/testing/test_voltron_inbound.py
scripts/testing/test_voltron_reader.py
scripts/testing/vigie_po2026_probe.py
scripts/testing/voltron_router_run.py
scripts/testing/voltron_upstream_watch.py
tests/auto/test_gen_myia_vllm_scripts_monitoring_traffic_identity.py
tests/monitoring/test_traffic_identity.py
tests/test_gate_host_room.py
tests/test_key_guard.py
""".strip().splitlines())

_SCAN = None


def fp(literal):
    return hashlib.sha256(literal.lower().encode()).hexdigest()[:12]


def scan():
    """One pass over the tracked files: {path: {"banner", "ipv6", "private", "leaked"}} (sets of excerpts)."""
    global _SCAN
    if _SCAN is not None:
        return _SCAN
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--", "myia_vllm"], capture_output=True
                         ).stdout.decode("utf-8", "replace")
    res = {}
    for rel in (p for p in out.split("\0") if p):
        if rel == SELF:
            continue
        try:
            p = ROOT / rel
            if p.stat().st_size > 4_000_000:
                continue
            text = p.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        flags = {}
        for name, rx in (("banner", BANNER), ("ipv6", IPV6_ADDRESS), ("private", IPV4_PRIVATE)):
            m = rx.search(text)
            if m:
                flags[name] = text[max(0, m.start() - 24):m.end() + 24].replace("\r", " ").replace("\n", " ")
        hit = next((l for l in IPV4_ANY.findall(text) if fp(l) in LEAKED_FP), None) or next(
            (l for l in IPV6_ADDRESS.findall(text) if fp(l) in LEAKED_FP), None)
        if hit:
            flags["leaked"] = "sha256[:12] of the address: " + fp(hit)
        res[rel] = flags
    _SCAN = res
    return res


def _new(baseline, key):
    return ["%s: %s" % (rel, f[key]) for rel, f in sorted(scan().items()) if key in f and rel not in baseline]


def test_no_reachable_address_and_no_listener_banner_anywhere():
    bad = ["%s: %s" % (rel, f[k]) for rel, f in sorted(scan().items()) for k in ("banner", "ipv6") if k in f]
    assert not bad, "address of a seat in a tracked file:\n" + "\n".join(bad[:20])


def test_no_new_file_carries_one_of_the_leaked_public_addresses():
    new = _new(LEAKED_BASELINE, "leaked")
    assert not new, ("a tracked file not in LEAKED_BASELINE carries one of the nine leaked public addresses "
                     "(the repository is public) :\n" + "\n".join(new[:20]))


def test_no_new_file_carries_a_private_ipv4_address():
    new = _new(PRIVATE_IPV4_BASELINE, "private")
    assert not new, ("a tracked file not in PRIVATE_IPV4_BASELINE carries a LAN or container address "
                     "(the repository is public) :\n" + "\n".join(new[:20]))


def test_the_patterns_see_what_they_must_and_nothing_else():
    seat = ("info: Microsoft.Hosting.Lifetime[14]\n      Now listening on: http://[3fff:db14:11a:e100:5491:790b:f363:94fe]:2054\n"
            "      Now listening on: http://192.168.0.1:2054\n      Now listening on: http://[fe80::1%4]:2054\n")
    assert all(rx.search(seat) for rx in (BANNER, IPV6_ADDRESS, IPV4_PRIVATE))
    masked = "la bannière `Now listening on: http://<adresse LAN du poste>:2054`"
    assert not BANNER.search(masked), masked
    assert not IPV6_ADDRESS.search(masked) and not IPV4_PRIVATE.search(masked), masked
    assert BANNER.search("Now listening on: http://[fe80::1%4]:2054")
    for text in ("version 10.2 and 192.0.2.1 and 203.0.113.4 and 198.51.100.7 and 172.32.0.1",
                 "0000:01:00.0 and ::1 and 2001:db8::1 is documentation", "12:30:45 and 23:59:59",
                 'assert mod.parse_ip("[2001:db8::1]:8080") == "2001:db8::1"'):
        assert not IPV4_PRIVATE.search(text) and not IPV6_ADDRESS.search(text), text
    for text in ("fd00::1", "2606:4700::1", "3fff:db14:11a:e100::1"):
        assert IPV6_ADDRESS.search(text), text
    assert IPV4_PRIVATE.search("http://10.0.0.4:5002") and fp("192.0.2.1") not in LEAKED_FP
    assert len(LEAKED_FP) == 9
