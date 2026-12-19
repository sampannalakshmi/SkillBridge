from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import settings
from app.database import utc_now_iso
from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.schemas.assessments import (
    AssessmentStartRequest,
    AssessmentSubmitRequest,
    CodingRunOrSubmitRequest,
    CommunicationSubmitRequest,
    SkillVerificationStartRequest,
    SkillVerificationSubmitRequest,
    VoiceSubmitRequest,
)
from app.services.ai_service import ai_service
from app.services.assessment_catalog import EMPTY_STARTER_TEMPLATES
from app.services.assessment_service import compute_validated_proficiency, evaluate_answer
from app.services.coding_execution_service import evaluate_coding_submission
from app.services.communication_service import evaluate_voice_transcript, evaluate_written_communication
from app.services.skill_verification_service import (
    evaluate_verification_submission,
    generate_adaptive_15_question_test,
    sanitize_questions_for_student,
)
from app.services.streak_service import record_assessment_activity

router = APIRouter(prefix="/api/assessments", tags=["Assessments"], dependencies=[Depends(require_student)])


def _sanitize_coding_question_for_student(q: Dict[str, Any]) -> Dict[str, Any]:
    """Strips admin-only reference solutions, scoring criteria, and admin notes; guarantees empty starter templates."""
    tags = q.get("language_tags") or ["Python"]
    empty_templates = {lang: EMPTY_STARTER_TEMPLATES.get(lang, "") for lang in tags}
    return {
        "id": q["id"],
        "title": q["title"],
        "category": q["category"],
        "difficulty": q["difficulty"],
        "language_tags": tags,
        "problem_statement": q["problem_statement"],
        "scenario": q.get("scenario", ""),
        "requirements": q.get("requirements", ""),
        "input_format": q.get("input_format", ""),
        "output_format": q.get("output_format", ""),
        "constraints": q.get("constraints", ""),
        "sample_inputs": q.get("sample_inputs") or [],
        "sample_outputs": q.get("sample_outputs") or [],
        "expected_concepts": q.get("expected_concepts") or [],
        "starter_code": empty_templates,
        "time_limit_seconds": q.get("time_limit_seconds", 5),
        "skills_evaluated": q.get("skills_evaluated") or [],
        "created_at": q.get("created_at", ""),
    }

LANGUAGE_TO_SKILL = {
    "Python": ("Python", "Programming"),
    "JavaScript": ("JavaScript", "Programming"),
    "Java": ("Java", "Programming"),
    "C++": ("C++", "Programming"),
    "C": ("C", "Programming"),
    "SQL": ("SQL", "Databases"),
}


def _update_skill_from_evidence(
    student_id: str,
    skill_name: str,
    category: str,
    difficulty: str,
    score_pct: float,
    evidence_note: str,
) -> bool:
    """Updates student_skills ONLY when the assessment provides sufficient evidence.
    Returns True if marked Assessment-validated (>= 60%), False if marked Needs Improvement.
    """
    existing = repo.get_student_skill_by_name(student_id, skill_name)
    validated = score_pct >= 60.0
    prof = compute_validated_proficiency(difficulty, score_pct)

    if validated:
        repo.upsert_student_skill(
            student_id,
            {
                "skill_name": skill_name,
                "category": category,
                "proficiency": prof,
                "practical_experience": evidence_note,
                "evidence_source": "Assessment-validated",
                "validation_status": "Assessment-validated",
                "validated_score": score_pct,
            },
        )
    else:
        # Record lower validated score or Student-confirmed without inflating proficiency
        repo.upsert_student_skill(
            student_id,
            {
                "skill_name": skill_name,
                "category": existing["category"] if existing else category,
                "proficiency": "Beginner",
                "practical_experience": f"Needs improvement: {evidence_note}",
                "evidence_source": existing["evidence_source"] if existing else "Student-confirmed",
                "validation_status": existing["validation_status"] if existing else "Student-confirmed",
                "validated_score": score_pct,
            },
        )
    return validated


# =====================================================================
# Existing Skill-Validation Quiz Endpoints (preserved 100%)
# =====================================================================
@router.get("/available")
def list_available_assessments(current_user: dict = Depends(get_current_user)):
    all_questions = repo.list_questions()
    grouped = {}
    for q in all_questions:
        sk = q["skill_name"]
        grouped.setdefault(sk, {"skill_name": sk, "difficulties": {}, "total_questions": 0})
        diff = q["difficulty"]
        grouped[sk]["difficulties"][diff] = grouped[sk]["difficulties"].get(diff, 0) + 1
        grouped[sk]["total_questions"] += 1
    return {
        "available_skills": sorted(grouped.values(), key=lambda x: x["skill_name"]),
        "ai_evaluation_mode": "live" if ai_service.is_live else "demo",
    }


@router.post("/start")
def start_assessment(payload: AssessmentStartRequest, current_user: dict = Depends(get_current_user)):
    questions = repo.list_questions(payload.skill_name, payload.difficulty)
    if not questions:
        questions = repo.list_questions(payload.skill_name)
    if not questions:
        raise HTTPException(
            status_code=404,
            detail=f"No assessment questions found for '{payload.skill_name}'.",
        )

    prior = [r for r in repo.list_assessment_results(current_user["id"]) if r["skill_name"].lower() == payload.skill_name.lower()]
    is_re = payload.is_reassessment or len(prior) > 0

    assessment = repo.create_assessment(current_user["id"], payload.skill_name, payload.difficulty, is_re)
    client_questions = [
        {
            "id": q["id"],
            "skill_name": q["skill_name"],
            "difficulty": q["difficulty"],
            "question_type": q["question_type"],
            "prompt": q["prompt"],
            "options": q.get("options") or [],
            "max_points": q.get("max_points", 10),
        }
        for q in questions
    ]
    return {
        "assessment": assessment,
        "questions": client_questions,
        "ai_evaluation_mode": "live" if ai_service.is_live else "demo",
    }


@router.post("/submit")
def submit_assessment(payload: AssessmentSubmitRequest, current_user: dict = Depends(get_current_user)):
    assessment = repo.get_assessment(payload.assessment_id, current_user["id"])
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    if assessment.get("status") == "completed":
        raise HTTPException(status_code=400, detail="This assessment has already been submitted.")

    questions_map = {q["id"]: q for q in repo.list_questions()}
    total_score = 0.0
    max_score = 0.0
    answer_results = []
    modes_used = set()

    for ans in payload.answers:
        q = questions_map.get(ans.question_id)
        if not q:
            continue
        is_correct, points, feedback, eval_mode = evaluate_answer(q, ans.answer_text)
        modes_used.add(eval_mode)
        q_max = float(q.get("max_points", 10))
        total_score += points
        max_score += q_max

        saved_ans = repo.save_assessment_answer(
            {
                "assessment_id": assessment["id"],
                "question_id": q["id"],
                "student_id": current_user["id"],
                "answer_text": ans.answer_text,
                "is_correct": is_correct,
                "points_awarded": points,
                "feedback": feedback,
                "evaluation_mode": eval_mode,
            }
        )
        answer_results.append({**saved_ans, "prompt": q["prompt"], "question_type": q["question_type"], "max_points": q_max})

    if max_score == 0:
        raise HTTPException(status_code=400, detail="No valid questions were submitted.")

    percentage = round((total_score / max_score) * 100.0, 1)
    overall_mode = "ai_rubric" if "ai_rubric" in modes_used else ("demo_rubric" if "demo_rubric" in modes_used else "objective")

    feedback_summary = (
        f"Scored {round(total_score, 1)} / {round(max_score, 1)} ({percentage}%) on {assessment['skill_name']} ({assessment['difficulty']}). "
    )
    if overall_mode == "demo_rubric":
        feedback_summary += "Written answers used transparent Demo Rubric evaluation (simulated)."
    elif overall_mode == "ai_rubric":
        feedback_summary += "Written answers evaluated by live AI rubric grading."
    else:
        feedback_summary += "All questions graded objectively."

    repo.complete_assessment(assessment["id"])
    result = repo.save_assessment_result(
        {
            "assessment_id": assessment["id"],
            "student_id": current_user["id"],
            "skill_name": assessment["skill_name"],
            "difficulty": assessment["difficulty"],
            "total_score": round(total_score, 2),
            "max_score": round(max_score, 2),
            "percentage": percentage,
            "feedback_summary": feedback_summary,
            "evaluation_mode": overall_mode,
        }
    )

    catalog_match = next((s for s in repo.list_catalog_skills() if s["name"].lower() == assessment["skill_name"].lower()), None)
    passed_quiz = percentage >= 75.0
    validated_prof = compute_validated_proficiency(assessment["difficulty"], percentage)
    if passed_quiz:
        repo.upsert_student_skill(
            current_user["id"],
            {
                "skill_name": assessment["skill_name"],
                "skill_id": catalog_match["id"] if catalog_match else None,
                "category": catalog_match["category"] if catalog_match else "Programming",
                "proficiency": validated_prof,
                "evidence_source": "Assessment-validated",
                "validation_status": "Assessment-validated",
                "validated_score": percentage,
                "assessment_date": utc_now_iso(),
            },
        )
        updated_status = "Assessment-validated"
    else:
        updated_status = "Not Verified"

    record_assessment_activity(current_user["id"], result["id"])

    return {
        "result": result,
        "answers": answer_results,
        "updated_skill_status": updated_status,
        "validated_proficiency": validated_prof if passed_quiz else None,
    }


@router.get("/history")
def assessment_history(current_user: dict = Depends(get_current_user)):
    return {
        "results": repo.list_assessment_results(current_user["id"]),
        "attempts": repo.list_unified_attempts(current_user["id"]),
        "coding_submissions": repo.list_coding_submissions(current_user["id"]),
    }


# =====================================================================
# Upgraded Assessment Dashboard & Categories
# =====================================================================
@router.get("/categories")
def get_assessment_categories(current_user: dict = Depends(get_current_user)):
    student_id = current_user["id"]
    attempts = repo.list_unified_attempts(student_id)
    coding_qs = repo.list_coding_questions()
    comm_qs = repo.list_communication_questions()
    voice_qs = repo.list_voice_questions()
    quiz_results = repo.list_assessment_results(student_id)

    def _cat_stats(cat_key: str):
        cat_atts = [a for a in attempts if a["category"] == cat_key]
        if not cat_atts:
            return {"previous_score": None, "attempts_count": 0, "completion_status": "Not Started", "last_completed_at": None}
        latest = cat_atts[0]
        return {
            "previous_score": float(latest["percentage"]),
            "attempts_count": len(cat_atts),
            "completion_status": "Completed",
            "last_completed_at": latest["completed_at"],
        }

    coding_stats = _cat_stats("coding")
    written_stats = _cat_stats("written_communication")
    voice_stats = _cat_stats("voice_communication")

    categories = [
        {
            "key": "coding",
            "title": "Real-World Coding Assessment",
            "description": "Solve practical programming, debugging, SQL, and REST API challenges in a Monaco IDE with visible and hidden test cases.",
            "skills_evaluated": ["Python", "JavaScript", "Java", "C/C++", "Data Structures & Algorithms", "SQL", "REST APIs"],
            "difficulty_levels": ["Beginner", "Intermediate"],
            "estimated_duration": "15-30 mins per challenge",
            "available_count": len(coding_qs),
            "route": "/assessment/coding",
            "mode_label": "Isolated Sandbox" if settings.is_code_sandbox_configured else "Demo Mode (No Execution Sandbox)",
            **coding_stats,
        },
        {
            "key": "written_communication",
            "title": "Communication Assessment",
            "description": "Practice recruiter replies, project descriptions, workplace scenarios, and technical explanations evaluated on clarity and structure.",
            "skills_evaluated": ["Written Communication", "Technical Explanation", "Logical Organization", "Professional Tone"],
            "difficulty_levels": ["Beginner", "Intermediate"],
            "estimated_duration": "8-12 mins per task",
            "available_count": len(comm_qs),
            "route": "/assessment/communication",
            "mode_label": "Live AI Rubric" if ai_service.is_live else "Demo Rubric (Simulated)",
            **written_stats,
        },
        {
            "key": "voice_communication",
            "title": "Voice-Based Communication Assessment",
            "description": "Record spoken answers for self-introductions, interviews, technical speaking, and workplace updates with editable transcripts and feedback.",
            "skills_evaluated": ["Speech Intelligibility", "Answer Organization", "Fluency", "Idea Explanation"],
            "difficulty_levels": ["Beginner", "Intermediate"],
            "estimated_duration": "5-8 mins per prompt",
            "available_count": len(voice_qs),
            "route": "/assessment/voice",
            "mode_label": "Live AI Rubric" if ai_service.is_live else "Demo Rubric (Simulated)",
            **voice_stats,
        },
    ]

    completed_categories = sum(1 for c in categories if c["completion_status"] == "Completed")
    return {
        "categories": categories,
        "performance_summary": {
            "completed_categories": completed_categories,
            "total_categories": 3,
            "total_attempts": len(attempts) + len(quiz_results),
            "coding_score": coding_stats["previous_score"],
            "written_communication_score": written_stats["previous_score"],
            "voice_communication_score": voice_stats["previous_score"],
            "sandbox_configured": settings.is_code_sandbox_configured,
            "ai_configured": ai_service.is_live,
        },
    }


# =====================================================================
# Real-World Coding Assessment Endpoints
# =====================================================================
@router.get("/coding/questions")
def list_coding_questions(
    language: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    questions = repo.list_coding_questions(language=language, category=category, difficulty=difficulty)
    subs = repo.list_coding_submissions(current_user["id"])
    best_by_q: Dict[str, float] = {}
    for s in subs:
        if s.get("is_final_submit"):
            qid = s["question_id"]
            best_by_q[qid] = max(best_by_q.get(qid, 0.0), float(s.get("score", 0.0)))

    enriched = [{**_sanitize_coding_question_for_student(q), "best_score": best_by_q.get(q["id"])} for q in questions]
    return {
        "questions": enriched,
        "sandbox_mode": "isolated_sandbox" if settings.is_code_sandbox_configured else "demo_no_sandbox",
    }


@router.get("/coding/questions/{question_id}")
def get_coding_question_detail(question_id: str, current_user: dict = Depends(get_current_user)):
    q = repo.get_coding_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Coding challenge not found.")
    visible_tcs = repo.list_coding_test_cases(question_id, include_hidden=False)
    all_tcs = repo.list_coding_test_cases(question_id, include_hidden=True)
    subs = repo.list_coding_submissions(current_user["id"], question_id=question_id)
    return {
        "question": _sanitize_coding_question_for_student(q),
        "visible_test_cases": visible_tcs,
        "total_test_cases_count": len(all_tcs),
        "hidden_test_cases_count": max(0, len(all_tcs) - len(visible_tcs)),
        "submissions": subs,
        "sandbox_mode": "isolated_sandbox" if settings.is_code_sandbox_configured else "demo_no_sandbox",
    }


@router.post("/coding/run")
def run_coding_sample_tests(payload: CodingRunOrSubmitRequest, current_user: dict = Depends(get_current_user)):
    q = repo.get_coding_question(payload.question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Coding challenge not found.")
    visible_tcs = repo.list_coding_test_cases(payload.question_id, include_hidden=False)
    if not visible_tcs:
        visible_tcs = [{"input_data": "", "expected_output": "", "is_hidden": False}]

    eval_out = evaluate_coding_submission(q, visible_tcs, payload.language, payload.source_code, is_final_submit=False)
    sub = repo.save_coding_submission(
        {
            "student_id": current_user["id"],
            "question_id": q["id"],
            "language": payload.language,
            "source_code": payload.source_code,
            "is_final_submit": False,
            "execution_mode": eval_out["execution_mode"],
            "passed_count": eval_out["passed_count"],
            "total_count": eval_out["total_count"],
            "pass_percentage": eval_out["pass_percentage"] or 0.0,
            "score": eval_out["score"],
            "status": eval_out["status"],
            "test_results": eval_out["test_results"],
            "ai_feedback": eval_out["ai_feedback"],
        }
    )
    return {**eval_out, "submission": sub}


@router.post("/coding/submit")
def submit_coding_solution(payload: CodingRunOrSubmitRequest, current_user: dict = Depends(get_current_user)):
    q = repo.get_coding_question(payload.question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Coding challenge not found.")
    all_tcs = repo.list_coding_test_cases(payload.question_id, include_hidden=True)
    if not all_tcs:
        all_tcs = [{"input_data": "", "expected_output": "", "is_hidden": False}]

    eval_out = evaluate_coding_submission(q, all_tcs, payload.language, payload.source_code, is_final_submit=True)
    sub = repo.save_coding_submission(
        {
            "student_id": current_user["id"],
            "question_id": q["id"],
            "language": payload.language,
            "source_code": payload.source_code,
            "is_final_submit": True,
            "execution_mode": eval_out["execution_mode"],
            "passed_count": eval_out["passed_count"],
            "total_count": eval_out["total_count"],
            "pass_percentage": eval_out["pass_percentage"] or 0.0,
            "score": eval_out["score"],
            "status": eval_out["status"],
            "test_results": eval_out["test_results"],
            "ai_feedback": eval_out["ai_feedback"],
        }
    )

    # Determine skills actually demonstrated by this challenge + selected language
    skills_to_update: List[tuple] = []
    if payload.language in LANGUAGE_TO_SKILL:
        skills_to_update.append(LANGUAGE_TO_SKILL[payload.language])

    catalog_lookup = {s["name"].lower(): s for s in repo.list_catalog_skills()}
    for sk_name in q.get("skills_evaluated") or []:
        if not any(s[0].lower() == sk_name.lower() for s in skills_to_update):
            cat_info = catalog_lookup.get(sk_name.lower())
            skills_to_update.append((sk_name, cat_info["category"] if cat_info else "Computer Science"))

    # Recommend next challenges (sanitized)
    other_challenges = [
        {"id": c["id"], "title": c["title"], "difficulty": c["difficulty"], "category": c["category"]}
        for c in repo.list_coding_questions()
        if c["id"] != q["id"]
    ][:3]

    skill_evidences = []
    skills_demonstrated = []
    tests_executed = bool(eval_out["tests_executed"])
    prof_level = compute_validated_proficiency(q["difficulty"], eval_out["score"]) if tests_executed else "Beginner"
    for sk_name, sk_cat in skills_to_update:
        if tests_executed:
            is_val = _update_skill_from_evidence(
                current_user["id"],
                sk_name,
                sk_cat,
                q["difficulty"],
                eval_out["score"],
                f"Coding challenge '{q['title']}' in {payload.language} ({eval_out['passed_count']}/{eval_out['total_count']} tests executed, {eval_out['execution_mode']}).",
            )
        else:
            # Never mark a skill Assessment-validated when code was not executed
            is_val = False
            existing = repo.get_student_skill_by_name(current_user["id"], sk_name)
            if not existing:
                repo.upsert_student_skill(
                    current_user["id"],
                    {
                        "skill_name": sk_name,
                        "category": sk_cat,
                        "proficiency": "Beginner",
                        "practical_experience": f"Submitted code for '{q['title']}' in Demo Mode (sandbox not configured).",
                        "evidence_source": "Student-confirmed",
                        "validation_status": "Student-confirmed",
                    },
                )

        skill_evidences.append(
            {
                "student_id": current_user["id"],
                "skill_name": sk_name,
                "assessment_category": "coding",
                "proficiency_achieved": prof_level,
                "score_percentage": eval_out["score"],
                "evidence_note": (
                    f"{q['title']} ({payload.language}): {eval_out['pass_percentage']}% test cases passed."
                    if tests_executed
                    else f"{q['title']} ({payload.language}): Demo Mode (code not executed)."
                ),
                "validated_skill": is_val,
            }
        )
        skills_demonstrated.append({"skill_name": sk_name, "validated": is_val, "proficiency": prof_level})

    ai_fb = eval_out["ai_feedback"]
    saved_bundle = repo.save_unified_attempt(
        attempt_data={
            "student_id": current_user["id"],
            "category": "coding",
            "reference_id": sub["id"],
            "title": f"{q['title']} ({payload.language})",
            "difficulty": q["difficulty"],
            "status": "completed" if tests_executed else "demo_review",
            "score": eval_out["score"],
            "max_score": 100.0,
            "percentage": eval_out["score"],
            "execution_mode": eval_out["execution_mode"],
            "transcript_or_response": "",
            "consent_given": True,
        },
        eval_data={
            "student_id": current_user["id"],
            "category": "coding",
            "overall_score": eval_out["score"],
            "criteria_scores": {
                "Correctness": eval_out["pass_percentage"] or 0.0,
                "Code Quality": float(ai_fb.get("code_quality_score", 0.0)),
            },
            "evaluation_mode": eval_out["execution_mode"],
        },
        feedback_data={
            "student_id": current_user["id"],
            "strengths": ai_fb.get("strengths", []),
            "improvements": ai_fb.get("improvements", []),
            "improved_example": "",
            "recommended_exercises": ai_fb.get("suggested_concepts", []),
            "suggested_next": other_challenges,
            "summary": eval_out["execution_notice"],
        },
        skill_evidences=skill_evidences,
    )

    record_assessment_activity(current_user["id"], sub["id"])

    return {
        **eval_out,
        "submission": sub,
        "attempt_id": saved_bundle["attempt"]["id"],
        "skills_demonstrated": skills_demonstrated,
        "suggested_next_challenges": other_challenges,
    }


@router.get("/coding/results/{submission_id}")
def get_coding_result(submission_id: str, current_user: dict = Depends(get_current_user)):
    sub = repo.get_coding_submission(submission_id, current_user["id"])
    if not sub:
        raise HTTPException(status_code=404, detail="Coding submission not found.")
    q = repo.get_coding_question(sub["question_id"])
    return {"submission": sub, "question": _sanitize_coding_question_for_student(q) if q else None}


# =====================================================================
# Written Communication Assessment Endpoints
# =====================================================================
@router.get("/communication/questions")
def list_communication_questions(
    assessment_type: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    return {
        "questions": repo.list_communication_questions(assessment_type=assessment_type),
        "ai_evaluation_mode": "live" if ai_service.is_live else "demo",
    }


@router.post("/communication/submit")
def submit_communication_response(payload: CommunicationSubmitRequest, current_user: dict = Depends(get_current_user)):
    q = repo.get_communication_question(payload.question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Communication task not found.")

    eval_out, eval_mode = evaluate_written_communication(q, payload.response_text.strip())
    overall = float(eval_out["overall_score"])

    # ONLY update communication skill (never allow communication task to validate coding/database skills)
    comm_skill = "Problem Solving & Communication"
    is_val = _update_skill_from_evidence(
        current_user["id"],
        comm_skill,
        "Soft Skills",
        q["difficulty"],
        overall,
        f"Written communication task '{q['title']}' scored {overall}%.",
    )

    saved_bundle = repo.save_unified_attempt(
        attempt_data={
            "student_id": current_user["id"],
            "category": "written_communication",
            "reference_id": q["id"],
            "title": q["title"],
            "difficulty": q["difficulty"],
            "status": "completed",
            "score": overall,
            "max_score": 100.0,
            "percentage": overall,
            "execution_mode": eval_mode,
            "transcript_or_response": payload.response_text.strip(),
            "consent_given": True,
        },
        eval_data={
            "student_id": current_user["id"],
            "category": "written_communication",
            "overall_score": overall,
            "criteria_scores": eval_out["criteria_scores"],
            "evaluation_mode": eval_mode,
        },
        feedback_data={
            "student_id": current_user["id"],
            "strengths": eval_out["strengths"],
            "improvements": eval_out["improvements"],
            "improved_example": eval_out["improved_example"],
            "recommended_exercises": eval_out["recommended_exercises"],
            "suggested_next": [],
            "summary": eval_out["summary"],
        },
        skill_evidences=[
            {
                "student_id": current_user["id"],
                "skill_name": comm_skill,
                "assessment_category": "written_communication",
                "proficiency_achieved": compute_validated_proficiency(q["difficulty"], overall),
                "score_percentage": overall,
                "evidence_note": f"Written communication ({q['assessment_type']}): {overall}%",
                "validated_skill": is_val,
            }
        ],
    )

    record_assessment_activity(current_user["id"], saved_bundle["attempt"]["id"])

    return {
        "attempt_id": saved_bundle["attempt"]["id"],
        "question": q,
        "evaluation_mode": eval_mode,
        **eval_out,
    }


# =====================================================================
# Voice-Based Communication Assessment Endpoints
# =====================================================================
@router.get("/voice/questions")
def list_voice_questions(
    category: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    return {
        "questions": repo.list_voice_questions(category=category),
        "ai_evaluation_mode": "live" if ai_service.is_live else "demo",
    }


@router.post("/voice/submit")
def submit_voice_transcript(payload: VoiceSubmitRequest, current_user: dict = Depends(get_current_user)):
    if not payload.consent_to_evaluate:
        raise HTTPException(
            status_code=400,
            detail="Student consent is required to evaluate and store your spoken transcript.",
        )

    q = repo.get_voice_question(payload.question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Voice prompt not found.")

    eval_out, eval_mode = evaluate_voice_transcript(q, payload.transcript.strip(), payload.duration_seconds)
    overall = float(eval_out["overall_score"])

    # ONLY update communication skill (never unrelated technical skills)
    comm_skill = "Problem Solving & Communication"
    is_val = _update_skill_from_evidence(
        current_user["id"],
        comm_skill,
        "Soft Skills",
        q["difficulty"],
        overall,
        f"Voice communication '{q['title']}' scored {overall}%.",
    )

    saved_bundle = repo.save_unified_attempt(
        attempt_data={
            "student_id": current_user["id"],
            "category": "voice_communication",
            "reference_id": q["id"],
            "title": q["title"],
            "difficulty": q["difficulty"],
            "status": "completed",
            "score": overall,
            "max_score": 100.0,
            "percentage": overall,
            "execution_mode": eval_mode,
            "transcript_or_response": payload.transcript.strip(),
            "consent_given": True,
        },
        eval_data={
            "student_id": current_user["id"],
            "category": "voice_communication",
            "overall_score": overall,
            "criteria_scores": eval_out["criteria_scores"],
            "evaluation_mode": eval_mode,
        },
        feedback_data={
            "student_id": current_user["id"],
            "strengths": eval_out["strengths"],
            "improvements": eval_out["improvements"],
            "improved_example": eval_out["improved_example"],
            "recommended_exercises": [eval_out["next_practice_question"]],
            "suggested_next": [],
            "summary": eval_out["summary"],
        },
        skill_evidences=[
            {
                "student_id": current_user["id"],
                "skill_name": comm_skill,
                "assessment_category": "voice_communication",
                "proficiency_achieved": compute_validated_proficiency(q["difficulty"], overall),
                "score_percentage": overall,
                "evidence_note": f"Voice communication ({q['category']}): {overall}%",
                "validated_skill": is_val,
            }
        ],
    )

    record_assessment_activity(current_user["id"], saved_bundle["attempt"]["id"])

    return {
        "attempt_id": saved_bundle["attempt"]["id"],
        "question": q,
        "transcript": payload.transcript.strip(),
        "duration_seconds": payload.duration_seconds,
        "transcription_source": payload.transcription_source,
        "evaluation_mode": eval_mode,
        **eval_out,
    }


@router.delete("/attempts/{attempt_id}")
def delete_assessment_attempt(attempt_id: str, current_user: dict = Depends(get_current_user)):
    deleted = repo.delete_unified_attempt(attempt_id, current_user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Assessment record not found.")
    return {"deleted": True}


# =====================================================================
# Unified Assessment Results & Skill Performance
# =====================================================================
@router.get("/unified-results")
def get_unified_results(current_user: dict = Depends(get_current_user)):
    student_id = current_user["id"]
    attempts = repo.list_unified_attempts(student_id)
    evidences = repo.list_skill_evidence(student_id)
    student_skills = repo.list_student_skills(student_id)

    def _avg_and_latest(cat_key: str) -> Dict[str, Any]:
        cat_list = [a for a in attempts if a["category"] == cat_key]
        if not cat_list:
            return {"latest_score": None, "average_score": None, "attempts": 0}
        scores = [float(a["percentage"]) for a in cat_list]
        return {
            "latest_score": scores[0],
            "average_score": round(sum(scores) / len(scores), 1),
            "attempts": len(cat_list),
        }

    coding_summary = _avg_and_latest("coding")
    written_summary = _avg_and_latest("written_communication")
    voice_summary = _avg_and_latest("voice_communication")

    # Skills evaluated breakdown (latest evidence per skill)
    latest_by_skill: Dict[str, Dict[str, Any]] = {}
    for ev in evidences:
        sk = ev["skill_name"]
        if sk not in latest_by_skill:
            latest_by_skill[sk] = ev

    strong_areas = [
        {"skill_name": sk, "score": float(ev["score_percentage"]), "category": ev["assessment_category"]}
        for sk, ev in latest_by_skill.items()
        if float(ev["score_percentage"]) >= 75.0
    ]
    needs_improvement = [
        {"skill_name": sk, "score": float(ev["score_percentage"]), "category": ev["assessment_category"]}
        for sk, ev in latest_by_skill.items()
        if float(ev["score_percentage"]) < 75.0
    ]

    # Score trends chronologically
    trends = [
        {
            "label": f"{a['category'].replace('_', ' ').title()} ({a['completed_at'][:10]})",
            "category": a["category"],
            "title": a["title"],
            "score": float(a["percentage"]),
            "completed_at": a["completed_at"],
        }
        for a in reversed(attempts)
    ]

    # Recommended next assessments
    recommendations = []
    if coding_summary["attempts"] == 0:
        recommendations.append({"category": "coding", "title": "Complete your first Real-World Coding Challenge", "route": "/assessment/coding"})
    if written_summary["attempts"] == 0:
        recommendations.append({"category": "written_communication", "title": "Take a Written Communication task", "route": "/assessment/communication"})
    if voice_summary["attempts"] == 0:
        recommendations.append({"category": "voice_communication", "title": "Try a Voice-Based Communication prompt", "route": "/assessment/voice"})
    for item in needs_improvement[:2]:
        route = "/assessment/coding" if item["category"] == "coding" else (
            "/assessment/communication" if item["category"] == "written_communication" else "/assessment/voice"
        )
        recommendations.append(
            {"category": item["category"], "title": f"Strengthen {item['skill_name']} (last score {item['score']}%)", "route": route}
        )

    completed_tracks = sum(1 for s in (coding_summary, written_summary, voice_summary) if s["attempts"] > 0)

    return {
        "coding_score": coding_summary,
        "written_communication_score": written_summary,
        "voice_communication_score": voice_summary,
        "score_policy_note": "Category scores are kept strictly separate and never combined into a hiring or employability score.",
        "overall_progress": {
            "completed_tracks": completed_tracks,
            "total_tracks": 3,
            "total_attempts": len(attempts),
            "skills_evaluated_count": len(latest_by_skill),
        },
        "skills_evaluated": list(latest_by_skill.values()),
        "student_skills": student_skills,
        "strong_areas": strong_areas,
        "skills_needing_improvement": needs_improvement,
        "score_trends": trends,
        "recommended_next": recommendations,
        "attempts": attempts,
    }


@router.get("/skill-performance")
def get_skill_performance(current_user: dict = Depends(get_current_user)):
    evidences = repo.list_skill_evidence(current_user["id"])
    skills = repo.list_student_skills(current_user["id"])
    return {"skill_evidence": evidences, "student_skills": skills}


# =====================================================================
# 15-Question Adaptive Unique Skill Verification Test Endpoints
# =====================================================================
@router.post("/skill-test/start")
def start_skill_verification_test(
    payload: SkillVerificationStartRequest,
    current_user: dict = Depends(get_current_user),
):
    student_id = current_user["id"]
    skill_name = payload.skill_name.strip()
    catalog_match = next((c for c in repo.list_catalog_skills() if c["name"].lower() == skill_name.lower()), None)
    canonical_name = catalog_match["name"] if catalog_match else skill_name

    # Retrieve prior question history & completed attempts to prevent repeated questions on retakes
    prior_history = repo.list_student_question_history(student_id, canonical_name)
    completed_attempts = repo.list_completed_verification_attempts_with_answers(student_id, canonical_name)

    generated = generate_adaptive_15_question_test(
        skill_name=canonical_name,
        prior_history=prior_history,
        completed_attempts=completed_attempts,
    )

    existing_claim = repo.get_claimed_skill_by_name(student_id, canonical_name)
    # Ensure claimed skill record exists without marking Verified or adjusting test standard
    repo.upsert_claimed_skill(
        student_id,
        {
            "skill_id": catalog_match["id"] if catalog_match else None,
            "skill_name": canonical_name,
            "category": catalog_match["category"] if catalog_match else "Programming",
            "stated_proficiency": existing_claim.get("stated_proficiency", "Beginner") if existing_claim else "Beginner",
        },
        allow_status_update=False,
    )

    attempt = repo.create_verification_attempt(
        {
            "student_id": student_id,
            "skill_id": catalog_match["id"] if catalog_match else None,
            "skill_name": canonical_name,
            "stated_proficiency": "Standardized",
            "difficulty": "Standardized (5 Basic / 5 Int / 5 Adv)",
            "total_questions": len(generated["questions"]),
            "evaluation_mode": generated["generation_mode"],
            "questions_snapshot": generated["questions"],
        }
    )

    repo.record_student_question_history(
        student_id=student_id,
        attempt_id=attempt["id"],
        skill_name=canonical_name,
        entries=generated["history_entries"],
    )

    return {
        "attempt": {
            "id": attempt["id"],
            "skill_id": attempt.get("skill_id"),
            "skill_name": attempt["skill_name"],
            "assessment_standard": "Standardized (5 Basic, 5 Intermediate, 5 Advanced)",
            "status": attempt["status"],
            "total_questions": attempt["total_questions"],
            "passing_threshold": 75.0,
            "min_correct_required": 12,
            "attempt_number": generated["attempt_number"],
            "generation_mode": generated["generation_mode"],
            "mode_notice": generated["mode_notice"],
            "adaptive_focus": generated["adaptive_focus"],
            "started_at": attempt["started_at"],
        },
        "questions": sanitize_questions_for_student(generated["questions"]),
    }


@router.post("/skill-test/submit")
def submit_skill_verification_test(
    payload: SkillVerificationSubmitRequest,
    current_user: dict = Depends(get_current_user),
):
    student_id = current_user["id"]
    attempt = repo.get_verification_attempt(payload.attempt_id, student_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Verification test attempt not found.")
    if attempt.get("status") == "completed":
        raise HTTPException(status_code=400, detail="This verification test attempt has already been submitted.")

    questions_snapshot = attempt.get("questions_snapshot") or []
    submitted_answers = [a.model_dump() for a in payload.answers]

    eval_out = evaluate_verification_submission(
        questions_snapshot=questions_snapshot,
        submitted_answers=submitted_answers,
    )

    completed_attempt = repo.complete_verification_attempt(attempt["id"], student_id, eval_out)
    now_iso = completed_attempt.get("completed_at") if completed_attempt else utc_now_iso()
    skill_name = attempt["skill_name"]
    catalog_match = next((c for c in repo.list_catalog_skills() if c["name"].lower() == skill_name.lower()), None)
    skill_id = attempt.get("skill_id") or (catalog_match["id"] if catalog_match else None)
    category = catalog_match["category"] if catalog_match else "Programming"

    existing_claim = repo.get_claimed_skill_by_name(student_id, skill_name)
    # Update Claimed Skills record with verification status (Verified if >= 75%, else Not Verified)
    repo.upsert_claimed_skill(
        student_id,
        {
            "skill_id": skill_id,
            "skill_name": skill_name,
            "category": category,
            "stated_proficiency": existing_claim.get("stated_proficiency", "Beginner") if existing_claim else "Beginner",
            "verification_status": eval_out["verification_status"],
            "latest_attempt_id": attempt["id"],
            "latest_score": eval_out["score_percentage"],
            "correct_answers": eval_out["correct_answers"],
            "total_questions": eval_out["total_questions"],
            "last_assessed_at": now_iso,
        },
        allow_status_update=True,
    )

    # IMPORTANT: Only add/update Verified My Skills (student_skills) when score >= 75% (passed == True).
    my_skills_updated = False
    verified_skill_row = None
    if eval_out["passed"]:
        verified_skill_row = repo.upsert_student_skill(
            student_id,
            {
                "skill_id": skill_id,
                "skill_name": skill_name,
                "category": category,
                "proficiency": eval_out["validated_proficiency"] or "Intermediate",
                "practical_experience": f"Passed {skill_name} standardized 15-question verification test ({eval_out['correct_answers']}/{eval_out['total_questions']} = {eval_out['score_percentage']}%).",
                "evidence_source": "Assessment-validated",
                "validation_status": "Assessment-validated",
                "validated_score": eval_out["score_percentage"],
                "test_attempt_id": attempt["id"],
                "correct_answers": eval_out["correct_answers"],
                "total_questions": eval_out["total_questions"],
                "assessment_date": now_iso,
            },
        )
        my_skills_updated = True

    record_assessment_activity(student_id, attempt["id"])

    return {
        "attempt_id": attempt["id"],
        "skill_id": skill_id,
        "skill_name": skill_name,
        "assessment_standard": "Standardized (5 Basic, 5 Intermediate, 5 Advanced)",
        "total_questions": eval_out["total_questions"],
        "correct_answers": eval_out["correct_answers"],
        "incorrect_answers": eval_out["incorrect_answers"],
        "score_percentage": eval_out["score_percentage"],
        "passing_threshold": eval_out["passing_threshold"],
        "passed": eval_out["passed"],
        "pass_status": eval_out["pass_status"],
        "verification_status": eval_out["verification_status"],
        "validated_proficiency": eval_out["validated_proficiency"],
        "my_skills_updated": my_skills_updated,
        "verified_skill": verified_skill_row,
        "evaluation_mode": eval_out["evaluation_mode"],
        "level_breakdown": eval_out["level_breakdown"],
        "weak_concepts_identified": eval_out["weak_concepts_identified"],
        "assessment_date": now_iso,
        "question_results": eval_out["question_results"],
    }


@router.get("/skill-test/attempts")
def list_skill_verification_attempts(
    skill_name: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    attempts = repo.list_verification_attempts(current_user["id"], skill_name=skill_name)
    return {"attempts": attempts}


@router.get("/skill-test/attempts/{attempt_id}")
def get_skill_verification_attempt_detail(
    attempt_id: str,
    current_user: dict = Depends(get_current_user),
):
    attempt = repo.get_verification_attempt(attempt_id, current_user["id"])
    if not attempt:
        raise HTTPException(status_code=404, detail="Verification attempt not found.")
    if attempt.get("status") != "completed":
        # Never leak answers before submission
        return {
            "attempt": {
                "id": attempt["id"],
                "skill_name": attempt["skill_name"],
                "stated_proficiency": attempt["stated_proficiency"],
                "status": attempt["status"],
                "total_questions": attempt["total_questions"],
                "started_at": attempt["started_at"],
            },
            "questions": sanitize_questions_for_student(attempt.get("questions_snapshot") or []),
        }
    return {
        "attempt": {
            "id": attempt["id"],
            "skill_id": attempt.get("skill_id"),
            "skill_name": attempt["skill_name"],
            "stated_proficiency": attempt["stated_proficiency"],
            "status": attempt["status"],
            "total_questions": attempt["total_questions"],
            "correct_answers": attempt["correct_answers"],
            "incorrect_answers": attempt["incorrect_answers"],
            "score_percentage": attempt["score_percentage"],
            "passed": attempt["passed"],
            "pass_status": "PASSED" if attempt["passed"] else "FAILED",
            "verification_status": attempt["verification_status"],
            "evaluation_mode": attempt["evaluation_mode"],
            "started_at": attempt["started_at"],
            "completed_at": attempt["completed_at"],
            "question_results": attempt.get("answers_snapshot") or [],
        }
    }
