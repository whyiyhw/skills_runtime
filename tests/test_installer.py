"""Tests for zip/git installer and install_skill."""
import zipfile
from pathlib import Path

import pytest

from skills_runtime.exceptions import InstallError
from skills_runtime.installer import install_skill
from skills_runtime.installer.zip_installer import ZipInstaller


def test_zip_installer_from_path(tmp_path):
    """Install from a local zip that contains SKILL.md at root."""
    zip_path = tmp_path / "skill.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("SKILL.md", "---\nname: zipped\n---\nBody")
        zf.writestr("references/readme.md", "ref")
    target = tmp_path / "installed"
    root = ZipInstaller().install(str(zip_path), target)
    assert (root / "SKILL.md").exists()
    assert root == target
    assert "zipped" in (root / "SKILL.md").read_text()


def test_zip_installer_single_subdir(tmp_path):
    """Zip with one top-level dir containing SKILL.md is flattened into target."""
    zip_path = tmp_path / "skill.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("demo-skill/SKILL.md", "---\nname: demo\n---\nX")
        zf.writestr("demo-skill/scripts/hello.py", "print(1)")
    target = tmp_path / "installed"
    root = ZipInstaller().install(str(zip_path), target)
    assert (root / "SKILL.md").exists()
    assert (root / "scripts" / "hello.py").exists()
    assert root == target


def test_zip_installer_no_skill_md_raises(tmp_path):
    """Zip without SKILL.md raises InstallError."""
    zip_path = tmp_path / "bad.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("README.txt", "not a skill")
    with pytest.raises(InstallError, match="SKILL.md"):
        ZipInstaller().install(str(zip_path), tmp_path / "out")


def test_install_skill_zip_path(tmp_path):
    """install_skill with .zip path uses ZipInstaller."""
    zip_path = tmp_path / "s.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("SKILL.md", "---\nname: x\n---\n")
    out = install_skill(str(zip_path), tmp_path)
    assert (out / "SKILL.md").exists()


def test_install_skill_with_name(tmp_path):
    """install_skill with name creates target_dir/name."""
    zip_path = tmp_path / "s.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("SKILL.md", "---\nname: x\n---\n")
    out = install_skill(str(zip_path), tmp_path, name="my-skill")
    assert out == tmp_path / "my-skill"
    assert (out / "SKILL.md").exists()


def test_install_skill_unknown_source_raises(tmp_path):
    """Unknown source type raises InstallError."""
    with pytest.raises(InstallError, match="Unknown source"):
        install_skill("/tmp/foo.bar", tmp_path)
