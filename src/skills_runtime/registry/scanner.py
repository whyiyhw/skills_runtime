from pathlib import Path
from typing import TYPE_CHECKING

from skills_runtime.models.skill import SkillRecord

if TYPE_CHECKING:
    from skills_runtime.adapters.registry import AdapterRegistry
    from skills_runtime.registry.cache import SkillCache


def scan_skills(
    skills_root: Path,
    adapter_registry: "AdapterRegistry",
    cache: "SkillCache | None" = None,
) -> list[SkillRecord]:
    results: list[SkillRecord] = []

    if not skills_root.exists():
        return results

    for child in skills_root.iterdir():
        if not child.is_dir():
            continue

        skill_md = child / "SKILL.md"
        if not skill_md.exists():
            continue

        key = str(skill_md.resolve())
        mtime = skill_md.stat().st_mtime
        if cache is not None:
            cached = cache.get(key, mtime)
            if cached is not None:
                results.append(cached)
                continue

        adapter = adapter_registry.detect(child)
        if adapter is None:
            continue
        record = adapter.parse_record(child)
        if cache is not None:
            cache.put(key, mtime, record)
        results.append(record)

    return results
