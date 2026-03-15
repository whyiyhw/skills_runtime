import pytest
from pathlib import Path


@pytest.fixture
def workspace_root():
    """Path to the example workspace."""
    return Path(__file__).resolve().parent.parent / "examples" / "workspace"


@pytest.fixture
def skills_root(workspace_root):
    """Path to workspace skills directory."""
    return workspace_root / "skills"
