"""Permission hooks: called before potentially dangerous operations. Return False to deny."""

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from skills_runtime.models.skill import SkillRecord
    from skills_runtime.sandbox.policy import SandboxPolicy


class PermissionHook:
    """Base for hooks that can allow or deny operations."""

    def before_script_execute(
        self,
        skill: "SkillRecord",
        script_path: Path,
        policy: "SandboxPolicy",
    ) -> bool:
        """Return False to deny script execution."""
        return True

    def before_network_access(self, skill: "SkillRecord", url: str) -> bool:
        """Return False to deny network access."""
        return True

    def before_file_write(self, skill: "SkillRecord", path: Path) -> bool:
        """Return False to deny file write."""
        return True
