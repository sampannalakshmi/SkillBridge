import re
from typing import Any, Dict, List, Tuple

from app.schemas.assessments import WrittenEvaluationOutput
from app.services.ai_service import ai_service


STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "to", "of", "and",
    "or", "in", "on", "for", "with", "that", "this", "it", "as", "by", "from", "at",
    "if", "must", "mention", "explain", "answer", "should", "can", "use", "using",
}


def _extract_rubric_terms(rubric: str, reference: str) -> List[str]:
    text = f"{rubric} {reference}".lower()
    tokens = re.findall(r"[a-z0-9_+=<>-]+", text)
    terms = []
    for t in tokens:
        if len(t) >= 3 and t not in STOPWORDS and t not in terms:
            terms.append(t)
    return terms[:12]


def evaluate_answer(question: Dict[str, Any], answer_text: str) -> Tuple[bool, float, str, str]:
    """Evaluates a single answer.
    Returns (is_correct, points_awarded, feedback, evaluation_mode).
    Never executes untrusted student code on the server.
    """
    q_type = question["question_type"]
    max_points = float(question.get("max_points", 10))
    student_ans = answer_text.strip()

    if not student_ans:
        return False, 0.0, "No answer was submitted.", "objective"

    if q_type in ("mcq", "true_false"):
        expected = str(question.get("correct_answer", "")).strip()
        is_correct = student_ans.lower() == expected.lower()
        points = max_points if is_correct else 0.0
        explanation = question.get("explanation", "")
        feedback = (
            f"Correct! {explanation}".strip()
            if is_correct
            else f"Incorrect. Expected '{expected}'. {explanation}".strip()
        )
        return is_correct, points, feedback, "objective"

    # Written / conceptual coding questions: never execute student code
    rubric = question.get("rubric") or question.get("explanation") or ""
    reference = question.get("correct_answer") or ""

    if ai_service.is_live:
        system_prompt = (
            "You are an objective technical grader for SkillBridge. Grade the student's written/conceptual answer strictly "
            f"against the provided rubric out of {max_points} points.\n"
            "Return strict JSON: {\"points_awarded\": number, \"feedback\": \"...\", \"key_concepts_found\": [\"...\"], \"missing_concepts\": [\"...\"]}"
        )
        user_msg = (
            f"Question: {question['prompt']}\n"
            f"Rubric: {rubric}\n"
            f"Reference Answer: {reference}\n"
            f"Student Answer: {student_ans}"
        )
        result, mode = ai_service.chat_json(
            system_prompt,
            [{"role": "user", "content": user_msg}],
            WrittenEvaluationOutput,
            temperature=0.1,
        )
        if result is not None and mode == "live":
            clamped = max(0.0, min(max_points, float(result.points_awarded)))
            is_correct = clamped >= (0.6 * max_points)
            return is_correct, round(clamped, 2), f"[AI Rubric Evaluation] {result.feedback}", "ai_rubric"

    # Transparent Demo Rubric Evaluation
    key_terms = _extract_rubric_terms(rubric, reference)
    ans_low = student_ans.lower()

    # Exact short numeric/expression match shortcut for coding_concept
    if reference and reference.strip().lower() in ans_low and len(reference.strip()) <= 25:
        matched_terms = [reference.strip()]
        ratio = 0.85 if len(student_ans) > len(reference.strip()) + 5 else 0.7
    else:
        matched_terms = [t for t in key_terms if t in ans_low]
        denom = max(1, min(5, len(key_terms)))
        ratio = min(1.0, len(matched_terms) / denom)

    # Minimum effort guard
    if len(student_ans.split()) < 2 and reference.strip().lower() not in ans_low:
        ratio = min(ratio, 0.2)

    points = round(max_points * ratio, 2)
    is_correct = points >= (0.6 * max_points)
    explanation = question.get("explanation", "")
    feedback = (
        f"[Demo Rubric Evaluation — Simulated] Matched concepts: {', '.join(matched_terms) or 'none'}. "
        f"{explanation} (Connect AI_API_KEY for live LLM rubric grading.)"
    )
    return is_correct, points, feedback, "demo_rubric"


def compute_validated_proficiency(difficulty: str, percentage: float) -> str:
    if difficulty == "Advanced" and percentage >= 75:
        return "Advanced"
    if difficulty in ("Intermediate", "Advanced") and percentage >= 65:
        return "Intermediate"
    if difficulty == "Beginner" and percentage >= 85:
        return "Intermediate"
    return "Beginner"
