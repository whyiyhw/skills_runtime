from pathlib import Path


def resolve_skill_path(skill_root: Path, rel_path: str) -> Path:
    skill_root = skill_root.resolve()
    resolved = (skill_root / rel_path).resolve()

    if resolved != skill_root and skill_root not in resolved.parents:
        raise ValueError(f"Path escapes skill root: {rel_path}")

    return resolved
