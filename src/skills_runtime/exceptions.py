"""skills_runtime exception hierarchy."""


class SkillsRuntimeError(Exception):
    """Base exception for skills_runtime."""


class PathEscapeError(SkillsRuntimeError, ValueError):
    """Raised when a path escapes the skill root."""


class SkillParseError(SkillsRuntimeError):
    """Raised when SKILL.md or frontmatter parsing fails."""


class SkillNotFoundError(SkillsRuntimeError):
    """Raised when no matching skill is found for the request."""


class ResourceLoadError(SkillsRuntimeError):
    """Raised when loading a reference or asset fails."""


class ScriptExecutionError(SkillsRuntimeError):
    """Raised when script execution fails or times out."""


class AdapterError(SkillsRuntimeError):
    """Raised when adapter detect/parse/load fails."""


class WorkflowError(SkillsRuntimeError):
    """Raised when chain execution fails (workflow-level)."""


class MaxDepthError(WorkflowError):
    """Raised when sub-skill recursion depth exceeds the limit (default 5)."""


class InstallError(SkillsRuntimeError):
    """Raised when skill installation from zip/git or registry fails."""
