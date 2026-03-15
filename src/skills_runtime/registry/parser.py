import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

if TYPE_CHECKING:
    from skills_runtime.registry.cache import SkillCache


def parse_skill_markdown(
    path: Path, cache: "SkillCache | None" = None
) -> tuple[dict[str, Any] | None, str]:
    path = path.resolve()
    mtime = path.stat().st_mtime
    key = str(path)
    if cache is not None:
        cached = cache.get(key, mtime)
        if cached is not None:
            return cached

    content = path.read_text(encoding="utf-8")

    match = re.match(r"^---\n(.*?)\n---\n(.*)$", content, re.DOTALL)
    if not match:
        result = None, content
    else:
        frontmatter_raw = match.group(1)
        body = match.group(2)
        try:
            frontmatter = yaml.safe_load(frontmatter_raw) or {}
        except Exception:
            frontmatter = None
        result = frontmatter, body

    if cache is not None:
        cache.put(key, mtime, result)
    return result
