"""Skill installation from zip, git, or registry."""

from pathlib import Path

from skills_runtime.exceptions import InstallError
from skills_runtime.installer.base import SkillInstaller
from skills_runtime.installer.git_installer import GitInstaller
from skills_runtime.installer.registry_client import RegistryClient, RegistryEntry
from skills_runtime.installer.zip_installer import ZipInstaller


def install_skill(
    source: str,
    target_dir: Path,
    *,
    name: str | None = None,
    subpath: str | None = None,
) -> Path:
    """Install a skill from source (zip path/URL or git URL) into target_dir.
    For git sources, subpath can be a path within the repo (e.g. 'skills/public/ppt-generation').
    Returns skill root path."""
    target_dir = Path(target_dir)
    if name:
        target_dir = target_dir / name
    source_stripped = source.strip().lower()
    if source_stripped.endswith(".zip") or (
        source_stripped.startswith("http") and ".zip" in source_stripped
    ):
        return ZipInstaller().install(source, target_dir)
    if (
        source_stripped.startswith("git")
        or source_stripped.endswith(".git")
        or "github.com" in source_stripped
        or "gitlab.com" in source_stripped
    ):
        return GitInstaller().install(source, target_dir, subpath=subpath)
    raise InstallError(f"Unknown source type: {source[:50]}...")


__all__ = [
    "SkillInstaller",
    "ZipInstaller",
    "GitInstaller",
    "RegistryClient",
    "RegistryEntry",
    "install_skill",
]
