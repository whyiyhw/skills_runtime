"""Install a skill from a git repository."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from skills_runtime.exceptions import InstallError


def _is_git_url(source: str) -> bool:
    s = source.strip().lower()
    return (
        s.startswith("git://")
        or s.startswith("git@")
        or s.endswith(".git")
        or "github.com" in s
        or "gitlab.com" in s
    )


class GitInstaller:
    """Install skill via git clone --depth 1 into target_dir; validates SKILL.md.
    If subpath is given, clones to a temp dir and copies the subpath into target_dir.
    """

    def install(self, source: str, target_dir: Path, *, subpath: str | None = None) -> Path:
        target_dir = Path(target_dir).resolve()
        if target_dir.exists():
            raise InstallError(f"Target already exists: {target_dir}")
        target_dir.parent.mkdir(parents=True, exist_ok=True)
        source = source.strip()

        if subpath:
            return self._install_subpath(source, target_dir, subpath)

        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", source, str(target_dir)],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.CalledProcessError as e:
            raise InstallError(f"Git clone failed: {e.stderr or e}") from e
        except FileNotFoundError as e:
            raise InstallError("Git is not installed or not on PATH") from e
        except subprocess.TimeoutExpired as e:
            raise InstallError("Git clone timed out") from e
        if not (target_dir / "SKILL.md").exists():
            raise InstallError("Cloned repository does not contain SKILL.md")
        return target_dir

    def _install_subpath(self, source: str, target_dir: Path, subpath: str) -> Path:
        subpath_clean = Path(subpath).as_posix().strip("/")
        if not subpath_clean:
            raise InstallError("subpath must be a non-empty path within the repo")
        with tempfile.TemporaryDirectory(prefix="skills_runtime_git_") as tmp:
            clone_dir = Path(tmp) / "repo"
            try:
                subprocess.run(
                    ["git", "clone", "--depth", "1", source, str(clone_dir)],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
            except subprocess.CalledProcessError as e:
                raise InstallError(f"Git clone failed: {e.stderr or e}") from e
            except FileNotFoundError as e:
                raise InstallError("Git is not installed or not on PATH") from e
            except subprocess.TimeoutExpired as e:
                raise InstallError("Git clone timed out") from e
            src = clone_dir / subpath_clean
            if not src.exists():
                raise InstallError(f"Subpath not found in repo: {subpath_clean}")
            if not (src / "SKILL.md").exists():
                raise InstallError(f"Subpath does not contain SKILL.md: {subpath_clean}")
            shutil.copytree(src, target_dir)
        return target_dir
