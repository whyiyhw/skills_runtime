import pytest
from pathlib import Path

from skills_runtime.runtime.resolver import resolve_skill_path


def test_resolve_within_skill_root(tmp_path):
    """Valid relative path under skill root resolves."""
    ref = tmp_path / "refs" / "a.md"
    ref.parent.mkdir(parents=True)
    ref.write_text("x")
    resolved = resolve_skill_path(tmp_path, "refs/a.md")
    assert resolved == ref.resolve()
    assert resolved.read_text() == "x"


def test_resolve_dot_returns_skill_root(tmp_path):
    """rel_path '.' returns skill root."""
    resolved = resolve_skill_path(tmp_path, ".")
    assert resolved == tmp_path.resolve()


def test_resolve_escape_raises(tmp_path):
    """Path escaping skill root raises ValueError."""
    with pytest.raises(ValueError, match="escapes skill root"):
        resolve_skill_path(tmp_path, "../other")


def test_resolve_absolute_escape_raises(tmp_path):
    """Absolute path outside skill root raises ValueError."""
    # Use a sibling directory so resolved path is outside tmp_path
    other = tmp_path.parent / "other_outside"
    other.mkdir(exist_ok=True)
    try:
        with pytest.raises(ValueError, match="escapes skill root"):
            resolve_skill_path(tmp_path, str(other.resolve()))
    finally:
        other.rmdir()
