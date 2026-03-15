import time
from dataclasses import dataclass, field
from typing import Any, Literal, Optional


@dataclass
class ExecutionContext:
    user_input: str
    workspace_root: str
    host_context: dict[str, Any] = field(default_factory=dict)
    loaded_references: list[str] = field(default_factory=list)
    tool_outputs: list[str] = field(default_factory=list)


EventPhase = Literal["scan", "route", "load", "resolve", "execute"]
EventLevel = Literal["debug", "info", "warning", "error"]


@dataclass
class RuntimeEvent:
    phase: EventPhase
    level: EventLevel
    message: str
    data: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass
class RouteCandidate:
    skill_name: str
    skill_id: str
    score: int
    matched_tokens: list[str]


@dataclass
class RouteExplanation:
    query: str
    candidates: list[RouteCandidate]
    selected: Optional[str]  # skill_id
    reason: str  # "top_score", "no_match", etc.


@dataclass
class ExecutionResult:
    skill_id: str
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None
    logs: list[RuntimeEvent] = field(default_factory=list)
    route_explanation: Optional[RouteExplanation] = None
    skill_name: Optional[str] = None
