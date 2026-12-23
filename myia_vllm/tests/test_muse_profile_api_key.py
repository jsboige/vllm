"""The Muse engine gets its API key from the environment, never from its command line.

`docker inspect` and `ps` print a command line, so a key passed with `--api-key` leaks into
every log and conversation that shows it. These tests run the real boot script of the compose
profile against a fake `vllm`: no container, no GPU, no network.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PROFILE = (
    Path(__file__).resolve().parents[1]
    / "configs"
    / "docker"
    / "profiles"
    / "medium-muse-glimmer-15.yml"
)
SH = shutil.which("sh")
pytestmark = pytest.mark.skipif(SH is None, reason="needs a POSIX shell")


def _service() -> str:
    text = PROFILE.read_text(encoding="utf-8")
    after = text.split("  vllm-medium-muse-glimmer-15:\n", 1)[1]
    return after.split("  watchdog-muse-glimmer-15:\n", 1)[0]


def _script() -> str:
    """The boot script as the container receives it: compose resolves `${NAME:-default}` (here
    with an empty .env), then turns `$$` into `$`."""
    lines = []
    for line in _service().split("      - |\n", 1)[1].splitlines():
        if line.strip() and not line.startswith("        "):
            break
        lines.append(line[8:])
    text = "\n".join(lines).replace("$$", "\0")
    text = re.sub(r"\$\{\w+:-([^}]*)\}", r"\1", text)
    assert "${" not in text, "a compose variable without a default is in the command"
    return text.replace("\0", "$") + "\n"


def _boot(tmp_path: Path, **env: str):
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    (snapshot / "config.json").write_text("{}")
    for i in range(265):
        (snapshot / f"model-{i:03}.safetensors").touch()
    script = re.sub(
        r"^SNAP=.*$", f"SNAP='{snapshot.as_posix()}'", _script(), flags=re.M
    )
    fake = 'vllm() { printf "ARG %s\\n" "$@"; }\n'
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


def test_one_key_stays_out_of_the_command_line(tmp_path):
    done = _boot(tmp_path, VLLM_API_KEY="k-current")
    assert done.returncode == 0, done.stderr
    assert "ARG --middleware" in done.stdout
    assert "k-current" not in done.stdout
    assert "--api-key" not in done.stdout
    assert "--config" not in done.stdout
    assert not (tmp_path / "vllm_keys.yaml").exists()


def test_the_previous_key_is_accepted_during_a_change(tmp_path):
    done = _boot(tmp_path, VLLM_API_KEY="k-current", VLLM_API_KEY_OLD="k-previous")
    assert done.returncode == 0, done.stderr
    assert "k-current" not in done.stdout
    assert "k-previous" not in done.stdout
    args = [line[4:] for line in done.stdout.splitlines() if line.startswith("ARG ")]
    # The name only: Git Bash rewrites the Windows temporary folder to /tmp.
    config = tmp_path / Path(args[args.index("--config") + 1]).name
    model = args[args.index("--model") + 1]
    assert config.read_text() == (
        f'model: "{model}"\napi-key:\n  - "k-current"\n  - "k-previous"\n'
    )
    if os.name == "posix":
        assert config.stat().st_mode & 0o077 == 0


def test_no_key_refuses_to_start(tmp_path):
    done = _boot(tmp_path, VLLM_API_KEY="")
    assert done.returncode == 1
    assert "NO-API-KEY" in done.stdout
    assert "ARG " not in done.stdout


def test_compose_puts_no_key_in_the_command():
    command, environment = _service().split("    environment:\n", 1)
    assert "VLLM_API_KEY_MEDIUM}" not in command
    assert "- VLLM_API_KEY=${VLLM_API_KEY_MEDIUM} " in environment
