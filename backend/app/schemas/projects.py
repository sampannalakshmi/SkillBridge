from typing import Literal, Optional
from pydantic import BaseModel, Field


class ProjectCompleteRequest(BaseModel):
    project_id: str
    status: Literal["draft", "in_progress", "submitted", "completed"] = "completed"
    evidence_notes: str = Field(default="", max_length=1000)
    repo_or_demo_url: Optional[str] = Field(default="", max_length=300)
