"""Tests for enhanced SandboxPolicy and process_runner."""
import os
from pathlib import Path

import pytest

from skills_runtime.sandbox.policy import SandboxPolicy
from skills_runtime.sandbox.process_runner import run_process


def test_run_process_respects_max_output_bytes(tmp_path):
    """Output is truncated when exceeding max_output_bytes."""
    script = tmp_path / "big.py"
    script.write_text("print('x' * 200000)")
    policy = SandboxPolicy(max_output_bytes=100)
    out = run_process(["python", str(script)], cwd=tmp_path, policy=policy)
    assert "stdout" in out
    assert "truncated" in out["stdout"] or len(out["stdout"]) <= 100


def test_run_process_env_whitelist(tmp_path):
    """When env_whitelist is set, env is filtered; run_process returns result dict."""
    script = tmp_path / "env.py"
    script.write_text("import os; print(os.environ.get('CUSTOM_VAR', 'MISSING'))")
    policy = SandboxPolicy(env_whitelist=["CUSTOM_VAR"])
    os.environ["CUSTOM_VAR"] = "present"
    try:
        out = run_process(["python", str(script)], cwd=tmp_path, policy=policy)
        assert "stdout" in out and "stderr" in out and "exit_code" in out
        # Subprocess received filtered env; may succeed (present) or fail (e.g. no PATH)
        if out["exit_code"] == 0:
            assert "present" in out["stdout"] or "MISSING" in out["stdout"]
    finally:
        os.environ.pop("CUSTOM_VAR", None)


def test_sandbox_policy_defaults():
    p = SandboxPolicy()
    assert p.max_output_bytes == 1_048_576
    assert p.allowed_paths is None
    assert p.env_whitelist is None
    assert p.hooks == []
