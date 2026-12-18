from fastapi import APIRouter, Depends, HTTPException, status

from app.config import settings
from app.database import hash_password, supabase_client, verify_password
from app.db_repo import repo
from app.dependencies import create_access_token, get_current_user
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserProfileUpdate, UserResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_user_response(row: dict) -> UserResponse:
    return UserResponse(
        id=row["id"],
        full_name=row["full_name"],
        email=row["email"],
        role=row["role"],
        college=row.get("college") or "",
        education_level=row.get("education_level") or "Undergraduate",
        course_branch=row.get("course_branch") or "Computer Science",
        selected_role_id=row.get("selected_role_id"),
        interests=row.get("interests") or [],
        career_goals=row.get("career_goals") or "",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    existing = repo.get_student_by_email(payload.email)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="An account with this email already exists.")

    if settings.is_supabase_configured and supabase_client is not None:
        try:
            sb_user = supabase_client.auth_signup(
                payload.email.lower(),
                payload.password,
                {"full_name": payload.full_name},
            )
            student = repo.create_student(
                {
                    "auth_user_id": sb_user["id"],
                    "full_name": payload.full_name,
                    "email": payload.email.lower(),
                    "college": payload.college or "",
                    "education_level": payload.education_level,
                    "course_branch": payload.course_branch,
                }
            )
            signin = supabase_client.auth_signin(payload.email.lower(), payload.password)
            return AuthResponse(
                access_token=signin["access_token"],
                user=_to_user_response(student),
                mode="supabase",
            )
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Supabase registration failed: {exc}")

    # Local persistent demo mode
    student = repo.create_student(
        {
            "full_name": payload.full_name,
            "email": payload.email.lower(),
            "password_hash": hash_password(payload.password),
            "college": payload.college or "",
            "education_level": payload.education_level,
            "course_branch": payload.course_branch,
        }
    )
    token = create_access_token(student["id"], student["email"], student["role"])
    return AuthResponse(access_token=token, user=_to_user_response(student), mode="demo")


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    if settings.is_supabase_configured and supabase_client is not None:
        try:
            signin = supabase_client.auth_signin(payload.email.lower(), payload.password)
            student = repo.get_student_by_email(payload.email.lower())
            if not student:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")
            return AuthResponse(
                access_token=signin["access_token"],
                user=_to_user_response(student),
                mode="supabase",
            )
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    user = repo.get_student_by_email(payload.email)
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    token = create_access_token(user["id"], user["email"], user["role"])
    return AuthResponse(access_token=token, user=_to_user_response(user), mode="demo")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    return _to_user_response(current_user)


@router.put("/me", response_model=UserResponse)
def update_me(payload: UserProfileUpdate, current_user: dict = Depends(get_current_user)):
    updated = repo.update_student(current_user["id"], payload.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Student not found.")
    return _to_user_response(updated)
