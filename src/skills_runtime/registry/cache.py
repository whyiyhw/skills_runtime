"""Lightweight mtime-based cache for scan and parse results."""

from dataclasses import dataclass
from typing import Any


@dataclass
class _CacheEntry:
    mtime: float
    data: Any


class SkillCache:
    """In-memory cache keyed by path string; validity by mtime."""

    def __init__(self) -> None:
        self._entries: dict[str, _CacheEntry] = {}

    def get(self, key: str, current_mtime: float) -> Any | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        if entry.mtime < current_mtime:
            del self._entries[key]
            return None
        return entry.data

    def put(self, key: str, mtime: float, data: Any) -> None:
        self._entries[key] = _CacheEntry(mtime=mtime, data=data)

    def invalidate(self, key: str | None = None) -> None:
        if key is None:
            self._entries.clear()
        elif key in self._entries:
            del self._entries[key]
