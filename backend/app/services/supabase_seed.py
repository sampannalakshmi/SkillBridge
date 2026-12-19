"""Idempotent Supabase Catalogue Seeder.
Runs on backend startup only when Supabase credentials are configured.
Ensures fresh Supabase PostgreSQL instances receive all curated catalogue data
(role_skills, questions, resources, projects, sample opportunities, coding/comm/voice tasks)
if any catalogue table is currently empty, without duplicating rows.
"""

from typing import Any, Dict

from app.config import settings
from app.database import supabase_client
from app.services.assessment_catalog import (
    CODING_QUESTIONS_CATALOG,
    COMMUNICATION_QUESTIONS_CATALOG,
    EMPTY_STARTER_TEMPLATES,
    VOICE_QUESTIONS_CATALOG,
)
from app.services.seed_catalog import (
    ASSESSMENT_QUESTIONS_CATALOG,
    JOB_ROLES_CATALOG,
    OPPORTUNITIES_CATALOG,
    PROJECTS_CATALOG,
    RESOURCES_CATALOG,
    SKILLS_CATALOG,
)


def ensure_supabase_catalog_seeded() -> Dict[str, Any]:
    """Seeds empty Supabase catalogue tables idempotently. Never modifies private user data."""
    if not settings.is_supabase_configured or supabase_client is None:
        return {"skipped": True, "reason": "supabase_not_configured"}

    seeded_counts: Dict[str, int] = {}

    # 1. Skills catalogue
    existing_skills = supabase_client.select("skills")
    if not existing_skills:
        for sk in SKILLS_CATALOG:
            supabase_client.insert("skills", sk)
        seeded_counts["skills"] = len(SKILLS_CATALOG)

    # 2. Job roles + role_skills requirements
    existing_roles = supabase_client.select("job_roles")
    role_id_by_title = {r["title"]: r["id"] for r in existing_roles}
    if not existing_roles:
        for role in JOB_ROLES_CATALOG:
            inserted_role = supabase_client.insert(
                "job_roles",
                {
                    "title": role["title"],
                    "description": role["description"],
                    "experience_level": role["experience_level"],
                    "avg_learning_weeks": role["avg_learning_weeks"],
                },
            )
            role_id_by_title[role["title"]] = inserted_role["id"]
        seeded_counts["job_roles"] = len(JOB_ROLES_CATALOG)

    existing_role_skills = supabase_client.select("role_skills")
    if not existing_role_skills and role_id_by_title:
        rs_count = 0
        for role in JOB_ROLES_CATALOG:
            rid = role_id_by_title.get(role["title"])
            if not rid:
                continue
            for skill_name, req_level, weight, is_core in role["skills"]:
                supabase_client.insert(
                    "role_skills",
                    {
                        "role_id": rid,
                        "skill_name": skill_name,
                        "required_level": req_level,
                        "weight": weight,
                        "is_core": is_core,
                    },
                )
                rs_count += 1
        seeded_counts["role_skills"] = rs_count

    # 3. Topic assessment questions
    if not supabase_client.select("assessment_questions"):
        for q in ASSESSMENT_QUESTIONS_CATALOG:
            supabase_client.insert(
                "assessment_questions",
                {
                    "skill_name": q["skill_name"],
                    "difficulty": q["difficulty"],
                    "question_type": q["question_type"],
                    "prompt": q["prompt"],
                    "options": q.get("options", []),
                    "correct_answer": q.get("correct_answer", ""),
                    "rubric": q.get("rubric", ""),
                    "explanation": q.get("explanation", ""),
                    "max_points": q.get("max_points", 10),
                },
            )
        seeded_counts["assessment_questions"] = len(ASSESSMENT_QUESTIONS_CATALOG)

    # 4. Learning resources
    if not supabase_client.select("resources"):
        for r in RESOURCES_CATALOG:
            supabase_client.insert("resources", r)
        seeded_counts["resources"] = len(RESOURCES_CATALOG)

    # 5. Projects
    if not supabase_client.select("projects"):
        for p in PROJECTS_CATALOG:
            supabase_client.insert("projects", p)
        seeded_counts["projects"] = len(PROJECTS_CATALOG)

    # 6. Sample fallback opportunities
    if not supabase_client.select("opportunities"):
        for o in OPPORTUNITIES_CATALOG:
            supabase_client.insert(
                "opportunities",
                {
                    "title": o["title"],
                    "company": o["company"],
                    "opportunity_type": o["opportunity_type"],
                    "role_category": o["role_category"],
                    "description": o["description"],
                    "required_skills": o.get("required_skills", []),
                    "location": o["location"],
                    "eligibility": o["eligibility"],
                    "application_url": o.get("application_url", ""),
                    "source_label": o.get("source_label", "Sample MVP Listing"),
                    "is_sample": True,
                    "provider_name": "Sample MVP Listing",
                    "employment_type": o["opportunity_type"],
                    "work_mode": "Remote" if "remote" in o["location"].lower() else "Hybrid",
                    "job_status": "Active",
                },
            )
        seeded_counts["opportunities"] = len(OPPORTUNITIES_CATALOG)

    # 7. Real-world coding questions + test cases
    if not supabase_client.select("coding_questions"):
        for cq in CODING_QUESTIONS_CATALOG:
            clean_starter = {lang: EMPTY_STARTER_TEMPLATES.get(lang, "") for lang in cq["language_tags"]}
            inserted_cq = supabase_client.insert(
                "coding_questions",
                {
                    "title": cq["title"],
                    "category": cq["category"],
                    "difficulty": cq["difficulty"],
                    "language_tags": cq["language_tags"],
                    "problem_statement": cq["problem_statement"],
                    "scenario": cq.get("scenario", ""),
                    "requirements": cq.get("requirements", ""),
                    "input_format": cq.get("input_format", ""),
                    "output_format": cq.get("output_format", ""),
                    "constraints": cq.get("constraints", ""),
                    "sample_inputs": cq.get("sample_inputs", []),
                    "sample_outputs": cq.get("sample_outputs", []),
                    "expected_concepts": cq.get("expected_concepts", []),
                    "scoring_criteria": cq.get("scoring_criteria", ""),
                    "starter_code": clean_starter,
                    "reference_solutions": cq.get("reference_solutions", {}),
                    "admin_notes": cq.get("admin_notes", ""),
                    "time_limit_seconds": cq.get("time_limit_seconds", 5),
                    "skills_evaluated": cq.get("skills_evaluated", []),
                },
            )
            for tc in cq.get("test_cases", []):
                supabase_client.insert(
                    "coding_test_cases",
                    {
                        "question_id": inserted_cq["id"],
                        "input_data": tc["input_data"],
                        "expected_output": tc["expected_output"],
                        "is_hidden": bool(tc.get("is_hidden", False)),
                        "explanation": tc.get("explanation", ""),
                        "weight": tc.get("weight", 1),
                    },
                )
        seeded_counts["coding_questions"] = len(CODING_QUESTIONS_CATALOG)

    # 8. Communication & voice questions
    if not supabase_client.select("communication_questions"):
        for cm in COMMUNICATION_QUESTIONS_CATALOG:
            supabase_client.insert("communication_questions", cm)
        seeded_counts["communication_questions"] = len(COMMUNICATION_QUESTIONS_CATALOG)

    if not supabase_client.select("voice_questions"):
        for vq in VOICE_QUESTIONS_CATALOG:
            supabase_client.insert("voice_questions", vq)
        seeded_counts["voice_questions"] = len(VOICE_QUESTIONS_CATALOG)

    return {"skipped": False, "seeded_counts": seeded_counts}
