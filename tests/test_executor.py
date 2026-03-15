import pytest
from pathlib import Path

from skills_runtime.adapters.registry import AdapterRegistry
from skills_runtime.registry.scanner import scan_skills
from skills_runtime.runtime.loader import load_skill
from skills_runtime.runtime.executor import load_reference, run_skill_script


@pytest.fixture
def loaded_demo_skill(skills_root):
    """Load the demo-skill from example workspace."""
    results = scan_skills(skills_root, AdapterRegistry())
    assert results, "Need at least one skill in examples/workspace/skills"
    record = results[0]
    return load_skill(record)


def test_load_reference(loaded_demo_skill):
    """Can read a reference file by relative path."""
    content = load_reference(loaded_demo_skill, "references/template.md")
    assert "template" in content.lower() or "demo" in content.lower()


def test_run_skill_script(loaded_demo_skill):
    """run_skill_script executes Python script and returns stdout/exit_code."""
    result = run_skill_script(loaded_demo_skill, "scripts/hello.py")
    assert "stdout" in result
    assert "stderr" in result
    assert "exit_code" in result
    assert result["exit_code"] == 0
    assert "hello" in result["stdout"].lower()


def test_resolver_used_for_reference_escape(loaded_demo_skill):
    """load_reference with escaping path raises ValueError."""
    with pytest.raises(ValueError, match="escapes"):
        load_reference(loaded_demo_skill, "../other/file.md")


def test_run_skill_script_uses_sandbox_policy(loaded_demo_skill):
    """run_skill_script accepts SandboxPolicy and uses it for timeout."""
    from skills_runtime.sandbox.policy import SandboxPolicy

    policy = SandboxPolicy(timeout_seconds=60)
    result = run_skill_script(
        loaded_demo_skill, "scripts/hello.py", policy=policy
    )
    assert result["exit_code"] == 0


def test_run_skill_script_logs_to_event_logger(loaded_demo_skill):
    """When event_logger is passed, execute events are recorded."""
    from skills_runtime.runtime.event_logger import RuntimeEventLogger

    logger = RuntimeEventLogger(bridge_to_logging=False)
    run_skill_script(
        loaded_demo_skill,
        "scripts/hello.py",
        event_logger=logger,
    )
    events = logger.events()
    assert any(e.phase == "execute" for e in events)
