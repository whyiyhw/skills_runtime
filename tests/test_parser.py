import pytest
from pathlib import Path

from skills_runtime.registry.parser import parse_skill_markdown


def test_parse_no_frontmatter(tmp_path):
    """Without frontmatter, returns None and full content as body."""
    md = tmp_path / "skill.md"
    md.write_text("Just body\nhere.", encoding="utf-8")
    frontmatter, body = parse_skill_markdown(md)
    assert frontmatter is None
    assert body == "Just body\nhere."


def test_parse_with_frontmatter(tmp_path):
    """With valid YAML frontmatter, returns dict and body."""
    md = tmp_path / "skill.md"
    content = """---
name: my-skill
description: A test skill
---
# Title
Body text.
"""
    md.write_text(content, encoding="utf-8")
    frontmatter, body = parse_skill_markdown(md)
    assert frontmatter == {"name": "my-skill", "description": "A test skill"}
    assert body.strip() == "# Title\nBody text."


def test_parse_invalid_yaml_frontmatter(tmp_path):
    """Invalid YAML in frontmatter yields frontmatter=None, body still parsed."""
    md = tmp_path / "skill.md"
    content = """---
name: [unclosed
---
Body.
"""
    md.write_text(content, encoding="utf-8")
    frontmatter, body = parse_skill_markdown(md)
    assert frontmatter is None
    assert "Body." in body
