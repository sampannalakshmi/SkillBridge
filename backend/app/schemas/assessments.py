from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


# --- Existing Quiz Schemas (preserved for backward compatibility) ---
class AssessmentStartRequest(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=100)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    is_reassessment: bool = False


class AssessmentAnswerItem(BaseModel):
    question_id: str
    answer_text: str = Field(..., max_length=4000)


class AssessmentSubmitRequest(BaseModel):
    assessment_id: str
    answers: List[AssessmentAnswerItem] = Field(..., min_length=1)


class WrittenEvaluationOutput(BaseModel):
    points_awarded: float = Field(..., ge=0)
    feedback: str
    key_concepts_found: List[str] = []
    missing_concepts: List[str] = []


# --- New Coding Assessment Schemas ---
class CodingRunOrSubmitRequest(BaseModel):
    question_id: str
    language: Literal["Python", "JavaScript", "Java", "C", "C++", "SQL"]
    source_code: str = Field(..., min_length=1, max_length=30000)


class CodingAIFeedbackOutput(BaseModel):
    code_quality_score: float = Field(..., ge=0, le=100)
    problem_solving_feedback: str
    code_quality_feedback: str
    readability_notes: str
    efficiency_notes: str
    time_complexity: str
    space_complexity: str
    edge_case_handling: str
    strengths: List[str] = []
    improvements: List[str] = []
    suggested_concepts: List[str] = []


# --- New Written Communication Assessment Schemas ---
class CommunicationSubmitRequest(BaseModel):
    question_id: str
    response_text: str = Field(..., min_length=10, max_length=8000)


class CommunicationEvaluationOutput(BaseModel):
    overall_score: float = Field(..., ge=0, le=100)
    criteria_scores: Dict[str, float]
    strengths: List[str] = []
    improvements: List[str] = []
    improved_example: str
    recommended_exercises: List[str] = []
    summary: str


# --- New Voice Communication Assessment Schemas ---
class VoiceSubmitRequest(BaseModel):
    question_id: str
    transcript: str = Field(..., min_length=5, max_length=10000)
    duration_seconds: int = Field(default=0, ge=0, le=600)
    transcription_source: Literal["browser_speech_api", "manual_fallback", "edited_transcript"] = "browser_speech_api"
    consent_to_evaluate: bool = True


class VoiceEvaluationOutput(BaseModel):
    overall_score: float = Field(..., ge=0, le=100)
    criteria_scores: Dict[str, float]
    strengths: List[str] = []
    improvements: List[str] = []
    improved_example: str
    next_practice_question: str
    summary: str


# --- Standardized 15-Question Skill Verification Test Schemas ---
class SkillVerificationStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skill_name: str = Field(..., min_length=1, max_length=100)


class SkillVerificationAnswerItem(BaseModel):
    question_id: str
    answer_text: str = Field(default="", max_length=20000)


class SkillVerificationSubmitRequest(BaseModel):
    attempt_id: str
    answers: List[SkillVerificationAnswerItem] = Field(..., min_length=1, max_length=30)
