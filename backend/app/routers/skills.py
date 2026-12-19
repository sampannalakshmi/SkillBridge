from fastapi import APIRouter, Depends, HTTPException, status

from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.schemas.skills import ClaimSkillRequest, SkillCreateRequest, SkillUpdateRequest

router = APIRouter(prefix="/api/skills", tags=["Skills"], dependencies=[Depends(require_student)])


@router.get("/catalog")
def get_skill_catalog(current_user: dict = Depends(get_current_user)):
    return {"skills": repo.list_catalog_skills()}


@router.get("/profile")
def get_skill_profile(current_user: dict = Depends(get_current_user)):
    all_student_skills = repo.list_student_skills(current_user["id"])
    # Verified My Skills only includes skills confirmed by passing verification assessment
    verified_skills = [
        s for s in all_student_skills if s.get("validation_status") == "Assessment-validated"
    ]
    claimed_skills = repo.list_claimed_skills(current_user["id"])
    return {
        "skills": verified_skills,
        "claimed_skills": claimed_skills,
    }


@router.get("/claimed")
def list_claimed(current_user: dict = Depends(get_current_user)):
    return {"claimed_skills": repo.list_claimed_skills(current_user["id"])}


@router.post("/claim", status_code=status.HTTP_201_CREATED)
def add_claimed_skill(payload: ClaimSkillRequest, current_user: dict = Depends(get_current_user)):
    """Records a manually claimed skill as Claimed (unverified) requiring verification >= 75%."""
    saved = repo.upsert_claimed_skill(
        current_user["id"],
        {
            "skill_name": payload.skill_name.strip(),
            "category": payload.category,
            "stated_proficiency": payload.stated_proficiency,
            "concepts_known": payload.concepts_known,
            "practical_experience": payload.practical_experience,
            "projects_evidence": payload.projects_evidence,
        },
        allow_status_update=False,
    )
    return {"claimed_skill": saved}


@router.delete("/claimed/{claimed_id}")
def delete_claimed(claimed_id: str, current_user: dict = Depends(get_current_user)):
    deleted = repo.delete_claimed_skill(claimed_id, current_user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Claimed skill entry not found.")
    return {"deleted": True}


@router.post("", status_code=status.HTTP_201_CREATED)
def add_skill(payload: SkillCreateRequest, current_user: dict = Depends(get_current_user)):
    # Security boundary: students can NEVER self-mark a skill Verified or Assessment-validated via POST /api/skills.
    # Adding a skill manually creates a claimed skill entry requiring the 15-question verification test (>= 75%).
    saved_claim = repo.upsert_claimed_skill(
        current_user["id"],
        {
            "skill_name": payload.skill_name.strip(),
            "category": payload.category,
            "stated_proficiency": payload.proficiency,
            "concepts_known": payload.concepts_known,
            "practical_experience": payload.practical_experience,
            "projects_evidence": payload.projects_evidence,
        },
        allow_status_update=False,
    )
    return {"claimed_skill": saved_claim, "skill": saved_claim}


@router.put("/{skill_id}")
def update_skill(skill_id: str, payload: SkillUpdateRequest, current_user: dict = Depends(get_current_user)):
    updates = payload.model_dump(exclude_none=True)
    # Prevent tampering with validation_status or validated_score from client requests
    updates.pop("validation_status", None)
    updates.pop("validated_score", None)
    updates.pop("evidence_source", None)
    updated = repo.update_student_skill(skill_id, current_user["id"], updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Verified skill entry not found.")
    return {"skill": updated}


@router.delete("/{skill_id}")
def delete_skill(skill_id: str, current_user: dict = Depends(get_current_user)):
    deleted = repo.delete_student_skill(skill_id, current_user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Skill entry not found.")
    return {"deleted": True}
