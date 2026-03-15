"""Single-step execution with fallback and optional sub-skill recursion."""

from typing import TYPE_CHECKING

from skills_runtime.exceptions import AdapterError, MaxDepthError, SkillParseError
from skills_runtime.models.execution import ExecutionContext, RouteExplanation
from skills_runtime.runtime.context_builder import build_skill_context
from skills_runtime.routing.retrieve import retrieve_skills
from skills_runtime.workflow.models import ChainStep, StepOutput

if TYPE_CHECKING:
    from skills_runtime.main import SkillsRuntime
    from skills_runtime.runtime.event_logger import RuntimeEventLogger


def _resolve_user_input(
    step: ChainStep,
    previous_outputs: list[StepOutput],
) -> str:
    if step.input_override is not None:
        return step.input_override
    if previous_outputs:
        last = previous_outputs[-1]
        return last.text or ""
    return ""


def execute_step(
    runtime: "SkillsRuntime",
    step: ChainStep,
    previous_outputs: list[StepOutput],
    event_logger: "RuntimeEventLogger",
) -> StepOutput:
    """Execute a single step: resolve skill (by skill_id or query), load, build context."""
    skills = runtime.catalog.list()
    user_input = _resolve_user_input(step, previous_outputs)

    if step.skill_id:
        selected = runtime.catalog.get(step.skill_id)
        if not selected:
            event_logger.log("route", "error", "Skill not found", skill_id=step.skill_id)
            return StepOutput(
                skill_id=step.skill_id,
                skill_name=None,
                success=False,
                error=f"Skill not found: {step.skill_id}",
                logs=event_logger.events(),
            )
        explanation = RouteExplanation(
            query=user_input or step.skill_id,
            candidates=[],
            selected=selected.id,
            reason="skill_id",
        )
    else:
        if not step.query:
            event_logger.log("route", "error", "Step has no query and no skill_id")
            return StepOutput(
                skill_id="",
                skill_name=None,
                success=False,
                error="Step must have query or skill_id",
                logs=event_logger.events(),
            )
        _, explanation = runtime.router.route(step.query, skills)
        selected = runtime.catalog.get(explanation.selected) if explanation.selected else None
        if not selected:
            event_logger.log("route", "info", "No skill matched", query=step.query)
            return StepOutput(
                skill_id="",
                skill_name=None,
                success=True,
                text="",
                logs=event_logger.events(),
            )

    try:
        adapter = runtime._adapter_registry.detect(selected.root_dir)
        if adapter is not None:
            loaded = adapter.load_skill(selected)
        else:
            from skills_runtime.runtime.loader import load_skill
            loaded = load_skill(selected)
    except (SkillParseError, AdapterError) as e:
        event_logger.log("load", "error", "Failed to load skill", error=str(e))
        return StepOutput(
            skill_id=selected.id,
            skill_name=selected.name,
            success=False,
            error=str(e),
            logs=event_logger.events(),
        )
    except Exception as e:
        event_logger.log("load", "error", "Failed to load skill", error=str(e))
        return StepOutput(
            skill_id=selected.id,
            skill_name=selected.name,
            success=False,
            error=str(e),
            logs=event_logger.events(),
        )

    event_logger.log(
        "load",
        "info",
        "Skill loaded",
        skill_id=selected.id,
        skill_name=loaded.record.name,
    )

    host_context = {}
    if runtime.host_adapter is not None:
        host_context = runtime.host_adapter.get_runtime_context()

    exec_ctx = ExecutionContext(
        user_input=user_input,
        workspace_root=str(runtime.workspace_root),
        host_context=host_context,
    )

    context_text = build_skill_context(
        loaded,
        exec_ctx,
        previous_outputs=previous_outputs,
    )

    return StepOutput(
        skill_id=selected.id,
        skill_name=loaded.record.name,
        success=True,
        text=context_text,
        logs=event_logger.events(),
    )


def execute_with_fallback(
    runtime: "SkillsRuntime",
    step: ChainStep,
    previous_outputs: list[StepOutput],
    event_logger: "RuntimeEventLogger",
) -> StepOutput:
    """Execute one step; on failure apply fallback (abort / skip / try_next)."""
    if step.skill_id:
        out = execute_step(runtime, step, previous_outputs, event_logger)
        if not out.success and step.fallback == "skip":
            return StepOutput(
                skill_id=out.skill_id,
                skill_name=out.skill_name,
                success=True,
                text="",
                error=None,
                logs=out.logs,
            )
        return out

    if not step.query:
        return StepOutput(
            skill_id="",
            skill_name=None,
            success=False,
            error="Step must have query or skill_id",
            logs=event_logger.events(),
        )

    if step.fallback != "try_next":
        out = execute_step(runtime, step, previous_outputs, event_logger)
        if not out.success and step.fallback == "skip":
            return StepOutput(
                skill_id=out.skill_id,
                skill_name=out.skill_name,
                success=True,
                text="",
                error=None,
                logs=out.logs,
            )
        return out

    skills = runtime.catalog.list()
    candidates = retrieve_skills(
        step.query,
        skills,
        top_k=max(1, step.max_fallback_candidates),
    )
    last_error: StepOutput | None = None
    for cand in candidates:
        sub_step = ChainStep(
            skill_id=cand.skill_id,
            input_override=step.input_override,
            fallback="abort",
        )
        out = execute_step(runtime, sub_step, previous_outputs, event_logger)
        if out.success:
            return out
        last_error = out
    if last_error is not None:
        return last_error
    return StepOutput(
        skill_id="",
        skill_name=None,
        success=False,
        error="No candidates to try",
        logs=event_logger.events(),
    )


def invoke_sub_skill(
    runtime: "SkillsRuntime",
    skill_id_or_query: str,
    input_text: str = "",
    previous_outputs: list[StepOutput] | None = None,
    event_logger: "RuntimeEventLogger | None" = None,
    depth: int = 0,
    max_depth: int = 5,
) -> StepOutput:
    """Invoke a single skill by id or query; enforces max_depth for recursion."""
    if depth >= max_depth:
        raise MaxDepthError(f"Sub-skill recursion depth {depth} >= max_depth {max_depth}")
    from skills_runtime.runtime.event_logger import RuntimeEventLogger
    logger = event_logger or RuntimeEventLogger(bridge_to_logging=False)
    prev = previous_outputs or []
    by_id = runtime.catalog.get(skill_id_or_query)
    if by_id is not None:
        step = ChainStep(skill_id=skill_id_or_query, input_override=input_text or None)
    elif " " not in skill_id_or_query:
        # No spaces: treat as skill_id; not in catalog -> execute_step returns "Skill not found"
        step = ChainStep(skill_id=skill_id_or_query, input_override=input_text or None)
    else:
        step = ChainStep(query=skill_id_or_query, input_override=input_text or None)
    return execute_step(runtime, step, prev, logger)
