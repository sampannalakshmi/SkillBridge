from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class AdminSkillRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    category: Literal[
        "Programming",
        "Frontend",
        "Backend",
        "Databases",
        "Tools",
        "Computer Science",
        "Soft Skills",
    ]
    description: str = Field(default="", max_length=500)


class AdminJobRoleRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=5, max_length=600)
    experience_level: str = Field(default="Entry-Level / Intern", max_length=80)
    avg_learning_weeks: int = Field(default=12, ge=1, le=104)


class AdminRoleSkillRequest(BaseModel):
    role_id: str
    skill_name: str
    required_level: Literal["Beginner", "Intermediate", "Advanced"] = "Intermediate"
    weight: int = Field(default=2, ge=1, le=5)
    is_core: bool = True


class AdminQuestionRequest(BaseModel):
    skill_name: str
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    question_type: Literal["mcq", "true_false", "short_written", "coding_concept"] = "mcq"
    prompt: str = Field(..., min_length=5, max_length=1000)
    options: List[str] = []
    correct_answer: str = Field(default="", max_length=500)
    rubric: str = Field(default="", max_length=1000)
    explanation: str = Field(default="", max_length=1000)
    max_points: int = Field(default=10, ge=1, le=100)


class AdminCodingTestCaseInput(BaseModel):
    input_data: str = ""
    expected_output: str = ""
    is_hidden: bool = False
    explanation: str = ""
    weight: int = Field(default=1, ge=1, le=10)


class AdminCodingQuestionRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    category: str = Field(..., min_length=2, max_length=100)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    language_tags: List[str] = ["Python", "JavaScript", "Java", "C", "C++"]
    problem_statement: str = Field(..., min_length=10, max_length=4000)
    scenario: str = Field(default="", max_length=2000)
    requirements: str = Field(default="", max_length=2000)
    input_format: str = Field(default="", max_length=1000)
    output_format: str = Field(default="", max_length=1000)
    constraints: str = Field(default="", max_length=1000)
    sample_inputs: List[str] = []
    sample_outputs: List[str] = []
    expected_concepts: List[str] = []
    skills_evaluated: List[str] = []
    scoring_criteria: str = Field(default="", max_length=2000)
    starter_code: Dict[str, str] = {}
    reference_solutions: Dict[str, str] = {}
    admin_notes: str = Field(default="", max_length=2000)
    time_limit_seconds: int = Field(default=5, ge=1, le=30)
    test_cases: List[AdminCodingTestCaseInput] = []


class AdminCommunicationQuestionRequest(BaseModel):
    assessment_type: Literal["written", "situational", "technical_explanation"] = "written"
    title: str = Field(..., min_length=3, max_length=160)
    prompt: str = Field(..., min_length=10, max_length=3000)
    scenario_context: str = Field(default="", max_length=1000)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    estimated_minutes: int = Field(default=10, ge=2, le=60)
    skills_evaluated: List[str] = ["Problem Solving & Communication"]
    rubric: str = Field(default="", max_length=2000)
    sample_improved_response: str = Field(default="", max_length=3000)
    practice_exercises: List[str] = []


class AdminVoiceQuestionRequest(BaseModel):
    category: Literal[
        "Self Introduction",
        "Interview Practice",
        "Technical Speaking",
        "Workplace Communication",
    ] = "Self Introduction"
    title: str = Field(..., min_length=3, max_length=160)
    prompt: str = Field(..., min_length=10, max_length=3000)
    instructions: str = Field(
        default="Speak clearly at a steady pace. Review and edit your transcript before submitting.",
        max_length=1000,
    )
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    estimated_minutes: int = Field(default=5, ge=1, le=30)
    skills_evaluated: List[str] = ["Problem Solving & Communication"]
    rubric: str = Field(default="", max_length=2000)
    sample_improved_response: str = Field(default="", max_length=3000)
    next_practice_prompt: str = Field(default="", max_length=500)


class AdminResourceRequest(BaseModel):
    skill_name: str
    title: str = Field(..., min_length=2, max_length=200)
    resource_type: Literal["documentation", "video", "course", "practice"] = "documentation"
    url: str = Field(..., min_length=8, max_length=500)
    provider: str = Field(default="", max_length=120)


class AdminProjectRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: str = Field(..., min_length=5, max_length=800)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    skills_covered: List[str] = []
    target_roles: List[str] = []
    learning_outcomes: List[str] = []
    suggested_features: List[str] = []


class AdminOpportunityRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    company: str = Field(..., min_length=2, max_length=160)
    opportunity_type: Literal["Internship", "Full-Time", "Part-Time", "Apprenticeship"] = "Internship"
    role_category: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=5, max_length=1000)
    required_skills: List[str] = []
    location: str = Field(..., min_length=2, max_length=120)
    eligibility: str = Field(..., min_length=2, max_length=400)
    application_url: str = Field(default="", max_length=500)
    source_label: str = Field(default="Sample MVP Listing — Admin Added", max_length=160)
    is_sample: bool = True
