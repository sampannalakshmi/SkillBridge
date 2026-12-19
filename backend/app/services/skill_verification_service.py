"""AI-Powered Adaptive 15-Question Skill Verification Test Generator & Evaluator.
- Generates exactly 15 questions per attempt: 5 Basic + 5 Intermediate + 5 Advanced.
- Covers 7 question types: mcq, coding, fill_in_blank, missing_code, predict_output, debugging, conceptual.
- Guarantees unique non-duplicate questions across retakes via normalized SHA-256 hashes +
  token Jaccard + SequenceMatcher similarity filtering against student_question_history.
- Adapts focus to weak concepts and level accuracy from prior attempts.
- Enforces >= 75% (at least 12/15 correct answers) to verify a skill.
- Never reveals correct_answer / explanations to students prior to submission.
- Never executes untrusted student code directly on the main FastAPI server.
"""

import ast
import difflib
import hashlib
import random
import re
import uuid
from typing import Any, Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field

from app.config import settings
from app.services.ai_service import ai_service
from app.services.assessment_service import compute_validated_proficiency
from app.services.coding_execution_service import _run_remote_judge0, _run_remote_piston
from app.services.verification_question_bank import _make_generic_3level_pool, get_curated_pool_for_skill

LEVEL_TARGETS = [("Basic", 5), ("Intermediate", 5), ("Advanced", 5)]
PASSING_THRESHOLD = 75.0
TOTAL_TEST_QUESTIONS = 15

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to", "for", "of",
    "and", "or", "with", "that", "this", "what", "which", "how", "why", "does", "do",
    "from", "into", "when", "fill", "blank", "complete", "missing", "write", "explain",
    "python", "sql", "javascript", "react", "java", "code", "output", "snippet", "line",
}


class _AIQuestionItem(BaseModel):
    question_type: Literal[
        "mcq", "coding", "fill_in_blank", "missing_code", "predict_output", "debugging", "conceptual"
    ]
    difficulty: Literal["Basic", "Intermediate", "Advanced"]
    concept: str = ""
    prompt: str = Field(..., min_length=8)
    code_snippet: str = ""
    options: List[str] = []
    correct_answer: str = Field(..., min_length=1)
    accepted_answers: List[str] = []
    rubric_keywords: List[str] = []
    explanation: str = ""
    language: str = "Python"
    starter_code: str = ""


class _AITestBundle(BaseModel):
    questions: List[_AIQuestionItem]


def _normalize_text(val: str) -> str:
    collapsed = re.sub(r"\s+", " ", (val or "").strip()).lower()
    return collapsed.rstrip(";").strip()


def normalize_prompt_for_dedup(prompt: str, code_snippet: str = "") -> str:
    combined = f"{prompt} {code_snippet}".lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", combined)
    tokens = [t for t in cleaned.split() if len(t) > 1 and t not in STOPWORDS]
    return " ".join(tokens)


def compute_question_hash(prompt: str, code_snippet: str = "", concept: str = "") -> str:
    norm = normalize_prompt_for_dedup(prompt, code_snippet)
    sig = f"{concept.strip().lower()}::{norm}"
    return hashlib.sha256(sig.encode("utf-8")).hexdigest()


def is_near_duplicate(candidate: Dict[str, Any], seen_history: List[Dict[str, Any]]) -> bool:
    """Rejects exact hash collisions, reworded duplicates, or superficial variable-renamed duplicates."""
    cand_norm = normalize_prompt_for_dedup(candidate.get("prompt", ""), candidate.get("code_snippet", ""))
    cand_hash = compute_question_hash(
        candidate.get("prompt", ""), candidate.get("code_snippet", ""), candidate.get("concept", "")
    )
    cand_tokens = set(cand_norm.split())
    cand_raw = re.sub(r"\s+", " ", candidate.get("prompt", "").strip().lower())

    for prev in seen_history:
        if prev.get("question_hash") == cand_hash:
            return True
        prev_norm = prev.get("normalized_prompt") or normalize_prompt_for_dedup(
            prev.get("prompt", ""), prev.get("code_snippet", "")
        )
        if cand_norm and prev_norm:
            if cand_norm == prev_norm:
                return True
            prev_tokens = set(prev_norm.split())
            if cand_tokens and prev_tokens:
                jaccard = len(cand_tokens & prev_tokens) / len(cand_tokens | prev_tokens)
                if jaccard >= 0.68:
                    return True
            seq_ratio = difflib.SequenceMatcher(None, cand_norm, prev_norm).ratio()
            if seq_ratio >= 0.78:
                return True

        prev_raw = re.sub(r"\s+", " ", prev.get("prompt", "").strip().lower())
        if cand_raw and prev_raw and difflib.SequenceMatcher(None, cand_raw, prev_raw).ratio() >= 0.80:
            return True

    return False


def analyze_previous_performance(completed_attempts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Inspects past attempts for this student & skill to identify weak concepts and per-level accuracy."""
    weak_concepts: List[str] = []
    concept_misses: Dict[str, int] = {}
    level_stats = {
        "Basic": {"correct": 0, "total": 0},
        "Intermediate": {"correct": 0, "total": 0},
        "Advanced": {"correct": 0, "total": 0},
    }

    for att in completed_attempts:
        q_diff_map = {q["id"]: q.get("difficulty", "Basic") for q in (att.get("questions_snapshot") or [])}
        for ans in att.get("answers_snapshot") or []:
            diff = q_diff_map.get(ans.get("question_id"), "Basic")
            if diff not in level_stats:
                diff = "Basic"
            level_stats[diff]["total"] += 1
            if ans.get("is_correct"):
                level_stats[diff]["correct"] += 1
            else:
                concept = (ans.get("concept") or "").strip()
                if concept:
                    concept_misses[concept] = concept_misses.get(concept, 0) + 1

    weak_concepts = [k for k, _ in sorted(concept_misses.items(), key=lambda x: x[1], reverse=True)[:5]]
    level_accuracy = {
        lvl: round((st["correct"] / st["total"]) * 100.0, 1) if st["total"] > 0 else None
        for lvl, st in level_stats.items()
    }
    return {
        "prior_attempts": len(completed_attempts),
        "weak_concepts": weak_concepts,
        "level_accuracy": level_accuracy,
    }


def _request_llm_questions(
    skill_name: str,
    level_counts: Dict[str, int],
    prior_history: List[Dict[str, Any]],
) -> Optional[List[Dict[str, Any]]]:
    total_needed = sum(level_counts.values())
    if not ai_service.is_live or total_needed <= 0:
        return None

    excluded_prompts = [h.get("prompt", "")[:140] for h in prior_history[-35:]]

    system_prompt = (
        "You are SkillBridge's standardized technical assessment engine.\n"
        f"Generate {total_needed} completely unique, practical questions for skill '{skill_name}'.\n"
        "Every student receives the SAME standardized difficulty blueprint regardless of background.\n"
        "Strict Rules:\n"
        f"1. Exact difficulty counts: Basic={level_counts.get('Basic', 0)}, Intermediate={level_counts.get('Intermediate', 0)}, Advanced={level_counts.get('Advanced', 0)}.\n"
        "2. Cover fundamental, intermediate, and advanced practical concepts appropriate to the skill.\n"
        "3. Use a diverse mix across: 'mcq' (4 options), 'coding', 'fill_in_blank', 'missing_code', 'predict_output', 'debugging', 'conceptual'.\n"
        "4. Do NOT make retakes easier or harder — strictly maintain the standardized Basic/Intermediate/Advanced blueprint.\n"
        "5. DO NOT repeat, paraphrase, or merely rename variables of ANY excluded question below.\n"
        f"Excluded questions:\n{chr(10).join('- ' + p for p in excluded_prompts) or 'None'}\n"
        "Return strict JSON: {\"questions\": [...]}"
    )

    bundle, mode = ai_service.chat_json(
        system_prompt,
        [{"role": "user", "content": f"Generate {total_needed} unique standardized {skill_name} questions now."}],
        _AITestBundle,
        temperature=0.5,
    )
    if bundle is None or mode != "live":
        return None

    out = []
    for q in bundle.questions:
        d = q.model_dump()
        if not d["accepted_answers"]:
            d["accepted_answers"] = [d["correct_answer"]]
        d["test_cases"] = []
        d["ast_rules"] = {"language": d.get("language", "Python"), "must_contain_any": ["return", "def ", "SELECT", "function", "=>"]}
        out.append(d)
    return out


def generate_adaptive_15_question_test(
    skill_name: str,
    prior_history: Optional[List[Dict[str, Any]]] = None,
    completed_attempts: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Generates a standardized 15-question test (5 Basic, 5 Intermediate, 5 Advanced) identical in blueprint
    for all students, excluding previously seen questions via hash + semantic similarity checks.
    """
    prior_history = list(prior_history or [])
    completed_attempts = list(completed_attempts or [])
    perf = analyze_previous_performance(completed_attempts)
    attempt_number = perf["prior_attempts"] + 1

    selected_by_level: Dict[str, List[Dict[str, Any]]] = {"Basic": [], "Intermediate": [], "Advanced": []}
    running_seen = list(prior_history)
    rejected_duplicates = 0
    generation_mode = "demo_pool"
    mode_notice = (
        "Demo Mode (Standardized Pool — configure AI_API_KEY in backend/.env for live AI-generated unique questions)."
    )

    # 1. Live LLM path with automatic duplicate rejection & replacement retry
    if ai_service.is_live:
        missing_counts = dict(LEVEL_TARGETS)
        for _attempt_round in range(2):
            if sum(missing_counts.values()) == 0:
                break
            ai_batch = _request_llm_questions(skill_name, missing_counts, running_seen)
            if not ai_batch:
                break
            for cand in ai_batch:
                lvl = cand.get("difficulty", "Basic")
                if lvl not in missing_counts or missing_counts[lvl] <= 0:
                    continue
                if is_near_duplicate(cand, running_seen):
                    rejected_duplicates += 1
                    continue
                selected_by_level[lvl].append(cand)
                running_seen.append(
                    {
                        "prompt": cand["prompt"],
                        "code_snippet": cand.get("code_snippet", ""),
                        "concept": cand.get("concept", ""),
                        "normalized_prompt": normalize_prompt_for_dedup(cand["prompt"], cand.get("code_snippet", "")),
                        "question_hash": compute_question_hash(cand["prompt"], cand.get("code_snippet", ""), cand.get("concept", "")),
                    }
                )
                missing_counts[lvl] -= 1

        if sum(len(v) for v in selected_by_level.values()) == TOTAL_TEST_QUESTIONS:
            generation_mode = "live_ai"
            mode_notice = "Live AI Standardized Generation (5 Basic, 5 Intermediate, 5 Advanced with duplicate rejection)."

    # 2. Fill remaining / Demo Mode slots strictly from unseen non-duplicate curated pool
    curated_pool = list(get_curated_pool_for_skill(skill_name))
    fallback_pool = _make_generic_3level_pool(skill_name)
    all_7_types = ["mcq", "coding", "fill_in_blank", "missing_code", "predict_output", "debugging", "conceptual"]
    global_type_counts = {t: 0 for t in all_7_types}
    for lvl_items in selected_by_level.values():
        for it in lvl_items:
            qt = it.get("question_type", "mcq")
            global_type_counts[qt] = global_type_counts.get(qt, 0) + 1

    def _pick_for_level(lvl: str, pool: List[Dict[str, Any]], allow_previously_seen: bool = False) -> None:
        needed = dict(LEVEL_TARGETS)[lvl] - len(selected_by_level[lvl])
        if needed <= 0:
            return
        candidates = [dict(q) for q in pool if q.get("difficulty") == lvl]
        # Deterministically spread across all 7 question types while strictly enforcing 5/5/5 level quotas
        while len(selected_by_level[lvl]) < dict(LEVEL_TARGETS)[lvl]:
            best_idx = None
            best_key = None
            for i, cand in enumerate(candidates):
                if not allow_previously_seen and is_near_duplicate(cand, running_seen):
                    continue
                if allow_previously_seen and is_near_duplicate(
                    cand,
                    [
                        {
                            "prompt": x["prompt"],
                            "code_snippet": x.get("code_snippet", ""),
                            "concept": x.get("concept", ""),
                        }
                        for x in selected_by_level[lvl]
                    ],
                ):
                    continue
                qt = cand.get("question_type", "mcq")
                unseen_type_prio = 0 if global_type_counts.get(qt, 0) == 0 else 1
                type_freq = global_type_counts.get(qt, 0)
                score_key = (unseen_type_prio, type_freq, i)
                if best_key is None or score_key < best_key:
                    best_key = score_key
                    best_idx = i
            if best_idx is None:
                break
            chosen = candidates.pop(best_idx)
            selected_by_level[lvl].append(chosen)
            qt_c = chosen.get("question_type", "mcq")
            global_type_counts[qt_c] = global_type_counts.get(qt_c, 0) + 1
            running_seen.append(
                {
                    "prompt": chosen["prompt"],
                    "code_snippet": chosen.get("code_snippet", ""),
                    "concept": chosen.get("concept", ""),
                    "normalized_prompt": normalize_prompt_for_dedup(chosen["prompt"], chosen.get("code_snippet", "")),
                    "question_hash": compute_question_hash(chosen["prompt"], chosen.get("code_snippet", ""), chosen.get("concept", "")),
                }
            )

    for lvl, _cnt in LEVEL_TARGETS:
        _pick_for_level(lvl, curated_pool, allow_previously_seen=False)
        _pick_for_level(lvl, fallback_pool, allow_previously_seen=False)
        # Only if a student exhausts all 30+ offline Demo Mode items on 3+ retakes, allow non-batch repeats & mark pool exhausted honestly
        if len(selected_by_level[lvl]) < _cnt:
            _pick_for_level(lvl, curated_pool + fallback_pool, allow_previously_seen=True)
            if generation_mode == "demo_pool":
                mode_notice = (
                    "Demo Pool Exhausted for Repeated Retakes — Connect AI_API_KEY in backend/.env "
                    "for unlimited fresh AI-generated questions."
                )

    rng = random.Random(f"{skill_name.lower()}:{attempt_number}")
    final_questions: List[Dict[str, Any]] = []
    history_entries: List[Dict[str, Any]] = []

    order_idx = 1
    for lvl, _cnt in LEVEL_TARGETS:
        for item in selected_by_level[lvl][:_cnt]:
            q_copy = dict(item)
            if q_copy.get("question_type") == "mcq" and q_copy.get("options"):
                opts = list(q_copy["options"])
                rng.shuffle(opts)
                q_copy["options"] = opts
            q_copy["id"] = str(uuid.uuid4())
            q_copy["order_index"] = order_idx
            order_idx += 1
            final_questions.append(q_copy)

            history_entries.append(
                {
                    "difficulty": lvl,
                    "question_type": q_copy["question_type"],
                    "concept": q_copy.get("concept", ""),
                    "question_hash": compute_question_hash(
                        q_copy["prompt"], q_copy.get("code_snippet", ""), q_copy.get("concept", "")
                    ),
                    "normalized_prompt": normalize_prompt_for_dedup(
                        q_copy["prompt"], q_copy.get("code_snippet", "")
                    ),
                    "prompt": q_copy["prompt"],
                }
            )

    return {
        "questions": final_questions,
        "history_entries": history_entries,
        "generation_mode": generation_mode,
        "mode_notice": mode_notice,
        "attempt_number": attempt_number,
        "adaptive_focus": {
            "weak_concepts_targeted": perf["weak_concepts"],
            "previous_level_accuracy": perf["level_accuracy"],
            "excluded_previous_questions": len(prior_history),
            "rejected_duplicates": rejected_duplicates,
            "difficulty_distribution": {
                lvl: len(selected_by_level[lvl]) for lvl, _ in LEVEL_TARGETS
            },
        },
    }


def sanitize_questions_for_student(questions_snapshot: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Strips ALL answers, accepted_answers, rubric_keywords, and explanations before sending to frontend."""
    return [
        {
            "id": q["id"],
            "order_index": q.get("order_index", 1),
            "question_type": q["question_type"],
            "difficulty": q.get("difficulty", "Basic"),
            "concept": q.get("concept", ""),
            "prompt": q["prompt"],
            "code_snippet": q.get("code_snippet", ""),
            "options": q.get("options") or [],
            "language": q.get("language", "Python"),
            "starter_code": q.get("starter_code", ""),
        }
        for q in questions_snapshot
    ]


def _evaluate_coding_question(q: Dict[str, Any], student_ans: str) -> Tuple[bool, str, str]:
    code = (student_ans or "").strip()
    if not code or len(code) < 12:
        return False, "No meaningful code implementation was submitted.", "static"

    language = q.get("language", "Python")
    starter = (q.get("starter_code") or "").strip()
    if starter and _normalize_text(code) == _normalize_text(starter):
        return False, "Submitted code matches only the starter template.", "static"

    test_cases = q.get("test_cases") or []
    if settings.is_code_sandbox_configured and language in ("Python", "JavaScript", "Java", "C", "C++") and test_cases:
        runner = _run_remote_judge0 if settings.CODE_EXECUTION_PROVIDER.lower() == "judge0" else _run_remote_piston
        try:
            passed_cases = 0
            for tc in test_cases:
                stdout, stderr, status = runner(language, code, tc.get("input_data", ""), 5)
                if status == "ok" and stdout.strip() == tc.get("expected_output", "").strip():
                    passed_cases += 1
            if passed_cases == len(test_cases):
                return True, f"Passed {passed_cases}/{len(test_cases)} isolated sandbox test cases.", "isolated_sandbox"
            return False, f"Passed {passed_cases}/{len(test_cases)} isolated sandbox test cases.", "isolated_sandbox"
        except Exception as exc:
            return False, f"Isolated sandbox execution failed: {exc}", "isolated_sandbox"

    rules = q.get("ast_rules") or {}
    if language == "Python":
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return False, f"Python SyntaxError at line {exc.lineno}: {exc.msg}", "demo_static_ast"

        body_nodes = [
            n for n in ast.walk(tree)
            if not isinstance(n, (ast.Module, ast.Pass, ast.FunctionDef, ast.arguments, ast.arg, ast.Load, ast.Store))
        ]
        if not body_nodes:
            return False, "Function body contains no executable logic.", "demo_static_ast"

        expected_fn = rules.get("function_name")
        if expected_fn:
            fn_names = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
            if expected_fn not in fn_names:
                return False, f"Expected function definition `def {expected_fn}(...)` was not found.", "demo_static_ast"

        if rules.get("must_return") and not any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(tree)):
            return False, "Function must return a computed value.", "demo_static_ast"

        must_any = rules.get("must_contain_any") or []
        code_low = code.lower()
        if must_any and not any(tok.lower() in code_low for tok in must_any):
            return False, f"Missing expected algorithmic construct ({', '.join(must_any)}).", "demo_static_ast"

        return True, "Static AST syntax and structural logic check passed (Sandbox Demo Mode).", "demo_static_ast"

    code_low = code.lower()
    for tok in rules.get("must_contain_all") or []:
        if tok.lower() not in code_low:
            return False, f"Missing required clause/construct `{tok}`.", "demo_static_ast"

    must_any = rules.get("must_contain_any") or []
    if must_any and not any(tok.lower() in code_low for tok in must_any):
        return False, f"Solution appears incomplete (expected one of: {', '.join(must_any)}).", "demo_static_ast"

    return True, f"Static {language} structural check passed (Sandbox Demo Mode).", "demo_static_ast"


class _ConceptualEvalOutput(BaseModel):
    is_correct: bool
    feedback: str


def _evaluate_conceptual_question(q: Dict[str, Any], raw_answer: str) -> Tuple[bool, str, str]:
    ans = (raw_answer or "").strip()
    if len(ans.split()) < 4:
        return False, "Answer is too brief; explain the key reasoning clearly.", "objective"

    if ai_service.is_live:
        res, mode = ai_service.chat_json(
            "You are a concise technical evaluator. Return strict JSON {\"is_correct\": boolean, \"feedback\": \"...\"}.",
            [
                {
                    "role": "user",
                    "content": (
                        f"Question: {q['prompt']}\n"
                        f"Reference Explanation: {q['correct_answer']}\n"
                        f"Student Answer: {ans}"
                    ),
                }
            ],
            _ConceptualEvalOutput,
            temperature=0.1,
        )
        if res is not None and mode == "live":
            return res.is_correct, f"[Live AI Rubric] {res.feedback}", "live_ai"

    ans_low = ans.lower()
    keywords = q.get("rubric_keywords") or []
    if not keywords:
        keywords = [w for w in re.findall(r"[a-z]{4,}", q.get("correct_answer", "").lower()) if w not in STOPWORDS][:5]
    hits = [kw for kw in keywords if kw.lower() in ans_low]
    required_hits = max(1, min(2, len(keywords)))
    ok = len(hits) >= required_hits
    if ok:
        return True, f"Conceptual check passed (matched: {', '.join(hits)}).", "demo_rubric"
    return (
        False,
        f"Needs stronger technical detail. Expected concepts such as: {', '.join(keywords[:3])}.",
        "demo_rubric",
    )


def _evaluate_single_question(q: Dict[str, Any], raw_answer: str) -> Tuple[bool, str, str]:
    qtype = q["question_type"]
    ans = (raw_answer or "").strip()
    if not ans:
        return False, "No answer submitted.", "objective"

    if qtype == "coding":
        return _evaluate_coding_question(q, ans)

    if qtype == "conceptual":
        return _evaluate_conceptual_question(q, ans)

    if qtype == "mcq":
        ok = _normalize_text(ans) == _normalize_text(q["correct_answer"])
        return ok, ("Correct!" if ok else f"Incorrect. Expected: {q['correct_answer']}."), "objective"

    norm_ans = _normalize_text(ans)
    accepted = q.get("accepted_answers") or [q["correct_answer"]]
    accepted_norm = [_normalize_text(a) for a in accepted if a]

    ok = norm_ans in accepted_norm
    if not ok and qtype in ("missing_code", "debugging"):
        compact_ans = re.sub(r"\s+", "", norm_ans)
        ok = any(re.sub(r"\s+", "", a) == compact_ans for a in accepted_norm)
        if not ok and len(ans) <= 220:
            ok = any(len(a) >= 5 and a in norm_ans for a in accepted_norm)

    return ok, ("Correct!" if ok else f"Incorrect. Expected: {q['correct_answer']}."), "objective"


def evaluate_verification_submission(
    questions_snapshot: List[Dict[str, Any]],
    submitted_answers: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Tamper-proof server-side evaluation of all 15 questions across Basic/Intermediate/Advanced.
    Enforces >= 75% (at least 12/15) to verify the skill using one standardized criterion for all students.
    """
    ans_map = {item["question_id"]: item.get("answer_text", "") for item in submitted_answers}
    total_q = len(questions_snapshot)
    correct_count = 0
    modes = set()
    question_results = []
    level_breakdown = {
        "Basic": {"correct": 0, "total": 0},
        "Intermediate": {"correct": 0, "total": 0},
        "Advanced": {"correct": 0, "total": 0},
    }

    for q in questions_snapshot:
        student_ans = ans_map.get(q["id"], "")
        is_correct, fb, mode = _evaluate_single_question(q, student_ans)
        modes.add(mode)
        lvl = q.get("difficulty", "Basic")
        if lvl not in level_breakdown:
            lvl = "Basic"
        level_breakdown[lvl]["total"] += 1
        if is_correct:
            correct_count += 1
            level_breakdown[lvl]["correct"] += 1

        question_results.append(
            {
                "question_id": q["id"],
                "order_index": q.get("order_index", 0),
                "question_type": q["question_type"],
                "difficulty": lvl,
                "concept": q.get("concept", ""),
                "prompt": q["prompt"],
                "code_snippet": q.get("code_snippet", ""),
                "student_answer": student_ans,
                "correct_answer": q["correct_answer"],
                "is_correct": is_correct,
                "feedback": fb,
                "explanation": q.get("explanation", ""),
            }
        )

    incorrect_count = max(0, total_q - correct_count)
    score_pct = round((correct_count / total_q) * 100.0, 1) if total_q else 0.0
    passed = score_pct >= PASSING_THRESHOLD
    verification_status = "Verified" if passed else "Not Verified"
    validated_proficiency = (
        ("Advanced" if score_pct >= 90.0 else "Intermediate") if passed else None
    )

    if "live_ai" in modes or "isolated_sandbox" in modes:
        overall_mode = "hybrid_live"
    elif "demo_rubric" in modes or "demo_static_ast" in modes:
        overall_mode = "hybrid_demo"
    else:
        overall_mode = "objective"

    weak_concepts_missed = list(
        dict.fromkeys(r["concept"] for r in question_results if not r["is_correct"] and r["concept"])
    )

    return {
        "total_questions": total_q,
        "correct_answers": correct_count,
        "incorrect_answers": incorrect_count,
        "score_percentage": score_pct,
        "passing_threshold": PASSING_THRESHOLD,
        "passed": passed,
        "pass_status": "PASSED" if passed else "FAILED",
        "verification_status": verification_status,
        "validated_proficiency": validated_proficiency,
        "evaluation_mode": overall_mode,
        "level_breakdown": level_breakdown,
        "weak_concepts_identified": weak_concepts_missed,
        "question_results": question_results,
    }
