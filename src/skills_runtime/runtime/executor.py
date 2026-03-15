import subprocess
import time
from pathlib import Path
from typing import TYPE_CHECKING

from skills_runtime.exceptions import ResourceLoadError, ScriptExecutionError
from skills_runtime.models.skill import LoadedSkill
from skills_runtime.runtime.resolver import resolve_skill_path
from skills_runtime.sandbox.policy import SandboxPolicy
from skills_runtime.sandbox.process_runner import run_process

if TYPE_CHECKING:
    from skills_runtime.runtime.event_logger import RuntimeEventLogger


def load_reference(
    skill: LoadedSkill,
    rel_path: str,
    event_logger: "RuntimeEventLogger | None" = None,
) -> str:
    path = resolve_skill_path(skill.record.root_dir, rel_path)
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as e:
        if event_logger:
            event_logger.log(
                "resolve", "error", "Failed to load reference", rel_path=rel_path, error=str(e)
            )
        raise ResourceLoadError(f"Failed to load {rel_path}: {e}") from e
    if event_logger:
        event_logger.log(
            "load", "info", "Loaded reference", rel_path=rel_path, length=len(content)
        )
    return content


def run_skill_script(
    skill: LoadedSkill,
    rel_path: str,
    args: list[str] | None = None,
    policy: SandboxPolicy | None = None,
    event_logger: "RuntimeEventLogger | None" = None,
) -> dict:
    args = args or []
    if policy is None:
        policy = SandboxPolicy()
    script_path = resolve_skill_path(skill.record.root_dir, rel_path)
    for hook in policy.hooks:
        if not hook.before_script_execute(skill.record, script_path, policy):
            if event_logger:
                event_logger.log(
                    "execute", "warning", "Script execution denied by hook",
                    rel_path=rel_path,
                )
            raise ScriptExecutionError(f"Execution denied by policy hook: {rel_path}")
    command = ["python", str(script_path), *args]
    start = time.perf_counter()
    if event_logger:
        event_logger.log(
            "execute", "info", "Starting script", rel_path=rel_path, command=command
        )
    try:
        result = run_process(command, cwd=skill.record.root_dir, policy=policy)
    except subprocess.TimeoutExpired as e:
        elapsed = time.perf_counter() - start
        if event_logger:
            event_logger.log(
                "execute", "error", "Script timed out",
                rel_path=rel_path, timeout=policy.timeout_seconds, elapsed=elapsed,
            )
        raise ScriptExecutionError(f"Script timed out: {rel_path}") from e
    except Exception as e:
        elapsed = time.perf_counter() - start
        if event_logger:
            event_logger.log(
                "execute", "error", "Script execution failed",
                rel_path=rel_path, error=str(e), elapsed=elapsed,
            )
        raise ScriptExecutionError(f"Script failed: {rel_path}") from e

    elapsed = time.perf_counter() - start
    if event_logger:
        event_logger.log(
            "execute", "info", "Script finished",
            rel_path=rel_path,
            exit_code=result["exit_code"],
            stdout_len=len(result.get("stdout", "") or ""),
            stderr_len=len(result.get("stderr", "") or ""),
            elapsed=elapsed,
        )
    return result
