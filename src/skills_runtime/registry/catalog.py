from pathlib import Path
from typing import TYPE_CHECKING

from skills_runtime.models.skill import SkillRecord
from skills_runtime.registry.scanner import scan_skills

if TYPE_CHECKING:
    from skills_runtime.adapters.registry import AdapterRegistry
    from skills_runtime.registry.cache import SkillCache


class SkillCatalog:
    def __init__(
        self,
        skills_root: Path,
        adapter_registry: "AdapterRegistry",
        skill_cache: "SkillCache | None" = None,
    ):
        self.skills_root = skills_root
        self.adapter_registry = adapter_registry
        self.skill_cache = skill_cache
        self._skills: list[SkillRecord] = []

    def refresh(self) -> None:
        self._skills = scan_skills(
            self.skills_root,
            self.adapter_registry,
            self.skill_cache,
        )

    def list(self) -> list[SkillRecord]:
        return self._skills

    def get(self, skill_id: str) -> SkillRecord | None:
        for skill in self._skills:
            if skill.id == skill_id:
                return skill
        return None
