from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class SkillRecord:
    id: str
    name: str
    root_dir: Path
    entrypoint: Path
    description: Optional[str] = None
    frontmatter: Optional[dict[str, Any]] = None


@dataclass
class LoadedSkill:
    record: SkillRecord
    instructions: str
    frontmatter: dict[str, Any] | None = None
    resolved_resources: list[str] = field(default_factory=list)
