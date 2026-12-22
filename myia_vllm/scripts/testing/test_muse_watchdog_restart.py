"""The Muse watchdog must not leave a dead engine behind a failed `docker restart`.

2026-12-22 10:11Z: the wedged worker could not be killed in time, `docker restart` returned an
error, the container exited a few seconds later, and nothing started it again. These tests run
the real `restart_engine` function, cut out of the compose profile, against a fake `docker`.
No container, no GPU, no network.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

PROFILE = Path(__file__).resolve().parents[2] / "configs" / "docker" / "profiles" / "medium-muse-glimmer-15.yml"
SH = shutil.which("sh")


def _script() -> str:
    """The watchdog shell text as the container receives it (compose turns `$$` into `$`)."""
    text = PROFILE.read_text(encoding="utf-8")
    block = text.split("  watchdog-muse-glimmer-15:\n", 1)[1].split("      - |\n", 1)[1]
    lines = []
    for line in block.splitlines():
        if line.strip() and not line.startswith("        "):
            break
        lines.append(line[8:])
    return "\n".join(lines).replace("$$", "$") + "\n"


def _function() -> str:
    found = re.search(r"^restart_engine\(\) \{\n.*?^\}\n", _script(), re.M | re.S)
    assert found, "restart_engine is missing from the watchdog"
    return found.group(0)


def _run(restart_rc: int, running: str, start_rc: int = 0, tries: int = 3):
    """`running`: the state of the engine at each try, one word per try (last one repeats):
    `true`, `false`, or `rebooted` for an engine that runs with a new start time."""
    states = {"true": "true boot1", "false": "false boot1", "rebooted": "true boot2"}
    words = [states[word] for word in running.split()]
    fake = f"""
CONTAINER=engine; START_TRIES={tries}; START_WAIT=0
docker() {{
  case "$1" in
    restart) echo "CALL restart $2"; return {restart_rc} ;;
    start) echo "CALL start $2"; return {start_rc} ;;
  esac
}}
"""
    # `docker inspect` runs in a command substitution (a subshell): its answer is computed from TRY,
    # which is empty for the reading made before the restart.
    inspect = "\n".join(f"    {i + 1}) echo {word} ;;" for i, word in enumerate(words))
    fake = fake.replace(
        "  esac\n}",
        f'    inspect) case "$TRY" in\n    "") echo true boot1 ;;\n{inspect}\n'
        f"    *) echo {words[-1]} ;; esac ;;\n  esac\n}}",
    )
    done = subprocess.run(
        [SH, "-c", fake + _function() + "restart_engine; echo RC=$?"],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout


pytestmark = pytest.mark.skipif(SH is None, reason="needs a POSIX sh")


def test_a_successful_restart_starts_nothing_else():
    out = _run(0, "true")
    assert "CALL restart engine" in out and "CALL start" not in out and "RC=0" in out


def test_a_failed_restart_waits_for_the_exit_then_starts():
    out = _run(1, "true false")
    assert out.count("CALL start engine") == 1
    assert "STARTED engine after a failed restart (try 2/3)" in out and "RC=0" in out


def test_an_engine_that_booted_in_spite_of_the_error_gets_its_boot_time():
    out = _run(1, "true rebooted")
    assert "CALL start" not in out and "RC=0" in out
    assert "STARTED engine by itself after a failed restart (try 2/3)" in out


def test_an_engine_that_never_exits_is_reported_and_never_started():
    out = _run(1, "true true true")
    assert "CALL start" not in out and "RESTART-GAVE-UP engine" in out and "RC=1" in out


def test_a_refused_start_is_tried_again_then_reported():
    out = _run(1, "false", start_rc=1)
    assert out.count("CALL start engine") == 3 and "RESTART-GAVE-UP" in out and "RC=1" in out


def test_every_restart_of_the_loop_goes_through_the_function():
    script = _script()
    assert len(re.findall(r"^\s*docker restart ", script, re.M)) == 1
    assert len(re.findall(r"restart_engine; RESTARTED=\$\?", script)) == 2
    # a failed restart must go back to probing, not sleep for a boot that is not coming
    assert script.count("[ $RESTARTED -eq 0 ] || continue") == 2


def test_the_script_is_valid_shell():
    done = subprocess.run([SH, "-n"], input=_script(), capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert done.returncode == 0, done.stderr
