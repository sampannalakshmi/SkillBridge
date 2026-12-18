from typing import Optional
from pydantic import BaseModel


class RoadmapGenerateRequest(BaseModel):
    role_id: Optional[str] = None


class RoadmapProgressUpdateRequest(BaseModel):
    module_id: str
    is_completed: bool
