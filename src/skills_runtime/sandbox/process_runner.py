import os
import subprocess
from pathlib import Path

from skills_runtime.sandbox.policy import SandboxPolicy


def run_process(
    command: list[str], cwd: Path, policy: SandboxPolicy
) -> dict:
    env = os.environ.copy()
    if policy.env_whitelist is not None:
        env = {k: v for k, v in env.items() if k in policy.env_whitelist}
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=policy.timeout_seconds,
        env=env,
    )
    stdout = result.stdout or ""
    stderr = result.stderr or ""
    cap = policy.max_output_bytes
    if cap > 0 and len(stdout) + len(stderr) > cap:
        if len(stdout) > cap // 2:
            stdout = stdout[: cap // 2] + "\n... (truncated)"
        if len(stderr) > cap // 2:
            stderr = stderr[: cap // 2] + "\n... (truncated)"
    return {
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": result.returncode,
    }
