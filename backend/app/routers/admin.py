from fastapi import APIRouter, Depends, HTTPException

from app.db_repo import repo
from app.dependencies import require_admin
from app.services.job_providers import get_registered_providers, validate_safe_http_url
from app.services.job_sync_service import run_job_sync
from app.schemas.admin import (
    AdminCodingQuestionRequest,
    AdminCodingTestCaseInput,
    AdminCommunicationQuestionRequest,
    AdminJobRoleRequest,
    AdminOpportunityRequest,
    AdminProjectRequest,
    AdminQuestionRequest,
    AdminResourceRequest,
    AdminRoleSkillRequest,
    AdminSkillRequest,
    AdminVoiceQuestionRequest,
)

router = APIRouter(prefix="/api/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


@router.get("/overview")
def admin_overview():
    students = repo.list_students()
    skills = repo.list_catalog_skills()
    roles = repo.list_job_roles()
    role_skills = repo.list_role_skills()
    questions = repo.list_questions()
    coding_questions = repo.list_coding_questions()
    communication_questions = repo.list_communication_questions()
    voice_questions = repo.list_voice_questions()
    resources = repo.list_resources()
    projects = repo.list_projects()
    opportunities = repo.list_opportunities()
    return {
        "counts": {
            "students": len([s for s in students if s.get("role") == "student"]),
            "admins": len([s for s in students if s.get("role") == "admin"]),
            "skills": len(skills),
            "job_roles": len(roles),
            "role_skills": len(role_skills),
            "questions": len(questions),
            "coding_questions": len(coding_questions),
            "communication_questions": len(communication_questions),
            "voice_questions": len(voice_questions),
            "resources": len(resources),
            "projects": len(projects),
            "opportunities": len(opportunities),
        },
        "students": students,
        "skills": skills,
        "job_roles": roles,
        "role_skills": role_skills,
        "questions": questions,
        "coding_questions": coding_questions,
        "communication_questions": communication_questions,
        "voice_questions": voice_questions,
        "resources": resources,
        "projects": projects,
        "opportunities": opportunities,
    }


@router.get("/assessment-stats")
def admin_assessment_stats():
    attempts = repo.list_unified_attempts(student_id=None)
    coding_qs = repo.list_coding_questions()
    comm_qs = repo.list_communication_questions()
    voice_qs = repo.list_voice_questions()

    by_category = {}
    by_title = {}
    for a in attempts:
        cat = a["category"]
        by_category.setdefault(cat, {"category": cat, "attempts": 0, "scores": []})
        by_category[cat]["attempts"] += 1
        by_category[cat]["scores"].append(float(a["percentage"]))

        t = a["title"]
        by_title.setdefault(t, {"title": t, "category": cat, "attempts": 0, "scores": []})
        by_title[t]["attempts"] += 1
        by_title[t]["scores"].append(float(a["percentage"]))

    category_stats = [
        {
            "category": k,
            "attempts": v["attempts"],
            "avg_score": round(sum(v["scores"]) / len(v["scores"]), 1),
        }
        for k, v in by_category.items()
    ]
    question_performance = [
        {
            "title": k,
            "category": v["category"],
            "attempts": v["attempts"],
            "avg_score": round(sum(v["scores"]) / len(v["scores"]), 1),
        }
        for k, v in by_title.items()
    ]

    # Attach test cases to coding questions for admin inspection
    coding_with_tcs = [
        {**cq, "test_cases": repo.list_coding_test_cases(cq["id"], include_hidden=True)}
        for cq in coding_qs
    ]

    return {
        "total_attempts": len(attempts),
        "category_stats": category_stats,
        "question_performance": question_performance,
        "coding_questions": coding_with_tcs,
        "communication_questions": comm_qs,
        "voice_questions": voice_qs,
    }


@router.post("/skills")
def admin_create_skill(payload: AdminSkillRequest):
    return {"skill": repo.create_catalog_skill(payload.model_dump())}


@router.delete("/skills/{skill_id}")
def admin_delete_skill(skill_id: str):
    repo.delete_catalog_skill(skill_id)
    return {"deleted": True}


@router.post("/roles")
def admin_create_role(payload: AdminJobRoleRequest):
    return {"role": repo.create_job_role(payload.model_dump())}


@router.delete("/roles/{role_id}")
def admin_delete_role(role_id: str):
    repo.delete_job_role(role_id)
    return {"deleted": True}


@router.post("/role-skills")
def admin_upsert_role_skill(payload: AdminRoleSkillRequest):
    return {"role_skill": repo.upsert_role_skill(payload.model_dump())}


@router.delete("/role-skills/{role_skill_id}")
def admin_delete_role_skill(role_skill_id: str):
    repo.delete_role_skill(role_skill_id)
    return {"deleted": True}


@router.post("/questions")
def admin_create_question(payload: AdminQuestionRequest):
    return {"question": repo.create_question(payload.model_dump())}


@router.delete("/questions/{question_id}")
def admin_delete_question(question_id: str):
    repo.delete_question(question_id)
    return {"deleted": True}


# --- Admin Coding Questions & Test Cases ---
@router.post("/coding-questions")
def admin_create_coding_question(payload: AdminCodingQuestionRequest):
    return {"coding_question": repo.create_coding_question(payload.model_dump())}


@router.put("/coding-questions/{question_id}")
def admin_update_coding_question(question_id: str, payload: AdminCodingQuestionRequest):
    updated = repo.update_coding_question(question_id, payload.model_dump())
    if not updated:
        raise HTTPException(status_code=404, detail="Coding question not found.")
    return {"coding_question": updated}


@router.delete("/coding-questions/{question_id}")
def admin_delete_coding_question(question_id: str):
    repo.delete_coding_question(question_id)
    return {"deleted": True}


@router.post("/coding-questions/{question_id}/test-cases")
def admin_add_coding_test_case(question_id: str, payload: AdminCodingTestCaseInput):
    q = repo.get_coding_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Coding question not found.")
    return {"test_case": repo.create_coding_test_case(question_id, payload.model_dump())}


@router.delete("/coding-test-cases/{tc_id}")
def admin_delete_coding_test_case(tc_id: str):
    repo.delete_coding_test_case(tc_id)
    return {"deleted": True}


# --- Admin Communication & Voice Questions ---
@router.post("/communication-questions")
def admin_create_communication_question(payload: AdminCommunicationQuestionRequest):
    return {"communication_question": repo.create_communication_question(payload.model_dump())}


@router.delete("/communication-questions/{question_id}")
def admin_delete_communication_question(question_id: str):
    repo.delete_communication_question(question_id)
    return {"deleted": True}


@router.post("/voice-questions")
def admin_create_voice_question(payload: AdminVoiceQuestionRequest):
    return {"voice_question": repo.create_voice_question(payload.model_dump())}


@router.delete("/voice-questions/{question_id}")
def admin_delete_voice_question(question_id: str):
    repo.delete_voice_question(question_id)
    return {"deleted": True}


@router.post("/resources")
def admin_create_resource(payload: AdminResourceRequest):
    return {"resource": repo.create_resource(payload.model_dump())}


@router.delete("/resources/{resource_id}")
def admin_delete_resource(resource_id: str):
    repo.delete_resource(resource_id)
    return {"deleted": True}


@router.post("/projects")
def admin_create_project(payload: AdminProjectRequest):
    return {"project": repo.create_project(payload.model_dump())}


@router.delete("/projects/{project_id}")
def admin_delete_project(project_id: str):
    repo.delete_project(project_id)
    return {"deleted": True}


@router.post("/opportunities")
def admin_create_opportunity(payload: AdminOpportunityRequest):
    data = payload.model_dump()
    if data.get("application_url"):
        safe_url = validate_safe_http_url(data["application_url"])
        if not safe_url:
            raise HTTPException(status_code=400, detail="Application URL must be a valid http:// or https:// URL.")
        data["application_url"] = safe_url
    return {"opportunity": repo.create_opportunity(data)}


@router.delete("/opportunities/{opp_id}")
def admin_delete_opportunity(opp_id: str):
    repo.delete_opportunity(opp_id)
    return {"deleted": True}


@router.post("/opportunities/sync")
def admin_trigger_job_sync():
    return run_job_sync(trigger_type="manual")


@router.get("/opportunities/sync-logs")
def admin_get_job_sync_logs():
    return {
        "provider_statuses": [p.status_info() for p in get_registered_providers()],
        "sync_logs": repo.list_job_sync_logs(limit=20),
    }
