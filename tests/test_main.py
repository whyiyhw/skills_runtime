"""End-to-end tests for SkillsRuntime.handle() - covers v0.1/v0.5/v0.8 done definition."""
import pytest
from pathlib import Path

from skills_runtime import SkillsRuntime
from skills_runtime.adapters.codex_host import CodexHostAdapter


def test_handle_selects_skill_and_builds_context(workspace_root):
    """Scan -> route -> load -> build context (full minimal loop)."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()

    result = rt.handle("run demo skill")
    assert isinstance(result.success, bool)
    assert result.success
    assert result.skill_id
    assert result.output is not None
    assert result.skill_name is not None
    assert "[SKILL INSTRUCTIONS]" in result.output
    assert "[USER TASK]" in result.output
    assert result.route_explanation is not None
    assert len(result.logs) >= 1


def test_handle_no_match_returns_base(workspace_root):
    """When no skill matches, returns base mode (no skill, success)."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    result = rt.handle("xyznonexistentquery123")
    assert result.skill_id == ""
    assert result.success
    assert result.output is None
    assert result.route_explanation is not None
    assert result.route_explanation.reason == "no_match"


def test_handle_with_host_adapter_injects_context(workspace_root):
    """Host adapter context is included in built context."""
    host = CodexHostAdapter()
    rt = SkillsRuntime(workspace_root, host_adapter=host)
    rt.refresh()
    result = rt.handle("run demo skill")
    assert result.success
    assert result.output is not None
    assert "codex" in result.output or "code-workspace" in result.output


def test_handle_chain_returns_chain_result(workspace_root):
    """handle_chain returns ChainResult with steps."""
    from skills_runtime.workflow import ChainResult, ChainStep

    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    result = rt.handle_chain([ChainStep(query="run demo skill")])
    assert isinstance(result, ChainResult)
    assert result.success
    assert len(result.steps) >= 1


def test_invoke_returns_step_output(workspace_root):
    """invoke returns StepOutput."""
    from skills_runtime.workflow import StepOutput

    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    out = rt.invoke("run demo skill", input="test input")
    assert isinstance(out, StepOutput)
    assert out.success
    assert out.text is not None


def test_install_from_zip(workspace_root, tmp_path):
    """install() from local zip adds skill and returns SkillRecord."""
    import zipfile

    zip_path = tmp_path / "skill.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("SKILL.md", "---\nname: installed-skill\n---\nBody")
    rt = SkillsRuntime(workspace_root)
    record = rt.install(str(zip_path), name="installed-skill")
    assert record.name == "installed-skill"
    assert (record.root_dir / "SKILL.md").exists()
    skills = rt.catalog.list()
    assert any(s.id == record.id for s in skills)
