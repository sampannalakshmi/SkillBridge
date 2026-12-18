"""Secure Coding Assessment Evaluation Service.
- Executes submitted code ONLY in a configured isolated remote sandbox (Piston or Judge0) with strict timeouts.
- NEVER executes untrusted student code directly inside the main FastAPI server.
- When no execution provider is configured, runs in clearly labelled Demo Mode without fabricating test-case passes.
- Uses AI (or deterministic static review when AI_API_KEY is unset) strictly for qualitative code-quality feedback.
"""

import ast
from typing import Any, Dict, List, Tuple

import httpx

from app.config import settings
from app.schemas.assessments import CodingAIFeedbackOutput
from app.services.ai_service import ai_service

PISTON_LANG_MAP = {
    "Python": ("python", "3.10.0"),
    "JavaScript": ("javascript", "18.15.0"),
    "Java": ("java", "15.0.2"),
    "C": ("c", "10.2.0"),
    "C++": ("cpp", "10.2.0"),
}

JUDGE0_LANG_ID = {
    "Python": 71,
    "JavaScript": 63,
    "Java": 62,
    "C": 50,
    "C++": 54,
}


def _run_remote_piston(language: str, source_code: str, stdin_data: str, time_limit: int = 5) -> Tuple[str, str, str]:
    lang_info = PISTON_LANG_MAP.get(language)
    if not lang_info:
        return "", f"Language '{language}' not supported by Piston runtime.", "unsupported"
    lang_name, version = lang_info
    base = settings.CODE_EXECUTION_API_URL.rstrip("/")
    endpoint = base if base.endswith("/execute") else f"{base}/execute"
    headers = {"Content-Type": "application/json"}
    if settings.CODE_EXECUTION_API_KEY:
        headers["Authorization"] = f"Bearer {settings.CODE_EXECUTION_API_KEY}"

    with httpx.Client(timeout=float(max(10, time_limit + 5))) as client:
        resp = client.post(
            endpoint,
            headers=headers,
            json={
                "language": lang_name,
                "version": version,
                "files": [{"content": source_code}],
                "stdin": stdin_data,
                "run_timeout": min(10000, max(1000, time_limit * 1000)),
                "compile_timeout": 10000,
                "run_memory_limit": 128 * 1024 * 1024,
            },
        )
        resp.raise_for_status()
        data = resp.json()
    run = data.get("run", {})
    compile_err = (data.get("compile") or {}).get("stderr", "")
    stderr = compile_err or run.get("stderr", "")
    stdout = (run.get("stdout") or "").strip()
    status = "ok" if run.get("code", 0) == 0 and not stderr else "runtime_error"
    return stdout, stderr.strip(), status


def _run_remote_judge0(language: str, source_code: str, stdin_data: str, time_limit: int = 5) -> Tuple[str, str, str]:
    lang_id = JUDGE0_LANG_ID.get(language)
    if not lang_id:
        return "", f"Language '{language}' not supported by Judge0 runtime.", "unsupported"
    base = settings.CODE_EXECUTION_API_URL.rstrip("/")
    headers = {"Content-Type": "application/json"}
    if settings.CODE_EXECUTION_API_KEY:
        headers["X-RapidAPI-Key"] = settings.CODE_EXECUTION_API_KEY

    with httpx.Client(timeout=float(max(15, time_limit + 10))) as client:
        resp = client.post(
            f"{base}/submissions?base64_encoded=false&wait=true",
            headers=headers,
            json={
                "language_id": lang_id,
                "source_code": source_code,
                "stdin": stdin_data,
                "cpu_time_limit": float(min(10, max(1, time_limit))),
                "memory_limit": 128000,
            },
        )
        resp.raise_for_status()
        data = resp.json()
    stdout = (data.get("stdout") or "").strip()
    stderr = (data.get("compile_output") or data.get("stderr") or "").strip()
    status_id = (data.get("status") or {}).get("id", 3)
    return stdout, stderr, "ok" if status_id == 3 else "runtime_error"


def _static_syntax_check(language: str, source_code: str) -> Tuple[bool, str]:
    code = source_code.strip()
    if not code:
        return False, "Submitted code is empty."

    if language == "Python":
        try:
            ast.parse(code)
            return True, "Python AST syntax valid."
        except SyntaxError as exc:
            return False, f"Python SyntaxError at line {exc.lineno}: {exc.msg}"

    if language in ("JavaScript", "Java", "C", "C++"):
        if code.count("{") != code.count("}"):
            return False, "Mismatched curly braces '{' and '}'."
        if code.count("(") != code.count(")"):
            return False, "Mismatched parentheses '(' and ')'."
        if len(code.splitlines()) < 2:
            return False, "Solution appears incomplete."
        return True, f"{language} syntax structure check passed."

    if language == "SQL":
        if "select" not in code.lower():
            return False, "SQL query must include a SELECT statement."
        return True, "SQL syntax structure check passed."

    return True, "Syntax structure check passed."


def _deterministic_qualitative_review(
    question: Dict[str, Any],
    language: str,
    source_code: str,
    syntax_ok: bool,
    syntax_msg: str,
    tests_executed: bool,
    passed_count: int,
    total_count: int,
    pass_pct: float,
) -> Dict[str, Any]:
    lines = [ln for ln in source_code.splitlines() if ln.strip() and not ln.strip().startswith(("#", "//", "--"))]
    low = source_code.lower()
    has_functions = any(k in low for k in ["def ", "function ", "class ", "public static"])
    has_edge_checks = any(k in low for k in ["if ", "else", "none", "null", "empty", "len(", "length"])
    has_nested_loops = low.count("for ") >= 2 or low.count("while ") >= 2

    quality_score = 0.0
    if syntax_ok:
        quality_score += 45.0
    if len(lines) >= 3:
        quality_score += 20.0
    if has_functions:
        quality_score += 15.0
    if has_edge_checks:
        quality_score += 15.0
    if not has_nested_loops:
        quality_score += 5.0
    quality_score = round(min(100.0, quality_score), 1)

    strengths = []
    improvements = []
    if syntax_ok:
        strengths.append(syntax_msg)
    else:
        improvements.append(syntax_msg)
    if has_functions:
        strengths.append("Organizes logic into dedicated functions/classes.")
    else:
        improvements.append("Extract core logic into reusable, well-named functions.")
    if has_edge_checks:
        strengths.append("Includes conditional checks for edge or boundary cases.")
    else:
        improvements.append("Add explicit checks for empty inputs, duplicates, or boundary values.")
    if len(lines) < 3:
        improvements.append("Implementation appears minimal; verify all problem requirements are handled.")

    if tests_executed:
        ps_feedback = f"Executed against {total_count} test case(s): {passed_count} passed, {total_count - passed_count} failed ({pass_pct}% correctness)."
    else:
        ps_feedback = (
            "Static review only (no isolated execution sandbox configured). "
            "Test cases were NOT executed, so runtime correctness cannot be confirmed."
        )

    return {
        "code_quality_score": quality_score,
        "problem_solving_feedback": ps_feedback,
        "code_quality_feedback": f"Evaluated {len(lines)} active line(s) of {language} code for structure, readability, and boundary checks.",
        "readability_notes": "Clean modular separation improves maintainability." if has_functions else "Consider splitting input parsing and core algorithm into separate functions.",
        "efficiency_notes": "Check whether nested loops can be replaced with a hash set/map for linear time." if has_nested_loops else "Control flow looks linear/concise.",
        "time_complexity": "Potentially O(n^2) if loops are nested; verify constraints." if has_nested_loops else "Appears O(n) or O(n log n) depending on sorting/lookups.",
        "space_complexity": "Uses auxiliary variables/collections proportional to input or output size.",
        "edge_case_handling": "Conditional boundary checks detected." if has_edge_checks else "No explicit boundary guards detected.",
        "strengths": strengths,
        "improvements": improvements,
        "suggested_concepts": list(question.get("expected_concepts") or [])[:4],
        "feedback_mode": "deterministic_demo",
    }


def evaluate_coding_submission(
    question: Dict[str, Any],
    test_cases: List[Dict[str, Any]],
    language: str,
    source_code: str,
    is_final_submit: bool = True,
) -> Dict[str, Any]:
    """Evaluates coding submission.
    - When CODE_EXECUTION_API_URL is configured: executes code in isolated remote sandbox and verifies stdout.
    - When NOT configured: runs in honest Demo Mode (NO fake test-case passes; tests_executed=False).
    """
    syntax_ok, syntax_msg = _static_syntax_check(language, source_code)
    test_results: List[Dict[str, Any]] = []
    total_count = len(test_cases)
    passed_count = 0
    failed_count = 0
    time_limit = int(question.get("time_limit_seconds") or 5)

    # Path 1: Real Isolated Remote Sandbox
    if settings.is_code_sandbox_configured and language != "SQL":
        execution_mode = "isolated_sandbox"
        tests_executed = True

        for idx, tc in enumerate(test_cases, start=1):
            is_hidden = bool(tc.get("is_hidden"))
            if not syntax_ok:
                failed_count += 1
                test_results.append(
                    {
                        "index": idx,
                        "is_hidden": is_hidden,
                        "passed": False,
                        "input_preview": "[Hidden Test Case]" if is_hidden else tc.get("input_data", ""),
                        "expected_preview": "[Hidden]" if is_hidden else tc.get("expected_output", ""),
                        "actual_output": "",
                        "error": syntax_msg,
                        "status": "syntax_error",
                    }
                )
                continue

            try:
                if settings.CODE_EXECUTION_PROVIDER.lower() == "judge0":
                    stdout, stderr, status = _run_remote_judge0(language, source_code, tc.get("input_data", ""), time_limit)
                else:
                    stdout, stderr, status = _run_remote_piston(language, source_code, tc.get("input_data", ""), time_limit)
                expected = (tc.get("expected_output") or "").strip()
                passed = (status == "ok") and (stdout.strip() == expected)
                if passed:
                    passed_count += 1
                else:
                    failed_count += 1
                test_results.append(
                    {
                        "index": idx,
                        "is_hidden": is_hidden,
                        "passed": passed,
                        "input_preview": "[Hidden Test Case]" if is_hidden else tc.get("input_data", ""),
                        "expected_preview": "[Hidden]" if is_hidden else expected,
                        "actual_output": "[Hidden]" if is_hidden else stdout,
                        "error": stderr if not is_hidden else ("Failed hidden test case." if not passed else ""),
                        "status": "passed" if passed else ("error" if stderr else "wrong_answer"),
                    }
                )
            except Exception as exc:
                failed_count += 1
                test_results.append(
                    {
                        "index": idx,
                        "is_hidden": is_hidden,
                        "passed": False,
                        "input_preview": "[Hidden Test Case]" if is_hidden else tc.get("input_data", ""),
                        "expected_preview": "[Hidden]" if is_hidden else tc.get("expected_output", ""),
                        "actual_output": "",
                        "error": f"Sandbox execution error: {exc}",
                        "status": "sandbox_error",
                    }
                )

        pass_pct = round((passed_count / total_count) * 100.0, 1) if total_count else 0.0
        execution_notice = f"Executed in isolated remote sandbox ({settings.CODE_EXECUTION_PROVIDER})."
    else:
        # Path 2: Honest Demo Mode (No execution provider configured -> NEVER fake passed test results)
        execution_mode = "demo_no_sandbox"
        tests_executed = False
        pass_pct = 0.0

        for idx, tc in enumerate(test_cases, start=1):
            is_hidden = bool(tc.get("is_hidden"))
            test_results.append(
                {
                    "index": idx,
                    "is_hidden": is_hidden,
                    "passed": None,
                    "input_preview": "[Hidden Test Case]" if is_hidden else tc.get("input_data", ""),
                    "expected_preview": "[Hidden]" if is_hidden else tc.get("expected_output", ""),
                    "actual_output": "Not executed (Demo Mode — configure CODE_EXECUTION_API_URL for live sandbox execution)",
                    "error": "" if syntax_ok else syntax_msg,
                    "status": "not_executed_demo" if syntax_ok else "syntax_error",
                }
            )
        execution_notice = (
            "Demo Mode (No Isolated Sandbox Configured): Your code was NOT executed on the server and test cases were NOT marked passed. "
            "Configure CODE_EXECUTION_API_URL (Piston or Judge0) for actual isolated test execution."
        )

    # Qualitative evaluation (AI if configured, otherwise deterministic static review)
    ai_feedback = _deterministic_qualitative_review(
        question, language, source_code, syntax_ok, syntax_msg, tests_executed, passed_count, total_count, pass_pct
    )

    if ai_service.is_live and is_final_submit:
        ref_sol = (question.get("reference_solutions") or {}).get(language, "")
        scoring_crit = question.get("scoring_criteria") or ""
        exec_fact = (
            f"ACTUAL SANDBOX EXECUTION CONFIRMED: {passed_count} passed, {failed_count} failed out of {total_count} test cases ({pass_pct}% correctness)."
            if tests_executed
            else "NO EXECUTION SANDBOX CONFIGURED: Tests were NOT executed (0 confirmed passes). Do NOT claim the code passed any test cases."
        )
        prompt = (
            f"Evaluate this student's {language} submission for '{question['title']}'.\n"
            f"Problem: {question['problem_statement']}\n"
            f"Scoring Criteria: {scoring_crit}\n"
            f"Backend-only Reference Solution (NEVER reveal to student):\n{ref_sol[:2000]}\n\n"
            f"Execution Facts: {exec_fact}\n"
            "Evaluate problem-solving approach, code structure, readability, efficiency, time/space complexity, edge-case handling, and improvements.\n"
            "CRITICAL: Never reveal the reference solution or hidden test cases, and never claim tests passed unless Execution Facts confirms it.\n"
            f"Student Code:\n{source_code[:4000]}"
        )
        res, mode = ai_service.chat_json(
            "You are a senior software engineer reviewing student code. Return strict JSON matching CodingAIFeedbackOutput.",
            [{"role": "user", "content": prompt}],
            CodingAIFeedbackOutput,
            temperature=0.2,
        )
        if res is not None and mode == "live":
            ai_feedback = {**res.model_dump(), "feedback_mode": "live_ai"}

    # Final score strictly grounded in execution when sandbox ran; in demo mode reflect code-quality review only (never claim 100% correctness)
    if tests_executed:
        final_score = round(min(100.0, (pass_pct * 0.8) + (float(ai_feedback["code_quality_score"]) * 0.2)), 1)
        status = "passed" if pass_pct >= 60.0 else "needs_improvement"
    else:
        final_score = 0.0
        status = "demo_not_executed"

    return {
        "execution_mode": execution_mode,
        "tests_executed": tests_executed,
        "execution_notice": execution_notice,
        "passed_count": passed_count,
        "failed_count": failed_count,
        "total_count": total_count,
        "pass_percentage": pass_pct if tests_executed else None,
        "score": final_score,
        "status": status,
        "test_results": test_results,
        "ai_feedback": ai_feedback,
    }
