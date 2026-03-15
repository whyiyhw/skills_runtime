from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SandboxPolicy:
    allow_network: bool = False
    timeout_seconds: int = 30
    allow_python_scripts: bool = True
    max_output_bytes: int = 1_048_576  # 1MB stdout+stderr cap
    allowed_paths: list[Path] | None = None  # None = skill root only
    env_whitelist: list[str] | None = None  # None = inherit all
    blocked_modules: list[str] | None = None  # reserved for future use
    hooks: list = field(default_factory=list)  # list of PermissionHook
