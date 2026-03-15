"""Tests for RouteExplanation and RouteCandidate."""
import pytest
from pathlib import Path

from skills_runtime.models.execution import RouteCandidate, RouteExplanation
from skills_runtime.models.skill import SkillRecord
from skills_runtime.routing.retrieve import retrieve_skills
from skills_runtime.routing.router import SkillRouter


@pytest.fixture
def sample_skills(tmp_path):
    """Two minimal skill records."""
    def make_record(skill_id: str, name: str, description: str) -> SkillRecord:
        root = tmp_path / name
        root.mkdir()
        (root / "SKILL.md").write_text(f"# {name}")
        return SkillRecord(
            id=skill_id,
            name=name,
            description=description,
            root_dir=root,
            entrypoint=root / "SKILL.md",
        )
    return [
        make_record("id-a", "demo-skill", "Demo skill for testing. Use when user says demo."),
        make_record("id-b", "other", "Other skill. Use for other tasks."),
    ]


def test_retrieve_skills_returns_route_candidates(sample_skills):
    candidates = retrieve_skills("run demo", sample_skills, top_k=5)
    assert isinstance(candidates, list)
    for c in candidates:
        assert isinstance(c, RouteCandidate)
        assert c.skill_name
        assert c.skill_id
        assert isinstance(c.score, int)
        assert isinstance(c.matched_tokens, list)


def test_retrieve_skills_scores_and_matched_tokens(sample_skills):
    candidates = retrieve_skills("demo skill", sample_skills, top_k=5)
    assert len(candidates) >= 1
    top = candidates[0]
    assert top.skill_name == "demo-skill"
    assert top.score >= 1
    assert "demo" in top.matched_tokens or "demo-skill" in top.matched_tokens or "skill" in top.matched_tokens


def test_retrieve_skills_no_match_returns_empty(sample_skills):
    candidates = retrieve_skills("xyznonexistent123", sample_skills, top_k=5)
    assert candidates == []


def test_router_returns_explanation(sample_skills):
    router = SkillRouter()
    selected, explanation = router.route("run demo", sample_skills)
    assert selected is not None
    assert explanation.query == "run demo"
    assert explanation.reason == "top_score"
    assert explanation.selected == selected.id
    assert len(explanation.candidates) >= 1


def test_router_no_match_explanation(sample_skills):
    router = SkillRouter()
    selected, explanation = router.route("xyznonexistent", sample_skills)
    assert selected is None
    assert explanation.reason == "no_match"
    assert explanation.selected is None
    assert explanation.candidates == []


def test_retrieve_skills_chinese_ppt_matches_ppt_skill(tmp_path):
    """Query like '生成一个产品发布 PPT，5 页' should match skill whose description contains 'ppt'."""
    root = tmp_path / "ppt-generation"
    root.mkdir()
    (root / "SKILL.md").write_text("# ppt")
    record = SkillRecord(
        id="ppt-1",
        name="ppt-generation",
        description="Use when user requests to generate presentations (PPT/PPTX).",
        root_dir=root,
        entrypoint=root / "SKILL.md",
    )
    candidates = retrieve_skills("生成一个产品发布 PPT，5 页", [record], top_k=5)
    assert len(candidates) >= 1
    assert candidates[0].skill_id == "ppt-1"
    assert candidates[0].score > 0
