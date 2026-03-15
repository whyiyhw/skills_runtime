"""Tests for SkillCache."""
import pytest
from pathlib import Path

from skills_runtime.registry.cache import SkillCache
from skills_runtime.registry.parser import parse_skill_markdown


def test_cache_miss_returns_none():
    cache = SkillCache()
    assert cache.get("key1", 1.0) is None


def test_cache_put_and_get():
    cache = SkillCache()
    cache.put("key1", 100.0, {"a": 1})
    assert cache.get("key1", 100.0) == {"a": 1}
    assert cache.get("key1", 99.0) == {"a": 1}  # current mtime older, cache still valid
    assert cache.get("key1", 101.0) is None  # current mtime newer, entry invalidated
    assert cache.get("key1", 100.0) is None  # entry was removed, so miss


def test_cache_invalidate_key():
    cache = SkillCache()
    cache.put("k1", 1.0, "v1")
    cache.put("k2", 1.0, "v2")
    cache.invalidate("k1")
    assert cache.get("k1", 1.0) is None
    assert cache.get("k2", 1.0) == "v2"


def test_cache_invalidate_all():
    cache = SkillCache()
    cache.put("k1", 1.0, "v1")
    cache.invalidate()
    assert cache.get("k1", 1.0) is None


def test_parse_skill_markdown_uses_cache(tmp_path):
    md = tmp_path / "SKILL.md"
    md.write_text("---\nname: x\n---\n\nBody")
    cache = SkillCache()
    out1 = parse_skill_markdown(md, cache)
    out2 = parse_skill_markdown(md, cache)
    assert out1 == out2
    assert out1[0]["name"] == "x"
    assert out1[1].strip() == "Body"
