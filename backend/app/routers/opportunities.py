from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.db_repo import repo
from app.dependencies import get_current_user, require_student

router = APIRouter(prefix="/api/opportunities", tags=["Opportunities"], dependencies=[Depends(require_student)])


@router.get("")
def list_opportunities(
    q: Optional[str] = Query(default=None),
    opportunity_type: Optional[str] = Query(default=None),
    role: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    items = repo.list_opportunities()
    student_skills = {s["skill_name"].lower() for s in repo.list_student_skills(current_user["id"])}

    filtered = []
    for item in items:
        if q:
            hay = f"{item['title']} {item['company']} {item['description']} {' '.join(item.get('required_skills', []))}".lower()
            if q.lower() not in hay:
                continue
        if opportunity_type and opportunity_type.lower() != "all":
            if item["opportunity_type"].lower() != opportunity_type.lower():
                continue
        if role and role.lower() != "all":
            if role.lower() not in item["role_category"].lower():
                continue
        if skill and skill.lower() != "all":
            req_low = [s.lower() for s in item.get("required_skills", [])]
            if not any(skill.lower() in s for s in req_low):
                continue
        if location and location.lower() != "all":
            if location.lower() not in item["location"].lower():
                continue

        req = item.get("required_skills", [])
        matching = [s for s in req if s.lower() in student_skills]
        filtered.append({**item, "matching_student_skills": matching})

    return {
        "opportunities": filtered,
        "notice": "Listings marked 'Sample MVP Listing' are illustrative demo records. External job board integration is not active in this MVP.",
    }
