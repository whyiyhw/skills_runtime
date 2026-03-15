"""Tests for PermissionHook integration in executor."""
import pytest
from pathlib import Path

from skills_runtime.sandbox.hooks import PermissionHook
from skills_runtime.sandbox.policy import SandboxPolicy
from skills_runtime.exceptions import ScriptExecutionError


def test_permission_hook_default_allows():
    """Default PermissionHook allows all."""
    hook = PermissionHook()
    from skills_runtime.models.skill import SkillRecord
    rec = SkillRecord(id="x", name="x", root_dir=Path("/tmp"), entrypoint=Path("/tmp/SKILL.md"))
    policy = SandboxPolicy()
    assert hook.before_script_execute(rec, Path("/tmp/s.py"), policy) is True
    assert hook.before_network_access(rec, "http://x") is True
    assert hook.before_file_write(rec, Path("/tmp/f")) is True


def test_executor_denies_when_hook_returns_false(workspace_root):
    """When a hook returns False for before_script_execute, run_skill_script raises."""
    from skills_runtime.adapters.registry import AdapterRegistry
    from skills_runtime.registry.scanner import scan_skills
    from skills_runtime.runtime.loader import load_skill
    from skills_runtime.runtime.executor import run_skill_script

    class DenyHook(PermissionHook):
        def before_script_execute(self, skill, script_path, policy):
            return False

    skills_root = workspace_root / "skills"
    results = scan_skills(skills_root, AdapterRegistry())
    assert results
    loaded = load_skill(results[0])
    policy = SandboxPolicy(hooks=[DenyHook()])
    with pytest.raises(ScriptExecutionError, match="denied"):
        run_skill_script(loaded, "scripts/hello.py", policy=policy)
