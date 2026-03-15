"""Tests for chain execution: handle_chain with multiple steps."""
import pytest
from pathlib import Path

from skills_runtime import SkillsRuntime
from skills_runtime.workflow import ChainResult, ChainStep


def test_handle_chain_two_steps(workspace_root):
    """Two steps: demo skill then summarizer; second receives first output."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    result = rt.handle_chain([
        ChainStep(query="run demo skill"),
        ChainStep(query="summarize the output"),
    ])
    assert isinstance(result, ChainResult)
    assert result.success
    assert len(result.steps) == 2
    assert result.steps[0].success
    assert result.steps[0].skill_name is not None
    assert result.steps[0].text is not None
    assert "[SKILL INSTRUCTIONS]" in (result.steps[0].text or "")
    assert result.steps[1].success
    assert "[PREVIOUS STEP OUTPUTS]" in (result.steps[1].text or "")


def test_handle_chain_single_step_by_query(workspace_root):
    """Single step by query behaves like one step."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    result = rt.handle_chain([ChainStep(query="run demo skill")])
    assert result.success
    assert len(result.steps) == 1
    assert result.steps[0].success
    assert result.steps[0].text


def test_handle_chain_single_step_by_skill_id(workspace_root):
    """Single step by skill_id uses catalog.get."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    skills = rt.catalog.list()
    assert skills
    skill_id = skills[0].id
    result = rt.handle_chain([
        ChainStep(skill_id=skill_id, input_override="custom input"),
    ])
    assert result.success
    assert len(result.steps) == 1
    assert result.steps[0].skill_id == skill_id
    assert "custom input" in (result.steps[0].text or "")


def test_handle_chain_empty_steps(workspace_root):
    """Empty list of steps returns success with no steps."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    result = rt.handle_chain([])
    assert result.success
    assert result.steps == []
