"""Written & Voice Communication Assessment Evaluation Service.
Evaluates clarity, organization, grammar, vocabulary, relevance, and technical explanation.
Never judges accent, dialect, personality, confidence, or employability.
"""

import re
from typing import Any, Dict, List, Tuple

from app.schemas.assessments import CommunicationEvaluationOutput, VoiceEvaluationOutput
from app.services.ai_service import ai_service

WRITTEN_CRITERIA = [
    "Clarity",
    "Grammar",
    "Vocabulary",
    "Sentence Structure",
    "Relevance",
    "Logical Organization",
    "Professional Tone",
    "Technical Concept Explanation",
]

VOICE_CRITERIA = [
    "Speech Clarity (Intelligibility)",
    "Answer Relevance",
    "Fluency",
    "Response Organization",
    "Vocabulary",
    "Grammar",
    "Idea Explanation",
    "Professional Language",
]

STOPWORDS = {
    "the", "and", "that", "with", "this", "from", "have", "your", "must", "should",
    "about", "into", "their", "what", "when", "where", "which", "will", "would", "could",
}


def _rubric_keyword_match(text: str, rubric: str) -> Tuple[float, List[str]]:
    tokens = re.findall(r"[a-z]{4,}", rubric.lower())
    keywords = []
    for t in tokens:
        if t not in STOPWORDS and t not in keywords:
            keywords.append(t)
    keywords = keywords[:14]
    low = text.lower()
    matched = [k for k in keywords if k in low]
    ratio = min(1.0, len(matched) / max(1, min(6, len(keywords))))
    return ratio, matched


def _basic_text_metrics(text: str) -> Dict[str, Any]:
    words = re.findall(r"\b\w+\b", text)
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    unique_words = {w.lower() for w in words}
    vocab_richness = len(unique_words) / max(1, len(words))
    avg_sent_len = len(words) / max(1, len(sentences))
    has_structure = len(sentences) >= 3 or "\n" in text
    has_polite_markers = any(
        w in text.lower() for w in ["thank", "please", "available", "regards", "hello", "hi", "team", "because", "example", "first", "next"]
    )
    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "vocab_richness": vocab_richness,
        "avg_sent_len": avg_sent_len,
        "has_structure": has_structure,
        "has_polite_markers": has_polite_markers,
    }


def evaluate_written_communication(question: Dict[str, Any], response_text: str) -> Tuple[Dict[str, Any], str]:
    """Evaluates written/situational/technical communication task."""
    if ai_service.is_live:
        system_prompt = (
            "You are an objective communication coach for SkillBridge. Evaluate the student's written response on a 0-100 scale "
            f"across these exact criteria: {', '.join(WRITTEN_CRITERIA)}.\n"
            "Rules: Do NOT infer personality or employability. Give fair, actionable feedback.\n"
            "Return strict JSON matching CommunicationEvaluationOutput."
        )
        user_msg = (
            f"Task Type: {question['assessment_type']}\n"
            f"Title: {question['title']}\n"
            f"Prompt: {question['prompt']}\n"
            f"Rubric: {question.get('rubric', '')}\n"
            f"Student Response:\n{response_text}"
        )
        res, mode = ai_service.chat_json(system_prompt, [{"role": "user", "content": user_msg}], CommunicationEvaluationOutput, temperature=0.2)
        if res is not None and mode == "live":
            return res.model_dump(), "ai_rubric"

    # Transparent Demo Rubric Evaluation
    metrics = _basic_text_metrics(response_text)
    rel_ratio, matched = _rubric_keyword_match(response_text, f"{question.get('rubric', '')} {question.get('prompt', '')}")

    wc = metrics["word_count"]
    length_score = 90.0 if 45 <= wc <= 250 else (75.0 if 25 <= wc < 45 or wc > 250 else 48.0)
    relevance_score = round(45.0 + rel_ratio * 55.0, 1)
    org_score = 84.0 if metrics["has_structure"] else 62.0
    vocab_score = round(min(94.0, 58.0 + metrics["vocab_richness"] * 50.0), 1)
    tone_score = 88.0 if metrics["has_polite_markers"] else 70.0
    grammar_score = 84.0 if metrics["sentence_count"] >= 2 and response_text[0].isupper() else 68.0
    sentence_score = 82.0 if 8 <= metrics["avg_sent_len"] <= 26 else 68.0
    tech_score = round((relevance_score * 0.6) + (org_score * 0.4), 1)

    criteria_scores = {
        "Clarity": round((length_score + org_score) / 2, 1),
        "Grammar": grammar_score,
        "Vocabulary": vocab_score,
        "Sentence Structure": sentence_score,
        "Relevance": relevance_score,
        "Logical Organization": org_score,
        "Professional Tone": tone_score,
        "Technical Concept Explanation": tech_score,
    }
    overall = round(sum(criteria_scores.values()) / len(criteria_scores), 1)

    strengths = []
    improvements = []
    if wc >= 45:
        strengths.append(f"Provided a well-developed response ({wc} words).")
    else:
        improvements.append("Expand your answer to 60-150 words with concrete context and an example.")
    if metrics["has_structure"]:
        strengths.append("Organized thoughts across multiple clear sentences/paragraphs.")
    else:
        improvements.append("Break your response into an opening, main point/example, and clear closing.")
    if matched:
        strengths.append(f"Addressed key task concepts ({', '.join(matched[:4])}).")
    if rel_ratio < 0.5:
        improvements.append("Tie your explanation more directly to the prompt's specific scenario and rubric.")

    return (
        {
            "overall_score": overall,
            "criteria_scores": criteria_scores,
            "strengths": strengths or ["Clear attempt addressing the prompt."],
            "improvements": improvements or ["Review sentence transitions for even sharper clarity."],
            "improved_example": question.get("sample_improved_response") or "",
            "recommended_exercises": question.get("practice_exercises") or ["Practice concise 120-word structured explanations."],
            "summary": f"Demo Rubric Evaluation (Simulated): Overall {overall}%. Connect AI_API_KEY for live LLM communication grading.",
        },
        "demo_rubric",
    )


def evaluate_voice_transcript(
    question: Dict[str, Any],
    transcript: str,
    duration_seconds: int = 0,
) -> Tuple[Dict[str, Any], str]:
    """Evaluates spoken communication based strictly on transcript intelligibility, relevance, fluency, and structure.
    Never judges accent, dialect, personality, confidence, or employability.
    """
    if ai_service.is_live:
        system_prompt = (
            "You are an objective spoken-communication coach for SkillBridge. Evaluate the student's spoken transcript on a 0-100 scale "
            f"across these exact criteria: {', '.join(VOICE_CRITERIA)}.\n"
            "ETHICAL RULES:\n"
            "- Evaluate pronunciation/clarity ONLY as intelligibility of the transcript, NEVER similarity to a specific accent or dialect.\n"
            "- NEVER infer personality, confidence, intelligence, or employability.\n"
            "Return strict JSON matching VoiceEvaluationOutput."
        )
        user_msg = (
            f"Category: {question['category']}\n"
            f"Title: {question['title']}\n"
            f"Prompt: {question['prompt']}\n"
            f"Rubric: {question.get('rubric', '')}\n"
            f"Duration: {duration_seconds} seconds\n"
            f"Transcript:\n{transcript}"
        )
        res, mode = ai_service.chat_json(system_prompt, [{"role": "user", "content": user_msg}], VoiceEvaluationOutput, temperature=0.2)
        if res is not None and mode == "live":
            return res.model_dump(), "ai_rubric"

    # Transparent Demo Rubric Evaluation
    metrics = _basic_text_metrics(transcript)
    rel_ratio, matched = _rubric_keyword_match(transcript, f"{question.get('rubric', '')} {question.get('prompt', '')}")
    wc = metrics["word_count"]

    filler_hits = len(re.findall(r"\b(?:um+|uh+|like|basically|actually)\b", transcript.lower()))
    fluency = max(55.0, min(92.0, 86.0 - filler_hits * 4.0 + (4.0 if wc >= 35 else -10.0)))
    intelligibility = 86.0 if wc >= 20 else 65.0
    relevance = round(48.0 + rel_ratio * 52.0, 1)
    org_score = 84.0 if metrics["has_structure"] else 64.0
    vocab_score = round(min(92.0, 56.0 + metrics["vocab_richness"] * 48.0), 1)
    grammar_score = 82.0 if metrics["sentence_count"] >= 2 else 68.0
    idea_score = round((relevance * 0.6) + (org_score * 0.4), 1)
    prof_lang = 86.0 if metrics["has_polite_markers"] else 72.0

    criteria_scores = {
        "Speech Clarity (Intelligibility)": round(intelligibility, 1),
        "Answer Relevance": relevance,
        "Fluency": round(fluency, 1),
        "Response Organization": org_score,
        "Vocabulary": vocab_score,
        "Grammar": grammar_score,
        "Idea Explanation": idea_score,
        "Professional Language": prof_lang,
    }
    overall = round(sum(criteria_scores.values()) / len(criteria_scores), 1)

    strengths = []
    improvements = []
    if wc >= 35:
        strengths.append(f"Spoke with sufficient detail ({wc} transcribed words).")
    else:
        improvements.append("Aim for a 45-75 second answer with one concrete example.")
    if matched:
        strengths.append(f"Covered relevant points ({', '.join(matched[:4])}).")
    else:
        improvements.append("Include specific details tied directly to the question prompt.")
    if filler_hits > 3:
        improvements.append(f"Detected {filler_hits} filler words ('um/uh/like'); pausing briefly helps phrasing.")

    return (
        {
            "overall_score": overall,
            "criteria_scores": criteria_scores,
            "strengths": strengths or ["Understandable spoken response addressing the prompt."],
            "improvements": improvements or ["Try structuring answers as Context → Action → Outcome."],
            "improved_example": question.get("sample_improved_response") or "",
            "next_practice_question": question.get("next_practice_prompt") or "Explain a technical problem you solved recently.",
            "summary": f"Demo Rubric Evaluation (Simulated): Overall {overall}% across intelligibility, relevance, fluency, and structure. Connect AI_API_KEY for live LLM feedback.",
        },
        "demo_rubric",
    )
