from skills_runtime.models.skill import LoadedSkill, SkillRecord
from skills_runtime.registry.parser import parse_skill_markdown


def load_skill(record: SkillRecord) -> LoadedSkill:
    frontmatter, body = parse_skill_markdown(record.entrypoint)
    return LoadedSkill(
        record=record,
        instructions=body,
        frontmatter=frontmatter,
    )
