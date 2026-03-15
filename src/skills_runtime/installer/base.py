"""Base installer interface for skills."""

from pathlib import Path


class SkillInstaller:
    """Base for installing a skill from a source (zip path/URL, git URL, etc.)."""

    def install(self, source: str, target_dir: Path) -> Path:
        """Install from source into target_dir. Return the skill root path (must contain SKILL.md)."""
        raise NotImplementedError
