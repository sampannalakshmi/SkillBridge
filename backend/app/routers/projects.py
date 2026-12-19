from fastapi import APIRouter, Depends, HTTPException

from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.schemas.projects import ProjectCompleteRequest
from app.services.streak_service import record_project_activity

router = APIRouter(prefix="/api/projects", tags=["Projects"], dependencies=[Depends(require_student)])


@router.get("")
def list_recommended_projects(current_user: dict = Depends(get_current_user)):
    all_projects = repo.list_projects()
    student_projects = {sp["project_id"]: sp for sp in repo.list_student_projects(current_user["id"])}
    student_skills = repo.list_student_skills(current_user["id"])
    student_skill_names = {s["skill_name"].lower() for s in student_skills}

    selected_role_title = None
    if current_user.get("selected_role_id"):
        role = repo.get_job_role(current_user["selected_role_id"])
        if role:
            selected_role_title = role["title"]

    roadmap = repo.get_current_roadmap(current_user["id"])
    missing_skills = {s.lower() for s in (roadmap.get("missing_skills", []) if roadmap else [])}

    enriched = []
    for p in all_projects:
        sp = student_projects.get(p["id"])
        cov = [s.lower() for s in p.get("skills_covered", [])]
        role_match = bool(selected_role_title and selected_role_title in p.get("target_roles", []))
        gaps_addressed = [s for s in p.get("skills_covered", []) if s.lower() in missing_skills]
        existing_overlap = [s for s in p.get("skills_covered", []) if s.lower() in student_skill_names]

        score = (3 if role_match else 0) + len(gaps_addressed) * 2 + len(existing_overlap)
        enriched.append(
            {
                **p,
                "completion_status": sp["status"] if sp else "not_started",
                "evidence_notes": sp["evidence_notes"] if sp else "",
                "repo_or_demo_url": sp.get("repo_or_demo_url", "") if sp else "",
                "completed_at": sp["completed_at"] if sp else None,
                "matches_selected_role": role_match,
                "gaps_addressed": gaps_addressed,
                "relevance_score": score,
            }
        )

    enriched.sort(key=lambda item: item["relevance_score"], reverse=True)
    return {"projects": enriched, "selected_role_title": selected_role_title}


@router.post("/complete")
def complete_project(payload: ProjectCompleteRequest, current_user: dict = Depends(get_current_user)):
    projects = {p["id"]: p for p in repo.list_projects()}
    proj = projects.get(payload.project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    saved = repo.upsert_student_project(
        current_user["id"],
        payload.project_id,
        payload.status,
        payload.evidence_notes.strip(),
        (payload.repo_or_demo_url or "").strip(),
    )

    # Mark matching student skills as Project-supported if they are currently only Self-reported/Student-confirmed
    if payload.status == "completed":
        catalog = {s["name"].lower(): s for s in repo.list_catalog_skills()}
        for sk_name in proj.get("skills_covered", []):
            existing = repo.get_student_skill_by_name(current_user["id"], sk_name)
            if existing:
                if existing["validation_status"] in ("Self-reported", "Student-confirmed"):
                    repo.update_student_skill(
                        existing["id"],
                        current_user["id"],
                        {
                            "evidence_source": "Project-supported",
                            "validation_status": "Project-supported",
                            "projects_evidence": proj["title"],
                        },
                    )
            else:
                cat = catalog.get(sk_name.lower())
                repo.upsert_student_skill(
                    current_user["id"],
                    {
                        "skill_name": sk_name,
                        "category": cat["category"] if cat else "Programming",
                        "proficiency": "Beginner",
                        "practical_experience": f"Completed {proj['title']} project.",
                        "projects_evidence": proj["title"],
                        "evidence_source": "Project-supported",
                        "validation_status": "Project-supported",
                    },
                )

    # Record independent Project Submission Streak ONLY on submitted or completed projects (NOT drafts / in_progress)
    project_streak = None
    if payload.status in ("submitted", "completed"):
        project_streak = record_project_activity(current_user["id"], f"{saved['id']}:{saved.get('completed_at', '')}")

    return {"student_project": saved, **({"project_streak": project_streak} if project_streak else {})}
