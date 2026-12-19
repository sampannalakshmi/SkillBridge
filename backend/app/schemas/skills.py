from typing import List, Literal, Optional
from pydantic import BaseModel, Field


SkillCategory = Literal[
    "Programming",
    "Frontend",
    "Backend",
    "Databases",
    "Tools",
    "Computer Science",
    "Soft Skills",
]

ProficiencyLevel = Literal["Beginner", "Intermediate", "Advanced"]

ValidationStatus = Literal[
    "Self-reported",
    "Student-confirmed",
    "Assessment-validated",
    "Project-supported",
]


class SkillCreateRequest(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=100)
    category: SkillCategory = "Programming"
    proficiency: ProficiencyLevel = "Beginner"
    concepts_known: List[str] = []
    practical_experience: str = Field(default="", max_length=500)
    projects_evidence: str = Field(default="", max_length=500)
    evidence_source: Literal["Self-reported", "Student-confirmed", "Project-supported"] = "Self-reported"


class SkillUpdateRequest(BaseModel):
    category: Optional[SkillCategory] = None
    proficiency: Optional[ProficiencyLevel] = None
    concepts_known: Optional[List[str]] = None
    practical_experience: Optional[str] = Field(default=None, max_length=500)
    projects_evidence: Optional[str] = Field(default=None, max_length=500)
    evidence_source: Optional[Literal["Self-reported", "Student-confirmed", "Project-supported"]] = None


class ClaimSkillRequest(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=100)
    category: SkillCategory = "Programming"
    stated_proficiency: ProficiencyLevel = "Beginner"
    concepts_known: List[str] = []
    practical_experience: str = Field(default="", max_length=500)
    projects_evidence: str = Field(default="", max_length=500)
