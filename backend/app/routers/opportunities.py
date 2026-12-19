from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from app.config import settings
from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.services.job_matching_service import match_opportunities_to_student
from app.services.job_providers import get_registered_providers, validate_safe_http_url
from app.services.job_sync_service import run_job_sync

router = APIRouter(prefix="/api/opportunities", tags=["Opportunities"], dependencies=[Depends(require_student)])
cron_router = APIRouter(prefix="/api/opportunities", tags=["Opportunities Sync"])


@router.get("")
def list_opportunities(
    q: Optional[str] = Query(default=None),
    opportunity_type: Optional[str] = Query(default=None),
    role: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    work_mode: Optional[str] = Query(default=None),
    company: Optional[str] = Query(default=None),
    provider: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    all_items = repo.list_opportunities()
    student_skills = repo.list_student_skills(current_user["id"])
    claimed_skills = repo.list_claimed_skills(current_user["id"])
    assessment_results = repo.list_assessment_results(current_user["id"])
    roles = repo.list_job_roles()
    all_role_skills = repo.list_role_skills()
    by_role = {}
    for rs in all_role_skills:
        by_role.setdefault(rs["role_id"], []).append(rs)
    completed_projects = [p for p in repo.list_student_projects(current_user["id"]) if p.get("status") == "completed"]

    matched_bundle = match_opportunities_to_student(
        student=current_user,
        student_skills=student_skills,
        assessment_results=assessment_results,
        roles=roles,
        role_skills_by_role=by_role,
        completed_projects_count=len(completed_projects),
        opportunities=all_items,
        claimed_skills=claimed_skills,
    )

    all_matched = matched_bundle["opportunities"]

    # Statistics computed from real stored database records
    active_all = [o for o in all_matched if (o.get("job_status") or "Active") == "Active"]
    stats = {
        "total_active_vacancies": len(active_all),
        "matching_recommended_roles": sum(1 for o in active_all if o.get("matches_recommended_role") or o.get("matches_selected_role")),
        "internship_opportunities": sum(1 for o in active_all if (o.get("employment_type") or o.get("opportunity_type", "")).lower() == "internship"),
        "full_time_opportunities": sum(1 for o in active_all if (o.get("employment_type") or o.get("opportunity_type", "")).lower() == "full-time"),
        "live_provider_count": sum(1 for o in active_all if not o.get("is_sample")),
        "sample_count": sum(1 for o in active_all if o.get("is_sample")),
    }

    # Filter lists for dropdowns from actual DB values
    available_companies = sorted({o["company"] for o in all_matched if o.get("company")})
    available_locations = sorted({o["location"] for o in all_matched if o.get("location")})
    available_providers = sorted({o.get("provider_name") or o.get("source_label") for o in all_matched if (o.get("provider_name") or o.get("source_label"))})

    filtered = []
    for item in all_matched:
        # Validate URL strictly on backend before returning
        safe_url = validate_safe_http_url(item.get("application_url"))
        item_out = {
            **item,
            "application_url": safe_url,
            "has_valid_application_url": bool(safe_url),
        }

        if q:
            hay = f"{item['title']} {item['company']} {item['description']} {item['location']} {' '.join(item.get('required_skills', []))}".lower()
            if q.lower() not in hay:
                continue
        if opportunity_type and opportunity_type.lower() != "all":
            emp = (item.get("employment_type") or item.get("opportunity_type") or "").lower()
            if emp != opportunity_type.lower():
                continue
        if role and role.lower() != "all":
            if role.lower() == "recommended":
                if not (item.get("matches_recommended_role") or item.get("matches_selected_role")):
                    continue
            elif role.lower() not in (item.get("role_category") or "").lower() and role.lower() not in (item.get("title") or "").lower():
                continue
        if skill and skill.lower() != "all":
            req_low = [s.lower() for s in item.get("required_skills", [])]
            if not any(skill.lower() in s for s in req_low):
                continue
        if location and location.lower() != "all":
            if location.lower() not in (item.get("location") or "").lower():
                continue
        if work_mode and work_mode.lower() != "all":
            if work_mode.lower() != (item.get("work_mode") or "").lower():
                continue
        if company and company.lower() != "all":
            if company.lower() not in (item.get("company") or "").lower():
                continue
        if provider and provider.lower() != "all":
            pname = (item.get("provider_name") or item.get("source_label") or "").lower()
            if provider.lower() not in pname:
                continue

        filtered.append(item_out)

    sync_logs = repo.list_job_sync_logs(limit=1)
    return {
        "opportunities": filtered,
        "statistics": stats,
        "selected_role_title": matched_bundle["selected_role_title"],
        "recommended_roles": [
            {"role_id": r["role_id"], "title": r["title"], "skill_overlap_score": r["skill_overlap_score"]}
            for r in matched_bundle["recommended_roles"]
        ],
        "onboarding_guidance": matched_bundle["onboarding_guidance"],
        "filter_options": {
            "companies": available_companies,
            "locations": available_locations,
            "providers": available_providers,
        },
        "provider_statuses": [p.status_info() for p in get_registered_providers()],
        "last_sync": sync_logs[0] if sync_logs else None,
        "notice": (
            "Live vacancies are synchronized from authorized public providers (Remotive & Arbeitnow). "
            "LinkedIn API integration remains disabled until Talent Partner credentials are configured. "
            "Items marked 'Sample MVP Listing' are fallback demo entries."
        ),
    }


@cron_router.post("/sync/cron")
def trigger_cron_job_sync(x_cron_secret: Optional[str] = Header(default=None)):
    """Protected endpoint for external daily cron schedulers (Render Cron / GitHub Actions)."""
    expected = settings.JOB_SYNC_CRON_SECRET.strip()
    if not expected or x_cron_secret != expected:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or unconfigured cron secret.",
        )
    return run_job_sync(trigger_type="cron")
