"""Install a skill from a local zip file or zip URL."""

import shutil
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

from skills_runtime.exceptions import InstallError


def _is_url(source: str) -> bool:
    s = source.strip().lower()
    return s.startswith("http://") or s.startswith("https://")


class ZipInstaller:
    """Install skill from a zip path or URL; extracts to target_dir and validates SKILL.md."""

    def install(self, source: str, target_dir: Path) -> Path:
        target_dir = Path(target_dir).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)

        if _is_url(source):
            zip_path = target_dir / "_tmp_install.zip"
            try:
                urlretrieve(source, zip_path)
            except Exception as e:
                raise InstallError(f"Failed to download zip: {e}") from e
            try:
                return self._extract_and_validate(zip_path, target_dir)
            finally:
                if zip_path.exists():
                    zip_path.unlink(missing_ok=True)
        else:
            zip_path = Path(source).resolve()
            if not zip_path.exists():
                raise InstallError(f"Zip file not found: {zip_path}")
            return self._extract_and_validate(zip_path, target_dir)

    def _extract_and_validate(self, zip_path: Path, target_dir: Path) -> Path:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            if not names:
                raise InstallError("Zip file is empty")
            has_skill_md = any("SKILL.md" in n for n in names)
            if not has_skill_md:
                raise InstallError("Zip does not contain SKILL.md")
            zf.extractall(target_dir)
        if (target_dir / "SKILL.md").exists():
            return target_dir
        candidates = [p for p in target_dir.iterdir() if p.is_dir() and (p / "SKILL.md").exists()]
        if len(candidates) == 1:
            inner = candidates[0]
            for item in inner.iterdir():
                shutil.move(str(item), str(target_dir / item.name))
            inner.rmdir()
            return target_dir
        if len(candidates) > 1:
            raise InstallError("Zip contains multiple skill roots (multiple SKILL.md dirs)")
        raise InstallError("Zip does not contain SKILL.md at root or in a subdir")
