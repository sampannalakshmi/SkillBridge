from fastapi import APIRouter, Depends, HTTPException

from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.schemas.careers import CareerSelectRequest
from app.services.recommendation_service import compute_role_recommendations

router = APIRouter(prefix="/api/careers", tags=["Career Roles"], dependencies=[Depends(require_student)])


@router.get("/recommendations")
def get_career_recommendations(current_user: dict = Depends(get_current_user)):
    roles = repo.list_job_roles()
    all_role_skills = repo.list_role_skills()
    by_role = {}
    for rs in all_role_skills:
        by_role.setdefault(rs["role_id"], []).append(rs)

    student_skills = repo.list_student_skills(current_user["id"])
    claimed_skills = repo.list_claimed_skills(current_user["id"])
    completed_projects = [p for p in repo.list_student_projects(current_user["id"]) if p.get("status") == "completed"]

    recs = compute_role_recommendations(
        current_user,
        student_skills,
        roles,
        by_role,
        completed_projects_count=len(completed_projects),
        claimed_skills=claimed_skills,
    )
    return {
        "recommendations": recs,
        "selected_role_id": current_user.get("selected_role_id"),
    }


@router.post("/select")
def select_career_role(payload: CareerSelectRequest, current_user: dict = Depends(get_current_user)):
    role = repo.get_job_role(payload.role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Job role not found.")
    updated = repo.update_student(current_user["id"], {"selected_role_id": role["id"]})
    return {"selected_role": role, "student": updated}
