"""Default skill bundle adapter: single canonical format (SKILL.md + references/scripts/assets)."""

import uuid
from pathlib import Path

from skills_runtime.adapters.base import SkillBundleAdapter
from skills_runtime.models.resource import ResourceRef
from skills_runtime.models.skill import LoadedSkill, SkillRecord
from skills_runtime.registry.parser import parse_skill_markdown
from skills_runtime.runtime.resolver import resolve_skill_path


class DefaultSkillAdapter(SkillBundleAdapter):
    """Unified adapter for directory-based skills with SKILL.md."""

    ecosystem_name = "skills_runtime"

    def detect(self, skill_root: Path) -> bool:
        return (skill_root / "SKILL.md").exists()

    def parse_record(self, skill_root: Path) -> SkillRecord:
        skill_root = skill_root.resolve()
        skill_md = skill_root / "SKILL.md"
        frontmatter, body = parse_skill_markdown(skill_md)
        name = (
            frontmatter.get("name")
            if frontmatter and isinstance(frontmatter.get("name"), str)
            else skill_root.name
        )
        description = (
            frontmatter.get("description")
            if frontmatter and isinstance(frontmatter.get("description"), str)
            else body[:200].strip().replace("\n", " ")
        )
        return SkillRecord(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            root_dir=skill_root,
            entrypoint=skill_md,
            frontmatter=frontmatter,
        )

    def load_skill(self, record: SkillRecord) -> LoadedSkill:
        frontmatter, body = parse_skill_markdown(record.entrypoint)
        resources = self.list_resources(record.root_dir)
        resolved_resources = [r.rel_path for r in resources]
        return LoadedSkill(
            record=record,
            instructions=body,
            frontmatter=frontmatter,
            resolved_resources=resolved_resources,
        )

    def list_resources(self, skill_root: Path) -> list[ResourceRef]:
        skill_root = skill_root.resolve()
        result: list[ResourceRef] = []
        for kind, subdir in [
            ("reference", "references"),
            ("script", "scripts"),
            ("asset", "assets"),
        ]:
            dir_path = skill_root / subdir
            if not dir_path.is_dir():
                continue
            for f in dir_path.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(skill_root)
                    rel_path = str(rel).replace("\\", "/")
                    abs_path = resolve_skill_path(skill_root, rel_path)
                    result.append(
                        ResourceRef(kind=kind, rel_path=rel_path, abs_path=abs_path)
                    )
        return result
