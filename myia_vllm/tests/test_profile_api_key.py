"""The production engine and its two rollbacks get the API key from the environment.

`docker inspect` and `ps` print a command line, so a key passed with `--api-key` leaks
into every log and conversation that shows it. These tests run the real boot script of
each compose profile against a fake `vllm`: no container, no GPU, no network.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PROFILES = Path(__file__).resolve().parents[1] / "configs" / "docker" / "profiles"
ENGINES = {
    "medium-muse-glimmer-15.yml": "vllm-medium-muse-glimmer-15",
    "medium-qwen4-35b-a3b.yml": "vllm-medium-qwen4-35b-a3b",
    "medium-swift15-27b-fstier.yml": "vllm-medium-swift15-27b",
}
SH = shutil.which("sh")
# The key guard (middleware/key_guard.py, 31/12): on every engine profile of this host since
# 31/12 (Muse first, then the two rollbacks, each checked on its own image in a throwaway
# container).  The knob that switches it off is per profile.
GUARDED = set(ENGINES)
KNOB = {
    "medium-muse-glimmer-15.yml": "KEY_GUARD_MUSE15",
    "medium-qwen4-35b-a3b.yml": "KEY_GUARD_QWEN4",
    "medium-swift15-27b-fstier.yml": "KEY_GUARD_SWIFT15",
}
FAILOVER = Path(__file__).resolve().parents[1] / "_iteration_log" / "muse_glimmer_15_eval" / "scripts"
CAPTURE = "error_source_capture.ErrorSourceCapture"
pytestmark = [
    pytest.mark.skipif(SH is None, reason="needs a POSIX shell"),
    pytest.mark.parametrize("profile", ENGINES),
]


def _service(profile: str) -> str:
    text = (PROFILES / profile).read_text(encoding="utf-8")
    after = text.split(f"\n  {ENGINES[profile]}:\n", 1)[1]
    return re.split(r"^  [a-z][\w.-]*:\n", after, maxsplit=1, flags=re.M)[0]


def _script(profile: str) -> str:
    """The boot script as the container receives it: compose resolves `${NAME:-default}`
    (here with an empty .env), then turns `$$` into `$`."""
    lines = []
    for line in _service(profile).split("      - |\n", 1)[1].splitlines():
        if line.strip() and not line.startswith("        "):
            break
        lines.append(line[8:])
    text = "\n".join(lines).replace("$$", "\0")
    text = re.sub(r"\$\{\w+:-([^}]*)\}", r"\1", text)
    assert "${" not in text, "a compose variable without a default is in the command"
    return text.replace("\0", "$") + "\n"


def _boot(profile: str, tmp_path: Path, **env: str):
    script = _script(profile)
    # The real script purges /dev/shm: give it an empty folder instead.
    (tmp_path / "shm").mkdir()
    script = script.replace("/dev/shm", (tmp_path / "shm").as_posix())
    fake = 'vllm() { printf "ARG %s\\n" "$@"; }\n'
    if "SNAP=" in script:
        snapshot = tmp_path / "snapshot"
        snapshot.mkdir()
        (snapshot / "config.json").write_text("{}")
        for i in range(265):
            (snapshot / f"model-{i:03}.safetensors").touch()
        script = re.sub(
            r"^SNAP=.*$", f"SNAP='{snapshot.as_posix()}'", script, flags=re.M
        )
    else:  # the mount guard of the rollbacks looks for one file above 4 GB
        fake += "find() { echo 5000000000; }\n"
    script = script.replace("exec vllm serve", "vllm serve")
    base = {k: v for k, v in os.environ.items() if not k.startswith("VLLM_")}
    return subprocess.run(
        [SH, "-c", fake + script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        env={**base, "TMPDIR": tmp_path.as_posix(), **env},
    )


def _args(done) -> list[str]:
    return [line[4:] for line in done.stdout.splitlines() if line.startswith("ARG ")]


def test_one_key_stays_out_of_the_command_line(profile, tmp_path):
    done = _boot(profile, tmp_path, VLLM_API_KEY="k-current")
    assert done.returncode == 0, done.stderr
    tail = ["--middleware", CAPTURE]
    if profile in GUARDED:
        tail += ["--middleware", "key_guard.KeyGuard"]
    assert _args(done)[-len(tail):] == tail
    assert "k-current" not in done.stdout
    assert "--api-key" not in done.stdout
    assert "--config" not in done.stdout
    assert not (tmp_path / "vllm_keys.yaml").exists()


def test_the_key_guard_follows_and_can_be_switched_off(profile, tmp_path):
    # The flag is repeated, one value each: with one --middleware, the engine's parser reads
    # a second value as its model tag (measured in the served image, 31/12).
    (tmp_path / "on").mkdir()
    (tmp_path / "off").mkdir()
    done = _boot(profile, tmp_path / "on", VLLM_API_KEY="k-current")
    assert done.returncode == 0, done.stderr
    args = _args(done)
    at = args.index("--middleware")
    assert args[at:at + 4] == ["--middleware", CAPTURE, "--middleware", "key_guard.KeyGuard"]
    off = _boot(profile, tmp_path / "off", VLLM_API_KEY="k-current", **{KNOB[profile]: "0"})
    assert off.returncode == 0, off.stderr
    assert "key_guard" not in off.stdout
    assert _args(off)[-1] == CAPTURE
    assert f"- {KNOB[profile]}=${{{KNOB[profile]}:-1}} " in _service(profile)


def test_the_failover_pair_carries_the_guard(profile):
    # The pair (GPU 0 + GPU 2, used when GPU 1 falls) is a shell script, not a compose
    # profile: same guard, same knob, so a failover does not reopen the hole measured on
    # 31/12 (17 generations without a key through /invocations).  `profile` is unused:
    # the module mark parametrizes every test of this file.
    entry = (FAILOVER / "serve_muse_single_card_entrypoint.sh").read_text(encoding="utf-8")
    launcher = (FAILOVER / "serve_muse_single_card_wsl.sh").read_text(encoding="utf-8")
    assert 'GUARD="--middleware key_guard.KeyGuard"' in entry
    assert "$GUARD" in entry
    assert 'if [ "${KEY_GUARD_MUSE15:-1}" = "0" ]; then GUARD=""; fi' in entry
    assert '-e KEY_GUARD_MUSE15="${KEY_GUARD_MUSE15:-1}"' in launcher


def test_the_previous_key_is_accepted_during_a_change(profile, tmp_path):
    done = _boot(
        profile, tmp_path, VLLM_API_KEY="k-current", VLLM_API_KEY_OLD="k-previous"
    )
    assert done.returncode == 0, done.stderr
    assert "k-current" not in done.stdout
    assert "k-previous" not in done.stdout
    args = _args(done)
    # The name only: Git Bash rewrites the Windows temporary folder to /tmp.
    config = tmp_path / Path(args[args.index("--config") + 1]).name
    model = args[args.index("--model") + 1]
    assert config.read_text() == (
        f'model: "{model}"\napi-key:\n  - "k-current"\n  - "k-previous"\n'
    )
    if os.name == "posix":
        assert config.stat().st_mode & 0o077 == 0


def test_no_key_refuses_to_start(profile, tmp_path):
    done = _boot(profile, tmp_path, VLLM_API_KEY="")
    assert done.returncode == 1
    assert "NO-API-KEY" in done.stdout
    assert "ARG " not in done.stdout


def test_compose_puts_no_key_in_the_command(profile):
    command, environment = _service(profile).split("    environment:\n", 1)
    assert "VLLM_API_KEY_MEDIUM}" not in command
    assert "- VLLM_API_KEY=${VLLM_API_KEY_MEDIUM} " in environment
    assert "- VLLM_API_KEY_OLD=${VLLM_API_KEY_MEDIUM_OLD:-} " in environment
