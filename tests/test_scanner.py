import pytest
from pathlib import Path

from skills_runtime.adapters.registry import AdapterRegistry
from skills_runtime.registry.scanner import scan_skills
from skills_runtime.models.skill import SkillRecord


def _default_registry():
    return AdapterRegistry()


def test_scan_empty_dir(tmp_path):
    """Scanning empty skills root returns empty list."""
    assert scan_skills(tmp_path, _default_registry()) == []


def test_scan_ignores_dir_without_skill_md(tmp_path):
    """Directories without SKILL.md are skipped."""
    (tmp_path / "no-skill").mkdir()
    assert scan_skills(tmp_path, _default_registry()) == []


def test_scan_finds_demo_skill(skills_root):
    """Scanning example workspace yields at least one SkillRecord with SKILL.md."""
    results = scan_skills(skills_root, _default_registry())
    assert len(results) >= 1
    demo = next((r for r in results if r.name == "demo-skill" or "demo" in r.name.lower()), results[0])
    assert isinstance(demo, SkillRecord)
    assert demo.entrypoint.name == "SKILL.md"
    assert demo.root_dir.is_dir()
    assert demo.description is not None or demo.entrypoint.exists()


def test_scan_builds_skill_record(skills_root):
    """SkillRecord has id, name, root_dir, entrypoint, description."""
    results = scan_skills(skills_root, _default_registry())
    assert results
    r = results[0]
    assert r.id
    assert r.name
    assert r.root_dir.exists()
    assert r.entrypoint.exists()
    assert (r.root_dir / "SKILL.md").samefile(r.entrypoint)
