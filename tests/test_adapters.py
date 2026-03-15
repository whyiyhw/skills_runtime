"""Tests for DefaultSkillAdapter and AdapterRegistry."""
import pytest
from pathlib import Path

from skills_runtime.adapters.default import DefaultSkillAdapter
from skills_runtime.adapters.registry import AdapterRegistry
from skills_runtime.models.skill import LoadedSkill, SkillRecord


@pytest.fixture
def skill_dir(tmp_path):
    """Minimal skill directory with SKILL.md and references/scripts."""
    (tmp_path / "references").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "SKILL.md").write_text(
        "---\nname: test-skill\ndescription: Test skill for DefaultSkillAdapter.\n---\n\nBody here."
    )
    (tmp_path / "references" / "tpl.md").write_text("ref content")
    (tmp_path / "scripts" / "run.py").write_text("print(1)")
    return tmp_path


def test_default_adapter_detect(skill_dir):
    adapter = DefaultSkillAdapter()
    assert adapter.detect(skill_dir) is True


def test_default_adapter_detect_no_skill_md(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    adapter = DefaultSkillAdapter()
    assert adapter.detect(tmp_path) is False


def test_default_adapter_parse_record(skill_dir):
    adapter = DefaultSkillAdapter()
    record = adapter.parse_record(skill_dir)
    assert isinstance(record, SkillRecord)
    assert record.name == "test-skill"
    assert record.description == "Test skill for DefaultSkillAdapter."
    assert record.entrypoint == skill_dir / "SKILL.md"
    assert record.root_dir == skill_dir
    assert record.frontmatter is not None


def test_default_adapter_load_skill(skill_dir):
    adapter = DefaultSkillAdapter()
    record = adapter.parse_record(skill_dir)
    loaded = adapter.load_skill(record)
    assert isinstance(loaded, LoadedSkill)
    assert loaded.record is record
    assert "Body here." in loaded.instructions
    assert "references/tpl.md" in loaded.resolved_resources
    assert "scripts/run.py" in loaded.resolved_resources


def test_default_adapter_list_resources(skill_dir):
    adapter = DefaultSkillAdapter()
    resources = adapter.list_resources(skill_dir)
    rels = [r.rel_path for r in resources]
    assert "references/tpl.md" in rels
    assert "scripts/run.py" in rels
    for r in resources:
        assert r.abs_path.exists()
        assert r.kind in ("reference", "script", "asset")


def test_adapter_registry_detect(skill_dir):
    registry = AdapterRegistry()
    adapter = registry.detect(skill_dir)
    assert adapter is not None
    assert adapter.ecosystem_name == "skills_runtime"


def test_adapter_registry_no_match(tmp_path):
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "README.txt").write_text("not a skill")
    registry = AdapterRegistry()
    assert registry.detect(tmp_path / "other") is None


def test_adapter_registry_custom_adapters(skill_dir):
    custom = DefaultSkillAdapter()
    registry = AdapterRegistry(adapters=[custom])
    adapter = registry.detect(skill_dir)
    assert adapter is custom


def test_adapter_registry_register(skill_dir):
    registry = AdapterRegistry(adapters=[])
    assert registry.detect(skill_dir) is None
    registry.register(DefaultSkillAdapter())
    assert registry.detect(skill_dir) is not None
