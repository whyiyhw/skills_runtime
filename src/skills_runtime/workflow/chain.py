"""Chain executor: run a sequence of steps and collect results."""

from typing import TYPE_CHECKING

from skills_runtime.runtime.event_logger import RuntimeEventLogger
from skills_runtime.workflow.models import ChainResult, ChainStep, StepOutput
from skills_runtime.workflow.step_executor import execute_with_fallback

if TYPE_CHECKING:
    from skills_runtime.main import SkillsRuntime


class ChainExecutor:
    """Executes a list of ChainSteps in order; passes previous StepOutputs into each step."""

    def __init__(self, runtime: "SkillsRuntime"):
        self._runtime = runtime

    def run(self, steps: list[ChainStep]) -> ChainResult:
        all_logs: list = []
        step_outputs: list[StepOutput] = []
        previous_outputs: list[StepOutput] = []
        error_message: str | None = None

        for step in steps:
            event_logger = RuntimeEventLogger(bridge_to_logging=False)
            out = execute_with_fallback(
                self._runtime,
                step,
                previous_outputs,
                event_logger,
            )
            all_logs.extend(event_logger.events())
            step_outputs.append(out)

            if not out.success:
                if step.fallback == "abort":
                    error_message = out.error or "Step failed"
                    break
                if step.fallback == "skip":
                    previous_outputs.append(
                        StepOutput(
                            skill_id=out.skill_id,
                            skill_name=out.skill_name,
                            success=True,
                            text="",
                            logs=out.logs,
                        )
                    )
                    continue
                previous_outputs.append(out)
                continue

            previous_outputs.append(out)

        success = error_message is None and all(o.success for o in step_outputs)
        return ChainResult(
            steps=step_outputs,
            success=success,
            error=error_message,
            logs=all_logs,
        )
