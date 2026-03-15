import os

from skills_runtime.adapters.host_base import HostAdapter


class CodexHostAdapter(HostAdapter):
    """Host adapter for Codex-style code workspace."""

    host_name = "codex"

    def get_workspace_root(self) -> str:
        return os.getcwd()

    def get_runtime_context(self) -> dict:
        return {
            "host": "codex",
            "mode": "code-workspace",
        }

    def get_allowed_tools(self) -> list[str]:
        return ["shell", "file_read", "file_write"]
