"""Run catalogued scripts safely: no shell, no stdin, bounded time and output."""
import os
import subprocess
import sys
from pathlib import Path

MAX_OUTPUT = 200_000


def _clip(text: str) -> str:
    return text if len(text) <= MAX_OUTPUT else text[:MAX_OUTPUT] + "\n…[truncated]"


def run_script(script_path: Path, args: list[str], env_extra: dict, timeout: int) -> dict:
    env = {**os.environ, **env_extra, "PYTHONUNBUFFERED": "1"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script_path), *args],
            cwd=script_path.parent,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "exit_code": proc.returncode,
            "stdout": _clip(proc.stdout),
            "stderr": _clip(proc.stderr),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        return {"exit_code": None, "stdout": _clip(out), "stderr": _clip(err), "timed_out": True}
