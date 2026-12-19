"""Personalized AI Career-Connected Job Matching Service.
Connects student's skill profile (preserving evidence status), validated assessments,
recommended career roles, and selected career role to rank & explain job vacancies.
Never treats self-reported skills as assessment-validated.
Never presents relevance scores as hiring probability.
"""

from typing import Any, Dict, List, Optional

from app.services.recommendation_service import compute_role_recommendations

EVIDENCE_WEIGHTS = {
    "Assessment-validated": 1.0,
    "Project-supported": 0.85,
    "Student-confirmed": 0.70,
    "Self-reported": 0.55,
}


def match_opportunities_to_student(
    student: Dict[str, Any],
    student_skills: List[Dict[str, Any]],
    assessment_results: List[Dict[str, Any]],
    roles: List[Dict[str, Any]],
    role_skills_by_role: Dict[str, List[Dict[str, Any]]],
    completed_projects_count: int,
    opportunities: List[Dict[str, Any]],
    claimed_skills: List[Dict[str, Any]] = None,  # type: ignore[assignment]
) -> Dict[str, Any]:
    recommendations = compute_role_recommendations(
        student,
        student_skills,
        roles,
        role_skills_by_role,
        completed_projects_count=completed_projects_count,
        claimed_skills=claimed_skills,
    )

    selected_role_id = student.get("selected_role_id")
    selected_role_obj = next((r for r in roles if r["id"] == selected_role_id), None)
    selected_role_title = selected_role_obj["title"] if selected_role_obj else None

    top_recommended_titles = [r["title"] for r in recommendations[:3]]
    if selected_role_title and selected_role_title not in top_recommended_titles:
        target_roles = [selected_role_title, *top_recommended_titles[:2]]
    else:
        target_roles = top_recommended_titles

    skill_lookup = {s["skill_name"].lower(): s for s in student_skills}
    for c in (claimed_skills or []):
        low_c = c["skill_name"].lower()
        if low_c not in skill_lookup:
            skill_lookup[low_c] = {
                "skill_name": c["skill_name"],
                "validation_status": "Self-reported" if c.get("verification_status") != "Verified" else "Assessment-validated",
            }
    validated_skills_set = {
        s["skill_name"].lower()
        for s in student_skills
        if s.get("validation_status") == "Assessment-validated"
    }
    for ar in assessment_results:
        if float(ar.get("percentage", 0)) >= 60.0:
            validated_skills_set.add(ar["skill_name"].lower())

    needs_discovery = len(skill_lookup) == 0
    needs_role_selection = selected_role_title is None
    onboarding_guidance: Optional[str] = None
    if needs_discovery and needs_role_selection:
        onboarding_guidance = (
            "You haven't completed AI Skill Discovery or selected a target career role yet. "
            "You can still browse all vacancies below, or complete Discovery & Career Role selection for personalized matching."
        )
    elif needs_discovery:
        onboarding_guidance = "Complete AI Skill Discovery or add skills to unlock skill-by-skill matching on each vacancy."
    elif needs_role_selection:
        onboarding_guidance = (
            f"Select a preferred career role (such as {top_recommended_titles[0] if top_recommended_titles else 'Python Developer'}) "
            "to prioritize matching vacancies first."
        )

    enriched = []
    for opp in opportunities:
        req_skills = opp.get("required_skills") or []
        role_cat = opp.get("role_category", "")
        title_desc = f"{opp.get('title', '')} {opp.get('description', '')}".lower()

        matching_validated: List[str] = []
        matching_unvalidated: List[Dict[str, str]] = []
        missing_skills: List[str] = []
        earned_skill_weight = 0.0

        for sk in req_skills:
            sk_low = sk.lower()
            st_sk = skill_lookup.get(sk_low)
            if not st_sk:
                missing_skills.append(sk)
                continue

            status = st_sk.get("validation_status", "Self-reported")
            if sk_low in validated_skills_set:
                status = "Assessment-validated"
                matching_validated.append(sk)
            else:
                matching_unvalidated.append({"skill_name": sk, "status": status})

            earned_skill_weight += EVIDENCE_WEIGHTS.get(status, 0.55)

        skill_score = (earned_skill_weight / len(req_skills)) * 65.0 if req_skills else 25.0

        matches_selected_role = bool(
            selected_role_title
            and (selected_role_title.lower() in role_cat.lower() or selected_role_title.lower() in title_desc)
        )
        matches_recommended_role = any(
            (rt.lower() in role_cat.lower() or rt.lower() in title_desc)
            for rt in target_roles
        )

        role_bonus = 35.0 if matches_selected_role else (25.0 if matches_recommended_role else 0.0)
        relevance_score = round(min(100.0, skill_score + role_bonus), 1) if skill_lookup else 0.0

        # Build transparent explanation
        reasons = []
        if matches_selected_role:
            reasons.append(f"Directly aligns with your selected career role ({selected_role_title}).")
        elif matches_recommended_role:
            matched_rt = next((rt for rt in target_roles if rt.lower() in role_cat.lower() or rt.lower() in title_desc), target_roles[0])
            reasons.append(f"Aligns with your AI-recommended career role ({matched_rt}).")
        else:
            reasons.append(f"Categorized under {role_cat}.")

        if matching_validated:
            reasons.append(f"Backed by assessment-validated skill(s): {', '.join(matching_validated)}.")
        if matching_unvalidated:
            unval_str = ", ".join(f"{u['skill_name']} ({u['status']})" for u in matching_unvalidated[:3])
            reasons.append(f"Matches unvalidated/self-reported skill(s): {unval_str}.")

        improvements = []
        if missing_skills:
            improvements.append(f"Learn missing required skill(s): {', '.join(missing_skills[:3])}.")
        if matching_unvalidated:
            improvements.append(
                f"Validate {', '.join(u['skill_name'] for u in matching_unvalidated[:2])} via Skill Assessment."
            )

        enriched.append(
            {
                **opp,
                "relevance_score": relevance_score,
                "score_disclaimer": "Relevance score reflects skill and role alignment, not hiring probability.",
                "matches_selected_role": matches_selected_role,
                "matches_recommended_role": matches_recommended_role,
                "matching_student_skills": [*matching_validated, *[u["skill_name"] for u in matching_unvalidated]],
                "matching_validated_skills": matching_validated,
                "matching_unvalidated_skills": matching_unvalidated,
                "missing_or_unvalidated_skills": [
                    *missing_skills,
                    *[f"{u['skill_name']} ({u['status']} — needs assessment)" for u in matching_unvalidated],
                ],
                "why_matches_role": " ".join(reasons),
                "improvement_suggestions": improvements,
            }
        )

    # Sort: Active live jobs prioritized, then relevance score, then recency
    enriched.sort(
        key=lambda o: (
            1 if o.get("job_status", "Active") == "Active" else 0,
            0 if o.get("is_sample") else 1,
            o.get("relevance_score", 0.0),
            o.get("last_verified_at") or o.get("last_checked_at") or "",
        ),
        reverse=True,
    )

    return {
        "opportunities": enriched,
        "selected_role_title": selected_role_title,
        "recommended_roles": recommendations[:5],
        "onboarding_guidance": onboarding_guidance,
    }
