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
    claimed_skills: List[Dict[str, Any]] = None,  # type: ignore[assignment]
) -> List[Dict[str, Any]]:
    """Computes career role recommendations using deterministic backend skill-overlap logic.
    IMPORTANT: ONLY Assessment-validated (Verified) skills contribute to role readiness / progress bars.
    Claimed and unverified skills contribute 0% and are surfaced separately in claimed_unverified_skills.
    """
    verified_map = {
        s["skill_name"].lower(): s
        for s in student_skills
        if s.get("validation_status") in ("Assessment-validated", "Verified")
    }
    claimed_map = {
        c["skill_name"].lower(): c
        for c in (claimed_skills or [])
        if c.get("verification_status") != "Verified"
    }
    # Also treat any legacy unverified row in student_skills as unverified claim (never contributes weight)
    for s in student_skills:
        low_name = s["skill_name"].lower()
        if low_name not in verified_map and low_name not in claimed_map:
            claimed_map[low_name] = {
                "skill_name": s["skill_name"],
                "stated_proficiency": s.get("proficiency", "Beginner"),
                "verification_status": "Not Verified",
                "latest_score": s.get("validated_score"),
            }

    interests = [i.lower() for i in (student.get("interests") or [])]

    recommendations = []
    for role in roles:
        reqs = role_skills_by_role.get(role["id"], [])
        total_weight = sum(r.get("weight", 1) for r in reqs) or 1
        earned_weight = 0.0

        matching_skills = []
        missing_skills = []
        underdeveloped_skills = []
        claimed_unverified_skills = []

        for req in reqs:
            sk_name = req["skill_name"]
            req_level = req["required_level"]
            weight = req.get("weight", 1)
            ver_sk = verified_map.get(sk_name.lower())

            if not ver_sk:
                clm_sk = claimed_map.get(sk_name.lower())
                if clm_sk:
                    claimed_unverified_skills.append(
                        {
                            "skill_name": sk_name,
                            "required_level": req_level,
                            "stated_proficiency": clm_sk.get("stated_proficiency", "Beginner"),
                            "verification_status": clm_sk.get("verification_status", "Claimed"),
                            "latest_score": clm_sk.get("latest_score"),
                        }
                    )
                else:
                    missing_skills.append({"skill_name": sk_name, "required_level": req_level})
                # Unverified/claimed skills contribute ZERO to progress calculation
                continue

            st_rank = LEVEL_RANK.get(ver_sk.get("proficiency", "Beginner"), 1)
            req_rank = LEVEL_RANK.get(req_level, 2)

            if st_rank >= req_rank:
                earned_weight += weight * 1.0
                matching_skills.append(
                    {
                        "skill_name": sk_name,
                        "proficiency": ver_sk.get("proficiency", "Beginner"),
                        "validation_status": ver_sk.get("validation_status", "Assessment-validated"),
                        "validated_score": ver_sk.get("validated_score"),
                    }
                )
            else:
                # Verified at Beginner when Intermediate/Advanced required: partial verified credit
                earned_weight += weight * 0.65
                underdeveloped_skills.append(
                    {
                        "skill_name": sk_name,
                        "current_level": ver_sk.get("proficiency", "Beginner"),
                        "required_level": req_level,
                        "validation_status": ver_sk.get("validation_status", "Assessment-validated"),
                        "validated_score": ver_sk.get("validated_score"),
                    }
                )

        overlap_score = round(min(100.0, (earned_weight / total_weight) * 100.0), 1)
        interest_match = any(word in role["title"].lower() for intr in interests for word in intr.split())

        why_parts = []
        if matching_skills or underdeveloped_skills:
            ver_names = [m["skill_name"] for m in matching_skills] + [u["skill_name"] for u in underdeveloped_skills]
            why_parts.append(f"Backed by verified skill(s): {', '.join(ver_names[:3])}.")
        elif claimed_unverified_skills:
            c_names = ", ".join(c["skill_name"] for c in claimed_unverified_skills[:3])
            why_parts.append(f"You claimed {c_names} — pass the 15-question verification test (>=75%) to unlock role progress.")
        else:
            why_parts.append("Structured career path ready to start once you verify core skills.")
        if interest_match:
            why_parts.append("Matches your stated career interests.")
        if completed_projects_count > 0:
            why_parts.append(f"Supported by {completed_projects_count} recorded project(s).")
        if missing_skills:
            gap_names = ", ".join(m["skill_name"] for m in missing_skills[:2])
            why_parts.append(f"Missing required skills: {gap_names}.")

        why_suitable = " ".join(why_parts)
        explanation_mode = "deterministic"

        if ai_service.is_live and role["title"].lower() in [r["title"].lower() for r in roles[:4]]:
            prompt = (
                f"Explain in 2 concise sentences why '{role['title']}' may be a suitable learning target for "
                f"{student.get('education_level')} student ({student.get('course_branch')}) with "
                f"verified skills {[m['skill_name'] for m in matching_skills]}, claimed-unverified skills {[c['skill_name'] for c in claimed_unverified_skills]}, "
                f"missing skills {[m['skill_name'] for m in missing_skills]}, and readiness {overlap_score}% (not hiring probability). Return JSON {{\"why_suitable\": \"...\"}}."
            )
            ai_res, mode = ai_service.chat_json(
                "You explain career role readiness honestly based only on verified skills.",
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
                "verified_skills": matching_skills + underdeveloped_skills,
                "claimed_unverified_skills": claimed_unverified_skills,
                "missing_skills": missing_skills,
                "underdeveloped_skills": underdeveloped_skills,
                "skill_overlap_score": overlap_score,
                "score_disclaimer": "Readiness percentage reflects strictly assessment-verified skill overlap (>=75% test pass), not hiring probability.",
                "why_suitable": why_suitable,
                "explanation_mode": explanation_mode,
            }
        )

    recommendations.sort(key=lambda item: item["skill_overlap_score"], reverse=True)
    return recommendations
