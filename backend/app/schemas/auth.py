from typing import List, Optional
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=180)
    password: str = Field(..., min_length=6, max_length=128)
    college: Optional[str] = Field(default="", max_length=180)
    education_level: str = Field(default="Undergraduate", max_length=80)
    course_branch: str = Field(default="Computer Science", max_length=120)
    # Note: role is NEVER accepted from public registration requests to prevent privilege escalation.


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=180)
    password: str = Field(..., min_length=1, max_length=128)


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    college: Optional[str] = Field(default=None, max_length=180)
    education_level: Optional[str] = Field(default=None, max_length=80)
    course_branch: Optional[str] = Field(default=None, max_length=120)
    interests: Optional[List[str]] = None
    career_goals: Optional[str] = Field(default=None, max_length=500)


class UserResponse(BaseModel):
    id: str
    full_name: str
    email: str
    role: str
    college: str = ""
    education_level: str
    course_branch: str
    selected_role_id: Optional[str] = None
    interests: List[str] = []
    career_goals: str = ""


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    mode: str
