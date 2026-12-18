from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ChatStartRequest(BaseModel):
    title: Optional[str] = Field(default="Skill Discovery Session", max_length=120)


class ChatMessageRequest(BaseModel):
    conversation_id: str
    message: str = Field(..., min_length=1, max_length=3000)


class DiscoveredSkillItem(BaseModel):
    skill_name: str
    category: Literal[
        "Programming",
        "Frontend",
        "Backend",
        "Databases",
        "Tools",
        "Computer Science",
        "Soft Skills",
    ] = "Programming"
    proficiency: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    concepts_known: List[str] = []
    practical_experience: str = ""
    projects_evidence: str = ""
    validation_status: Literal[
        "Self-reported",
        "Student-confirmed",
        "Assessment-validated",
        "Project-supported",
    ] = "Self-reported"


class DiscoveryProfileOutput(BaseModel):
    summary: str
    interests: List[str] = []
    career_goals: str = ""
    skills: List[DiscoveredSkillItem] = []


class GenerateProfileRequest(BaseModel):
    conversation_id: str
    save_to_profile: bool = True


class ChatMessageResponse(BaseModel):
    id: str
    conversation_id: str
    sender: str
    content: str
    metadata: Dict[str, Any] = {}
    created_at: str


class ChatTurnResponse(BaseModel):
    conversation_id: str
    ai_message: ChatMessageResponse
    covered_topics: List[str]
    coverage_percent: int
    mode: str
    ready_for_profile: bool
