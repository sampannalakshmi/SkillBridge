from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import (
    admin,
    assessments,
    auth,
    careers,
    chat,
    opportunities,
    progress,
    projects,
    roadmaps,
    skills,
)
from app.services.ai_service import ai_service
from app.services.job_sync_service import start_daily_scheduler, stop_daily_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_daily_scheduler()
    try:
        yield
    finally:
        stop_daily_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="SkillBridge — AI-Powered Skill Discovery and Career Guidance Platform (No Resume Upload).",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.FRONTEND_ORIGIN.split(",") if o.strip()]
if "http://localhost:5173" not in origins:
    origins.append("http://localhost:5173")
if "http://127.0.0.1:5173" not in origins:
    origins.append("http://127.0.0.1:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(skills.router)
app.include_router(assessments.router)
app.include_router(careers.router)
app.include_router(roadmaps.router)
app.include_router(projects.router)
app.include_router(progress.router)
app.include_router(opportunities.router)
app.include_router(opportunities.cron_router)
app.include_router(admin.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "database_mode": "supabase" if settings.is_supabase_configured else "demo_sqlite",
        "ai_mode": "live" if ai_service.is_live else "demo",
    }
