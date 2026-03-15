"""Tests for HostAdapter and CodexHostAdapter."""
import pytest

from skills_runtime.adapters.codex_host import CodexHostAdapter


def test_codex_host_context():
    adapter = CodexHostAdapter()
    ctx = adapter.get_runtime_context()
    assert ctx["host"] == "codex"
    assert ctx["mode"] == "code-workspace"


def test_codex_host_allowed_tools():
    adapter = CodexHostAdapter()
    tools = adapter.get_allowed_tools()
    assert "shell" in tools
    assert "file_read" in tools
    assert "file_write" in tools


def test_codex_host_workspace_root():
    adapter = CodexHostAdapter()
    root = adapter.get_workspace_root()
    assert isinstance(root, str)
    assert len(root) > 0


def test_codex_host_name():
    adapter = CodexHostAdapter()
    assert adapter.host_name == "codex"
