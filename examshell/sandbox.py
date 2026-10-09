import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SandboxResult:
    ok: bool
    stdout: str
    stderr: str
    timed_out: bool


def run_script(script, args, timeout=5.0):
    cmd = [sys.executable, "-I", str(Path(script)), *[str(a) for a in args]]
    try:
        p = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return SandboxResult(False, "", "", True)
    return SandboxResult(p.returncode == 0, p.stdout, p.stderr, False)
