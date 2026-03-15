import re

from skills_runtime.models.execution import RouteCandidate
from skills_runtime.models.skill import SkillRecord


def _tokenize_query(query: str) -> list[str]:
    """Split query into tokens; split on whitespace and punctuation so 'ppt，5' -> ['ppt', '5']."""
    lower = query.lower().strip()
    tokens = []
    for part in lower.split():
        # Split on punctuation/space so "ppt，5" -> ["ppt", "5"], "demo." -> ["demo"]
        for sub in re.split(r"[\s\W]+", part):
            if sub:
                tokens.append(sub)
    return tokens


def retrieve_skills(
    query: str, skills: list[SkillRecord], top_k: int = 5
) -> list[RouteCandidate]:
    query_lower = query.lower()
    query_tokens = _tokenize_query(query)
    scored: list[tuple[int, list[str], SkillRecord]] = []

    for skill in skills:
        score = 0
        matched: list[str] = []

        if skill.name and skill.name.lower() in query_lower:
            score += 3
            matched.append(skill.name.lower())

        if skill.description:
            desc_lower = skill.description.lower()
            for token in query_tokens:
                if token and token in desc_lower:
                    score += 1
                    if token not in matched:
                        matched.append(token)

        scored.append((score, matched, skill))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        RouteCandidate(
            skill_name=skill.name,
            skill_id=skill.id,
            score=score,
            matched_tokens=matched,
        )
        for score, matched, skill in scored[:top_k]
        if score > 0
    ]
