from fastapi import APIRouter, Depends, HTTPException, status

from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.schemas.skills import SkillCreateRequest, SkillUpdateRequest

router = APIRouter(prefix="/api/skills", tags=["Skills"], dependencies=[Depends(require_student)])


@router.get("/catalog")
def get_skill_catalog(current_user: dict = Depends(get_current_user)):
    return {"skills": repo.list_catalog_skills()}


@router.get("/profile")
def get_skill_profile(current_user: dict = Depends(get_current_user)):
    skills = repo.list_student_skills(current_user["id"])
    return {"skills": skills}


@router.post("", status_code=status.HTTP_201_CREATED)
def add_skill(payload: SkillCreateRequest, current_user: dict = Depends(get_current_user)):
    # Students cannot self-mark Assessment-validated; only assessments set Assessment-validated
    status_val = "Project-supported" if payload.projects_evidence.strip() else payload.evidence_source
    saved = repo.upsert_student_skill(
        current_user["id"],
        {
            "skill_name": payload.skill_name.strip(),
            "category": payload.category,
            "proficiency": payload.proficiency,
            "concepts_known": payload.concepts_known,
            "practical_experience": payload.practical_experience,
            "projects_evidence": payload.projects_evidence,
            "evidence_source": status_val,
            "validation_status": status_val,
        },
    )
    return {"skill": saved}


@router.put("/{skill_id}")
def update_skill(skill_id: str, payload: SkillUpdateRequest, current_user: dict = Depends(get_current_user)):
    updates = payload.model_dump(exclude_none=True)
    if "evidence_source" in updates:
        updates["validation_status"] = updates["evidence_source"]
    updated = repo.update_student_skill(skill_id, current_user["id"], updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Skill entry not found.")
    return {"skill": updated}


@router.delete("/{skill_id}")
def delete_skill(skill_id: str, current_user: dict = Depends(get_current_user)):
    deleted = repo.delete_student_skill(skill_id, current_user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Skill entry not found.")
    return {"deleted": True}
