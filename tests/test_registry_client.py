"""Tests for RegistryClient and HttpRegistryClient."""
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from skills_runtime.installer.registry_client import RegistryEntry
from skills_runtime.installer.http_registry import HttpRegistryClient


def test_registry_entry():
    e = RegistryEntry(name="a", version="1.0", description="d", install_url="https://x/a.zip")
    assert e.name == "a"
    assert e.install_url == "https://x/a.zip"


def test_http_registry_parse_one():
    client = HttpRegistryClient("http://localhost")
    out = client._parse_one({"name": "x", "install_url": "https://u", "version": "2.0", "description": "d"})
    assert out is not None
    assert out.name == "x"
    assert out.version == "2.0"
    assert out.install_url == "https://u"


def test_http_registry_parse_one_missing_name():
    client = HttpRegistryClient("http://localhost")
    assert client._parse_one({"install_url": "https://u"}) is None
    assert client._parse_one({"name": "x"}) is None


def test_http_registry_list_skills_empty(monkeypatch):
    client = HttpRegistryClient("http://localhost")
    def fake_open(req, timeout=30):
        return __import__("io").BytesIO(b"[]")
    with patch("skills_runtime.installer.http_registry.urlopen", fake_open):
        out = client.list_skills()
    assert out == []


def test_http_registry_list_skills_returns_entries(monkeypatch):
    client = HttpRegistryClient("http://localhost")
    data = [{"name": "s1", "install_url": "https://u1", "version": "1.0", "description": "d1"}]
    def fake_open(req, timeout=30):
        return __import__("io").BytesIO(json.dumps(data).encode())
    with patch("skills_runtime.installer.http_registry.urlopen", fake_open):
        out = client.list_skills()
    assert len(out) == 1
    assert out[0].name == "s1"


def test_http_registry_search():
    client = HttpRegistryClient("http://localhost")
    client.list_skills = lambda: [
        RegistryEntry("aa", "1", "desc aa", "u1"),
        RegistryEntry("bb", "1", "desc bb", "u2"),
    ]
    out = client.search("aa")
    assert len(out) == 1
    assert out[0].name == "aa"
