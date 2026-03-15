"""Host adapter base: adapts the host environment (workspace, tools, context)."""


class HostAdapter:
    """Base for host environment adapters (Codex, CLI, Web, etc.)."""

    host_name: str = "generic"

    def get_workspace_root(self) -> str:
        """Return the workspace root path as a string."""
        raise NotImplementedError

    def get_runtime_context(self) -> dict:
        """Return host-specific context (host, mode, etc.) for execution."""
        raise NotImplementedError

    def get_allowed_tools(self) -> list[str]:
        """Return the list of tool names allowed by this host."""
        raise NotImplementedError
