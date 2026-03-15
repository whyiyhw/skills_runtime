"""Adapter registry: select which bundle adapter handles a skill directory."""

from pathlib import Path

from skills_runtime.adapters.base import SkillBundleAdapter
from skills_runtime.adapters.default import DefaultSkillAdapter


class AdapterRegistry:
    """Registry of SkillBundleAdapters; returns first adapter that detects a skill."""

    def __init__(self, adapters: list[SkillBundleAdapter] | None = None):
        if adapters is not None:
            self._adapters = list(adapters)
        else:
            self._adapters = [DefaultSkillAdapter()]

    def register(self, adapter: SkillBundleAdapter) -> None:
        """Add an adapter to the front of the list (higher priority)."""
        self._adapters.insert(0, adapter)

    def detect(self, skill_root: Path) -> SkillBundleAdapter | None:
        """Return the first registered adapter that detects this directory as a skill."""
        for adapter in self._adapters:
            if adapter.detect(skill_root):
                return adapter
        return None
