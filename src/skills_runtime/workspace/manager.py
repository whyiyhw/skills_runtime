from pathlib import Path


class WorkspaceManager:
    def __init__(self, root: Path):
        self.root = root

    @property
    def skills_root(self) -> Path:
        return self.root / "skills"

    @property
    def agents_file(self) -> Path:
        return self.root / "AGENTS.md"

    @property
    def tools_file(self) -> Path:
        return self.root / "TOOLS.md"
