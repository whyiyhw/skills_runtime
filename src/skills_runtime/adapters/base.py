from pathlib import Path

from skills_runtime.models.resource import ResourceRef
from skills_runtime.models.skill import LoadedSkill, SkillRecord


class SkillBundleAdapter:
    ecosystem_name: str = "generic"

    def detect(self, skill_root: Path) -> bool:
        raise NotImplementedError

    def parse_record(self, skill_root: Path) -> SkillRecord:
        raise NotImplementedError

    def load_skill(self, record: SkillRecord) -> LoadedSkill:
        raise NotImplementedError

    def list_resources(self, skill_root: Path) -> list[ResourceRef]:
        """Discover resources (references, scripts, assets) under skill root."""
        raise NotImplementedError
