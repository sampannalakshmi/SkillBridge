from fastapi import APIRouter, Depends, Query

from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.services.streak_service import get_independent_streak

router = APIRouter(prefix="/api/progress", tags=["Progress & Dashboard"], dependencies=[Depends(require_student)])


@router.get("")
def get_progress_summary(
    tz_offset: int = Query(default=0, ge=-840, le=840),
    current_user: dict = Depends(get_current_user),
):
    student_id = current_user["id"]
    all_skills = repo.list_student_skills(student_id)
    skills = [s for s in all_skills if s.get("validation_status") == "Assessment-validated"]
    claimed_skills = repo.list_claimed_skills(student_id)
    verification_attempts = repo.list_verification_attempts(student_id)
    results = repo.list_assessment_results(student_id)
    unified_attempts = repo.list_unified_attempts(student_id)
    roadmap = repo.get_current_roadmap(student_id)
    student_projects = repo.list_student_projects(student_id)
    all_projects = {p["id"]: p for p in repo.list_projects()}

    # Skill-wise baseline vs latest comparison (strictly real assessment records, never fabricated)
    by_skill = {}
    for res in results:
        sk = res["skill_name"]
        by_skill.setdefault(sk, []).append(res)

    skill_comparisons = []
    for sk, attempts in by_skill.items():
        first = attempts[0]
        latest = attempts[-1]
        delta = round(float(latest["percentage"]) - float(first["percentage"]), 1) if len(attempts) > 1 else None
        skill_comparisons.append(
            {
                "skill_name": sk,
                "attempts": len(attempts),
                "initial_score": float(first["percentage"]),
                "initial_difficulty": first["difficulty"],
                "latest_score": float(latest["percentage"]),
                "latest_difficulty": latest["difficulty"],
                "improvement_delta": delta,
                "comparable_difficulty": first["difficulty"] == latest["difficulty"],
                "last_assessed_at": latest["created_at"],
            }
        )

    # Skill distribution by category
    category_counts = {}
    validation_counts = {
        "Self-reported": 0,
        "Student-confirmed": 0,
        "Project-supported": 0,
        "Assessment-validated": 0,
    }
    for s in skills:
        cat = s.get("category", "Programming")
        category_counts[cat] = category_counts.get(cat, 0) + 1
        vs = s.get("validation_status", "Self-reported")
        validation_counts[vs] = validation_counts.get(vs, 0) + 1

    # Roadmap stats
    modules = roadmap.get("modules", []) if roadmap else []
    completed_modules = sum(1 for m in modules if m.get("is_completed"))
    total_modules = len(modules)
    roadmap_progress_pct = round((completed_modules / total_modules) * 100, 1) if total_modules else 0.0

    # Completed projects
    completed_projects = [
        {**sp, "title": all_projects[sp["project_id"]]["title"]}
        for sp in student_projects
        if sp.get("status") == "completed" and sp["project_id"] in all_projects
    ]

    # Selected role
    selected_role = None
    if current_user.get("selected_role_id"):
        selected_role = repo.get_job_role(current_user["selected_role_id"])

    # Recent real activity feed
    activities = []
    for res in results[-5:]:
        activities.append(
            {
                "type": "assessment",
                "title": f"Assessed {res['skill_name']} ({res['difficulty']})",
                "detail": f"Scored {res['percentage']}%",
                "timestamp": res["created_at"],
            }
        )
    for ua in unified_attempts[:5]:
        activities.append(
            {
                "type": "unified_assessment",
                "title": f"{ua['category'].replace('_', ' ').title()}: {ua['title']}",
                "detail": f"Scored {ua['percentage']}% ({ua['execution_mode']})",
                "timestamp": ua["completed_at"],
            }
        )
    for cp in completed_projects[-5:]:
        activities.append(
            {
                "type": "project",
                "title": f"Completed project: {cp['title']}",
                "detail": cp.get("evidence_notes") or "Recorded completion",
                "timestamp": cp["completed_at"],
            }
        )
    for m in modules:
        if m.get("is_completed") and m.get("completed_at"):
            activities.append(
                {
                    "type": "roadmap",
                    "title": f"Completed {m['title']}",
                    "detail": m["target_skill"],
                    "timestamp": m["completed_at"],
                }
            )
    activities.sort(key=lambda a: a.get("timestamp") or "", reverse=True)

    assessment_streak = get_independent_streak(student_id, "assessment", tz_offset_minutes=tz_offset)
    project_streak = get_independent_streak(student_id, "project", tz_offset_minutes=tz_offset)

    return {
        "skills_count": len(skills),
        "claimed_skills_count": len([c for c in claimed_skills if c.get("verification_status") != "Verified"]),
        "validated_skills_count": validation_counts.get("Assessment-validated", 0),
        "assessment_streak": assessment_streak,
        "project_streak": project_streak,
        "verification_attempts": verification_attempts[:15],
        "validation_breakdown": validation_counts,
        "category_distribution": [{"category": k, "count": v} for k, v in category_counts.items()],
        "selected_role": selected_role,
        "roadmap_summary": {
            "exists": roadmap is not None,
            "role_title": roadmap["role_title"] if roadmap else None,
            "completed_modules": completed_modules,
            "total_modules": total_modules,
            "progress_percent": roadmap_progress_pct,
        },
        "completed_projects_count": len(completed_projects),
        "completed_projects": completed_projects,
        "assessment_history": results,
        "unified_attempts": unified_attempts,
        "skill_comparisons": skill_comparisons,
        "recent_activity": activities[:8],
    }
