import json

from skills_runtime.models.execution import ExecutionContext
from skills_runtime.models.skill import LoadedSkill


def build_skill_context(
    skill: LoadedSkill,
    context: ExecutionContext,
    previous_outputs: list | None = None,
) -> str:
    parts = [
        "You are executing a selected skill inside a controlled runtime.",
        "Only use resources that have been explicitly loaded.",
        "Do not invent file contents or execution results.",
        "",
        "[SKILL INSTRUCTIONS]",
        skill.instructions,
        "",
        "[USER TASK]",
        context.user_input,
    ]

    if previous_outputs:
        parts.extend(["", "[PREVIOUS STEP OUTPUTS]"])
        for i, out in enumerate(previous_outputs, 1):
            label = out.skill_name or out.skill_id
            parts.append(f"--- Step {i} (skill: {label}) ---")
            parts.append(out.text or "(no text output)")
            if out.data:
                parts.append("--- Step {} Data ---".format(i))
                parts.append(json.dumps(out.data, ensure_ascii=False))
        parts.append("")

    if context.host_context:
        parts.extend(["", "[HOST CONTEXT]", str(context.host_context)])

    if context.loaded_references:
        parts.extend(["", "[LOADED REFERENCES]", *context.loaded_references])

    if context.tool_outputs:
        parts.extend(["", "[TOOL OUTPUTS]", *context.tool_outputs])

    return "\n".join(parts)
