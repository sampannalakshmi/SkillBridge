from typing import Any, Dict, List
from pydantic import BaseModel

from app.services.ai_service import ai_service

LEVEL_RANK = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


class _RoleExplanationSchema(BaseModel):
    why_suitable: str


def compute_role_recommendations(
    student: Dict[str, Any],
    student_skills: List[Dict[str, Any]],
    roles: List[Dict[str, Any]],
    role_skills_by_role: Dict[str, List[Dict[str, Any]]],
    completed_projects_count: int = 0,
) -> List[Dict[str, Any]]:
    """Computes career role recommendations using deterministic backend skill-overlap logic.
    Overlap score strictly reflects curated skill requirements overlap (NOT hiring probability).
    """
    skill_map = {s["skill_name"].lower(): s for s in student_skills}
    interests = [i.lower() for i in (student.get("interests") or [])]

    recommendations = []
    for role in roles:
        reqs = role_skills_by_role.get(role["id"], [])
        total_weight = sum(r.get("weight", 1) for r in reqs) or 1
        earned_weight = 0.0

        matching_skills = []
        missing_skills = []
        underdeveloped_skills = []

        for req in reqs:
            sk_name = req["skill_name"]
            req_level = req["required_level"]
            weight = req.get("weight", 1)
            st_sk = skill_map.get(sk_name.lower())

            if not st_sk:
                missing_skills.append({"skill_name": sk_name, "required_level": req_level})
                continue

            st_rank = LEVEL_RANK.get(st_sk.get("proficiency", "Beginner"), 1)
            req_rank = LEVEL_RANK.get(req_level, 2)
            is_validated = st_sk.get("validation_status") == "Assessment-validated"
            validation_multiplier = 1.0 if is_validated else 0.75

            if st_rank >= req_rank:
                earned_weight += weight * validation_multiplier
                matching_skills.append(
                    {
                        "skill_name": sk_name,
                        "proficiency": st_sk.get("proficiency", "Beginner"),
                        "validation_status": st_sk.get("validation_status", "Self-reported"),
                    }
                )
            else:
                earned_weight += weight * 0.45 * validation_multiplier
                underdeveloped_skills.append(
                    {
                        "skill_name": sk_name,
                        "current_level": st_sk.get("proficiency", "Beginner"),
                        "required_level": req_level,
                        "validation_status": st_sk.get("validation_status", "Self-reported"),
                    }
                )

        overlap_score = round(min(100.0, (earned_weight / total_weight) * 100.0), 1)
        interest_match = any(word in role["title"].lower() for intr in interests for word in intr.split())

        why_parts = []
        if matching_skills:
            names = ", ".join(m["skill_name"] for m in matching_skills[:3])
            why_parts.append(f"You already show alignment in {names}.")
        else:
            why_parts.append("This role gives you a structured path starting from fundamentals.")
        if interest_match:
            why_parts.append("Matches your stated career interests.")
        if completed_projects_count > 0:
            why_parts.append(f"Supported by {completed_projects_count} recorded project(s).")
        if missing_skills:
            gap_names = ", ".join(m["skill_name"] for m in missing_skills[:2])
            why_parts.append(f"Primary next skills to build: {gap_names}.")

        why_suitable = " ".join(why_parts)
        explanation_mode = "deterministic"

        # Optional AI enrichment only for explanation text (requirements & score remain strictly deterministic)
        if ai_service.is_live and role["title"].lower() in [r["title"].lower() for r in roles[:4]]:
            prompt = (
                f"Explain in 2 concise sentences why '{role['title']}' may be a suitable learning target for "
                f"{student.get('education_level')} student ({student.get('course_branch')}) with "
                f"matching skills {[m['skill_name'] for m in matching_skills]}, missing skills {[m['skill_name'] for m in missing_skills]}, "
                f"and skill overlap {overlap_score}% (note: overlap is not hiring probability). Return JSON {{\"why_suitable\": \"...\"}}."
            )
            ai_res, mode = ai_service.chat_json(
                "You explain career role skill overlap honestly and concisely.",
                [{"role": "user", "content": prompt}],
                _RoleExplanationSchema,
                temperature=0.3,
            )
            if ai_res is not None and mode == "live":
                why_suitable = ai_res.why_suitable
                explanation_mode = "live_ai"

        recommendations.append(
            {
                "role_id": role["id"],
                "title": role["title"],
                "description": role["description"],
                "experience_level": role["experience_level"],
                "avg_learning_weeks": role["avg_learning_weeks"],
                "required_skills": [
                    {"skill_name": r["skill_name"], "required_level": r["required_level"], "is_core": bool(r.get("is_core", True))}
                    for r in reqs
                ],
                "matching_skills": matching_skills,
                "missing_skills": missing_skills,
                "underdeveloped_skills": underdeveloped_skills,
                "skill_overlap_score": overlap_score,
                "score_disclaimer": "Skill-overlap score reflects alignment with curated role skills, not hiring probability.",
                "why_suitable": why_suitable,
                "explanation_mode": explanation_mode,
            }
        )

    recommendations.sort(key=lambda item: item["skill_overlap_score"], reverse=True)
    return recommendations
