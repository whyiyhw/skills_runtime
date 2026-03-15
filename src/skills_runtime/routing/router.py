from skills_runtime.models.execution import RouteExplanation, RouteCandidate
from skills_runtime.models.skill import SkillRecord
from skills_runtime.routing.retrieve import retrieve_skills


class SkillRouter:
    def route(
        self, user_input: str, skills: list[SkillRecord]
    ) -> tuple[SkillRecord | None, RouteExplanation]:
        candidates = retrieve_skills(user_input, skills, top_k=5)
        if not candidates:
            explanation = RouteExplanation(
                query=user_input,
                candidates=[],
                selected=None,
                reason="no_match",
            )
            return None, explanation
        selected_candidate = candidates[0]
        selected_record = next(
            (s for s in skills if s.id == selected_candidate.skill_id), None
        )
        explanation = RouteExplanation(
            query=user_input,
            candidates=candidates,
            selected=selected_candidate.skill_id,
            reason="top_score",
        )
        return selected_record, explanation
