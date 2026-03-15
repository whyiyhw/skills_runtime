"""Workflow models for v0.8 chaining, fallback, and step-based execution."""

from dataclasses import dataclass, field
from typing import Any, Literal

from skills_runtime.models.execution import RuntimeEvent


FallbackPolicy = Literal["abort", "skip", "try_next"]


@dataclass
class StepOutput:
    """Structured output from a single workflow step."""

    skill_id: str
    skill_name: str | None
    success: bool
    error: str | None = None
    text: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    references_loaded: list[str] = field(default_factory=list)
    script_results: list[dict[str, Any]] = field(default_factory=list)
    logs: list[RuntimeEvent] = field(default_factory=list)


@dataclass
class ChainStep:
    """Definition of one step in a chain."""

    query: str | None = None
    skill_id: str | None = None
    input_override: str | None = None
    fallback: FallbackPolicy = "abort"
    max_fallback_candidates: int = 3


@dataclass
class ChainResult:
    """Result of executing a chain of steps."""

    steps: list[StepOutput]
    success: bool
    error: str | None = None
    logs: list[RuntimeEvent] = field(default_factory=list)
