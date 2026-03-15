"""Client interface for remote skill registries."""

from dataclasses import dataclass


@dataclass
class RegistryEntry:
    """A skill entry from a registry."""

    name: str
    version: str
    description: str
    install_url: str  # zip or git URL


class RegistryClient:
    """Base for remote skill registries."""

    def list_skills(self) -> list[RegistryEntry]:
        """List all skills in the registry."""
        raise NotImplementedError

    def search(self, query: str) -> list[RegistryEntry]:
        """Search skills by query."""
        raise NotImplementedError

    def get(self, name: str, version: str | None = None) -> RegistryEntry | None:
        """Get a single skill by name and optional version."""
        raise NotImplementedError
