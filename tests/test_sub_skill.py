"""Tests for invoke() and sub-skill recursion depth."""
import pytest
from pathlib import Path

from skills_runtime import SkillsRuntime
from skills_runtime.exceptions import MaxDepthError
from skills_runtime.workflow import StepOutput


def test_invoke_by_query(workspace_root):
    """invoke(skill_id_or_query, input) with query returns StepOutput."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    out = rt.invoke("run demo skill", input="hello")
    assert isinstance(out, StepOutput)
    assert out.success
    assert out.skill_id
    assert out.text is not None
    assert "hello" in out.text or "[USER TASK]" in out.text


def test_invoke_by_skill_id(workspace_root):
    """invoke with skill_id uses catalog.get."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    skills = rt.catalog.list()
    assert skills
    skill_id = skills[0].id
    out = rt.invoke(skill_id, input="custom")
    assert out.success
    assert out.skill_id == skill_id
    assert "custom" in (out.text or "")


def test_invoke_nonexistent_skill_id_fails(workspace_root):
    """invoke with nonexistent skill_id returns failed StepOutput."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    out = rt.invoke("nonexistent-id-xyz", input="")
    assert not out.success
    assert "not found" in (out.error or "").lower() or "Skill" in (out.error or "")


def test_invoke_max_depth_raises(workspace_root):
    """When depth >= max_depth, invoke_sub_skill raises MaxDepthError."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    with pytest.raises(MaxDepthError, match="depth|max_depth"):
        rt.invoke("demo skill", input="", depth=5, max_depth=5)
    with pytest.raises(MaxDepthError):
        rt.invoke("demo skill", input="", depth=10, max_depth=5)


def test_invoke_depth_zero_ok(workspace_root):
    """depth=0 is allowed (normal external call)."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    out = rt.invoke("demo skill", input="ok", depth=0, max_depth=5)
    assert out.success
