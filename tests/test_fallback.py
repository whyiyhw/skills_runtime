"""Tests for fallback policy: abort, skip, try_next."""
import pytest
from pathlib import Path

from skills_runtime import SkillsRuntime
from skills_runtime.workflow import ChainResult, ChainStep


def test_fallback_skip_continues(workspace_root):
    """When a step fails with fallback=skip, chain continues with placeholder."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    skills = rt.catalog.list()
    assert skills
    # First step: real skill. Second step: invalid skill_id so load fails; skip replaces with placeholder.
    result = rt.handle_chain([
        ChainStep(query="run demo skill"),
        ChainStep(skill_id="nonexistent-skill-id-12345", fallback="skip"),
    ])
    assert len(result.steps) == 2
    assert result.steps[0].success
    # With skip, failed step is replaced by success placeholder so chain completes
    assert result.steps[1].success
    assert result.steps[1].text == ""
    assert result.success
    assert result.error is None


def test_fallback_abort_stops_chain(workspace_root):
    """When a step fails with fallback=abort, chain stops and success=False."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    result = rt.handle_chain([
        ChainStep(query="run demo skill"),
        ChainStep(skill_id="nonexistent-skill-id-12345", fallback="abort"),
    ])
    assert len(result.steps) == 2
    assert result.steps[0].success
    assert not result.steps[1].success
    assert not result.success
    assert result.error is not None


def test_fallback_try_next_uses_alternate_candidate(workspace_root):
    """With try_next, if first candidate fails we try next from routing."""
    rt = SkillsRuntime(workspace_root)
    rt.refresh()
    # Query that can match multiple skills; try_next tries in order
    result = rt.handle_chain([
        ChainStep(query="demo skill", fallback="try_next", max_fallback_candidates=3),
    ])
    assert result.success
    assert len(result.steps) == 1
    assert result.steps[0].success
