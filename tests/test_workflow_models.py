"""Tests for workflow models: StepOutput, ChainStep, FallbackPolicy, ChainResult."""
import pytest

from skills_runtime.models.execution import RuntimeEvent
from skills_runtime.workflow.models import ChainResult, ChainStep, FallbackPolicy, StepOutput


def test_step_output_defaults():
    out = StepOutput(skill_id="id1", skill_name="demo", success=True)
    assert out.skill_id == "id1"
    assert out.skill_name == "demo"
    assert out.success is True
    assert out.error is None
    assert out.text is None
    assert out.data == {}
    assert out.references_loaded == []
    assert out.script_results == []
    assert out.logs == []


def test_chain_step_defaults():
    step = ChainStep()
    assert step.query is None
    assert step.skill_id is None
    assert step.input_override is None
    assert step.fallback == "abort"
    assert step.max_fallback_candidates == 3


def test_chain_step_with_query():
    step = ChainStep(query="run demo", fallback="try_next")
    assert step.query == "run demo"
    assert step.fallback == "try_next"


def test_chain_result():
    steps = [
        StepOutput(skill_id="a", skill_name="first", success=True, text="out1"),
        StepOutput(skill_id="b", skill_name="second", success=True, text="out2"),
    ]
    result = ChainResult(steps=steps, success=True)
    assert len(result.steps) == 2
    assert result.success is True
    assert result.error is None
    assert result.steps[0].text == "out1"
    assert result.steps[1].skill_name == "second"


def test_fallback_policy_literal():
    """FallbackPolicy is a Literal type; values are valid."""
    for p in ("abort", "skip", "try_next"):
        step = ChainStep(fallback=p)
        assert step.fallback == p
