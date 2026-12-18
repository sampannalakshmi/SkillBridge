from fastapi import APIRouter, Depends, HTTPException

from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.schemas.roadmaps import RoadmapGenerateRequest, RoadmapProgressUpdateRequest
from app.services.roadmap_service import build_personalized_roadmap

router = APIRouter(prefix="/api/roadmaps", tags=["Learning Roadmaps"], dependencies=[Depends(require_student)])


@router.post("/generate")
def generate_roadmap(payload: RoadmapGenerateRequest, current_user: dict = Depends(get_current_user)):
    role_id = payload.role_id or current_user.get("selected_role_id")
    if not role_id:
        raise HTTPException(
            status_code=400,
            detail="Please select a target career role first before generating a roadmap.",
        )

    role = repo.get_job_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Selected job role not found.")

    if current_user.get("selected_role_id") != role_id:
        repo.update_student(current_user["id"], {"selected_role_id": role_id})

    role_skills = repo.list_role_skills(role_id)
    student_skills = repo.list_student_skills(current_user["id"])
    resources = repo.list_resources()

    roadmap_payload = build_personalized_roadmap(role, role_skills, student_skills, resources)
    saved = repo.replace_student_roadmap(current_user["id"], roadmap_payload)
    return {"roadmap": saved}


@router.get("/current")
def get_current_roadmap(current_user: dict = Depends(get_current_user)):
    roadmap = repo.get_current_roadmap(current_user["id"])
    return {"roadmap": roadmap}


@router.put("/progress")
def update_roadmap_progress(payload: RoadmapProgressUpdateRequest, current_user: dict = Depends(get_current_user)):
    updated = repo.update_module_progress(current_user["id"], payload.module_id, payload.is_completed)
    if not updated:
        raise HTTPException(status_code=404, detail="Roadmap module not found.")
    roadmap = repo.get_current_roadmap(current_user["id"])
    return {"module": updated, "roadmap": roadmap}
