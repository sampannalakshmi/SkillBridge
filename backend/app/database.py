import hashlib
import hmac
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import bcrypt
import httpx

from app.config import settings
from app.services.assessment_catalog import (
    CODING_QUESTIONS_CATALOG,
    COMMUNICATION_QUESTIONS_CATALOG,
    EMPTY_STARTER_TEMPLATES,
    VOICE_QUESTIONS_CATALOG,
)
from app.services.seed_catalog import (
    ASSESSMENT_QUESTIONS_CATALOG,
    JOB_ROLES_CATALOG,
    OPPORTUNITIES_CATALOG,
    PROJECTS_CATALOG,
    RESOURCES_CATALOG,
    SKILLS_CATALOG,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str) -> str:
    pw_bytes = password.encode("utf-8")[:72]
    return bcrypt.hashpw(pw_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        pw_bytes = password.encode("utf-8")[:72]
        return bcrypt.checkpw(pw_bytes, hashed.encode("utf-8"))
    except Exception:
        return False


class LocalSQLiteStore:
    """Persistent local SQLite store used when Supabase credentials are not configured."""

    def __init__(self, db_path: str):
        self.db_path = str(Path(db_path))
        self._init_schema()
        self._seed_catalog()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'student',
                    college TEXT DEFAULT '',
                    education_level TEXT NOT NULL DEFAULT 'Undergraduate',
                    course_branch TEXT NOT NULL DEFAULT 'Computer Science',
                    selected_role_id TEXT NULL,
                    interests TEXT NOT NULL DEFAULT '[]',
                    career_goals TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    title TEXT NOT NULL DEFAULT 'Skill Discovery Session',
                    status TEXT NOT NULL DEFAULT 'active',
                    covered_topics TEXT NOT NULL DEFAULT '[]',
                    turn_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    sender TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS skills (
                    id TEXT PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS student_skills (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    skill_id TEXT NULL,
                    skill_name TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Programming',
                    proficiency TEXT NOT NULL DEFAULT 'Beginner',
                    concepts_known TEXT NOT NULL DEFAULT '[]',
                    practical_experience TEXT DEFAULT '',
                    projects_evidence TEXT DEFAULT '',
                    evidence_source TEXT NOT NULL DEFAULT 'Self-reported',
                    validation_status TEXT NOT NULL DEFAULT 'Self-reported',
                    validated_score REAL NULL,
                    test_attempt_id TEXT NULL,
                    correct_answers INTEGER NULL,
                    total_questions INTEGER NULL,
                    assessment_date TEXT NULL,
                    last_updated TEXT NOT NULL,
                    UNIQUE(student_id, skill_name)
                );

                CREATE TABLE IF NOT EXISTS assessments (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    skill_name TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'in_progress',
                    is_reassessment INTEGER NOT NULL DEFAULT 0,
                    started_at TEXT NOT NULL,
                    completed_at TEXT NULL
                );

                CREATE TABLE IF NOT EXISTS assessment_questions (
                    id TEXT PRIMARY KEY,
                    skill_name TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    question_type TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    options TEXT NOT NULL DEFAULT '[]',
                    correct_answer TEXT DEFAULT '',
                    rubric TEXT DEFAULT '',
                    explanation TEXT DEFAULT '',
                    max_points INTEGER NOT NULL DEFAULT 10,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assessment_answers (
                    id TEXT PRIMARY KEY,
                    assessment_id TEXT NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
                    question_id TEXT NOT NULL REFERENCES assessment_questions(id) ON DELETE CASCADE,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    answer_text TEXT NOT NULL,
                    is_correct INTEGER NULL,
                    points_awarded REAL NOT NULL DEFAULT 0,
                    feedback TEXT DEFAULT '',
                    evaluation_mode TEXT NOT NULL DEFAULT 'objective',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assessment_results (
                    id TEXT PRIMARY KEY,
                    assessment_id TEXT UNIQUE NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    skill_name TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    total_score REAL NOT NULL,
                    max_score REAL NOT NULL,
                    percentage REAL NOT NULL,
                    feedback_summary TEXT NOT NULL DEFAULT '',
                    evaluation_mode TEXT NOT NULL DEFAULT 'objective',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS job_roles (
                    id TEXT PRIMARY KEY,
                    title TEXT UNIQUE NOT NULL,
                    description TEXT NOT NULL,
                    experience_level TEXT NOT NULL DEFAULT 'Entry-Level / Intern',
                    avg_learning_weeks INTEGER NOT NULL DEFAULT 12,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS role_skills (
                    id TEXT PRIMARY KEY,
                    role_id TEXT NOT NULL REFERENCES job_roles(id) ON DELETE CASCADE,
                    skill_name TEXT NOT NULL,
                    required_level TEXT NOT NULL DEFAULT 'Intermediate',
                    weight INTEGER NOT NULL DEFAULT 1,
                    is_core INTEGER NOT NULL DEFAULT 1,
                    UNIQUE(role_id, skill_name)
                );

                CREATE TABLE IF NOT EXISTS roadmaps (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    role_id TEXT NOT NULL REFERENCES job_roles(id) ON DELETE CASCADE,
                    role_title TEXT NOT NULL,
                    existing_skills TEXT NOT NULL DEFAULT '[]',
                    missing_skills TEXT NOT NULL DEFAULT '[]',
                    improvement_skills TEXT NOT NULL DEFAULT '[]',
                    summary TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS roadmap_modules (
                    id TEXT PRIMARY KEY,
                    roadmap_id TEXT NOT NULL REFERENCES roadmaps(id) ON DELETE CASCADE,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    module_order INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    target_skill TEXT NOT NULL,
                    learning_objectives TEXT NOT NULL DEFAULT '[]',
                    topics TEXT NOT NULL DEFAULT '[]',
                    resources TEXT NOT NULL DEFAULT '[]',
                    video_links TEXT NOT NULL DEFAULT '[]',
                    doc_links TEXT NOT NULL DEFAULT '[]',
                    practice_exercises TEXT NOT NULL DEFAULT '[]',
                    practical_project TEXT NOT NULL DEFAULT '',
                    is_completed INTEGER NOT NULL DEFAULT 0,
                    completed_at TEXT NULL
                );

                CREATE TABLE IF NOT EXISTS resources (
                    id TEXT PRIMARY KEY,
                    skill_name TEXT NOT NULL,
                    title TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    url TEXT NOT NULL,
                    provider TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    title TEXT UNIQUE NOT NULL,
                    description TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    skills_covered TEXT NOT NULL DEFAULT '[]',
                    target_roles TEXT NOT NULL DEFAULT '[]',
                    learning_outcomes TEXT NOT NULL DEFAULT '[]',
                    suggested_features TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS student_projects (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    status TEXT NOT NULL DEFAULT 'completed',
                    evidence_notes TEXT NOT NULL DEFAULT '',
                    repo_or_demo_url TEXT DEFAULT '',
                    completed_at TEXT NOT NULL,
                    UNIQUE(student_id, project_id)
                );

                CREATE TABLE IF NOT EXISTS opportunities (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    opportunity_type TEXT NOT NULL,
                    role_category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    required_skills TEXT NOT NULL DEFAULT '[]',
                    location TEXT NOT NULL,
                    eligibility TEXT NOT NULL,
                    application_url TEXT NOT NULL DEFAULT '',
                    source_label TEXT NOT NULL DEFAULT 'Sample MVP Listing',
                    is_sample INTEGER NOT NULL DEFAULT 1,
                    last_checked_at TEXT NOT NULL,
                    provider_name TEXT NOT NULL DEFAULT 'Sample MVP Listing',
                    provider_job_id TEXT NOT NULL DEFAULT '',
                    company_logo_url TEXT NOT NULL DEFAULT '',
                    work_mode TEXT NOT NULL DEFAULT 'Not specified',
                    employment_type TEXT NOT NULL DEFAULT 'Internship',
                    experience_level TEXT NOT NULL DEFAULT 'Not provided',
                    posting_date TEXT NOT NULL DEFAULT '',
                    application_deadline TEXT NOT NULL DEFAULT '',
                    source_url TEXT NOT NULL DEFAULT '',
                    job_status TEXT NOT NULL DEFAULT 'Active',
                    first_fetched_at TEXT NOT NULL DEFAULT '',
                    last_verified_at TEXT NOT NULL DEFAULT '',
                    last_updated_at TEXT NOT NULL DEFAULT '',
                    expiry_date TEXT NOT NULL DEFAULT '',
                    missing_sync_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS job_sync_logs (
                    id TEXT PRIMARY KEY,
                    trigger_type TEXT NOT NULL DEFAULT 'manual',
                    status TEXT NOT NULL DEFAULT 'success',
                    providers_attempted TEXT NOT NULL DEFAULT '[]',
                    jobs_fetched INTEGER NOT NULL DEFAULT 0,
                    jobs_inserted INTEGER NOT NULL DEFAULT 0,
                    jobs_updated INTEGER NOT NULL DEFAULT 0,
                    jobs_pending INTEGER NOT NULL DEFAULT 0,
                    error_logs TEXT NOT NULL DEFAULT '[]',
                    started_at TEXT NOT NULL,
                    completed_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS coding_questions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    language_tags TEXT NOT NULL DEFAULT '[]',
                    problem_statement TEXT NOT NULL,
                    scenario TEXT NOT NULL DEFAULT '',
                    requirements TEXT NOT NULL DEFAULT '',
                    input_format TEXT NOT NULL DEFAULT '',
                    output_format TEXT NOT NULL DEFAULT '',
                    constraints TEXT NOT NULL DEFAULT '',
                    sample_inputs TEXT NOT NULL DEFAULT '[]',
                    sample_outputs TEXT NOT NULL DEFAULT '[]',
                    expected_concepts TEXT NOT NULL DEFAULT '[]',
                    scoring_criteria TEXT NOT NULL DEFAULT '',
                    starter_code TEXT NOT NULL DEFAULT '{}',
                    reference_solutions TEXT NOT NULL DEFAULT '{}',
                    admin_notes TEXT NOT NULL DEFAULT '',
                    time_limit_seconds INTEGER NOT NULL DEFAULT 5,
                    skills_evaluated TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS coding_test_cases (
                    id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL REFERENCES coding_questions(id) ON DELETE CASCADE,
                    input_data TEXT NOT NULL DEFAULT '',
                    expected_output TEXT NOT NULL DEFAULT '',
                    is_hidden INTEGER NOT NULL DEFAULT 0,
                    explanation TEXT NOT NULL DEFAULT '',
                    weight INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS coding_submissions (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    question_id TEXT NOT NULL REFERENCES coding_questions(id) ON DELETE CASCADE,
                    language TEXT NOT NULL,
                    source_code TEXT NOT NULL,
                    is_final_submit INTEGER NOT NULL DEFAULT 1,
                    execution_mode TEXT NOT NULL DEFAULT 'preview_demo',
                    passed_count INTEGER NOT NULL DEFAULT 0,
                    total_count INTEGER NOT NULL DEFAULT 0,
                    pass_percentage REAL NOT NULL DEFAULT 0,
                    score REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'evaluated',
                    test_results TEXT NOT NULL DEFAULT '[]',
                    ai_feedback TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS communication_questions (
                    id TEXT PRIMARY KEY,
                    assessment_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    scenario_context TEXT NOT NULL DEFAULT '',
                    difficulty TEXT NOT NULL DEFAULT 'Beginner',
                    estimated_minutes INTEGER NOT NULL DEFAULT 10,
                    skills_evaluated TEXT NOT NULL DEFAULT '[]',
                    rubric TEXT NOT NULL DEFAULT '',
                    sample_improved_response TEXT NOT NULL DEFAULT '',
                    practice_exercises TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS voice_questions (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    instructions TEXT NOT NULL DEFAULT '',
                    difficulty TEXT NOT NULL DEFAULT 'Beginner',
                    estimated_minutes INTEGER NOT NULL DEFAULT 5,
                    skills_evaluated TEXT NOT NULL DEFAULT '[]',
                    rubric TEXT NOT NULL DEFAULT '',
                    sample_improved_response TEXT NOT NULL DEFAULT '',
                    next_practice_prompt TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assessment_attempts (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    category TEXT NOT NULL,
                    reference_id TEXT NOT NULL DEFAULT '',
                    title TEXT NOT NULL,
                    difficulty TEXT NOT NULL DEFAULT 'Beginner',
                    status TEXT NOT NULL DEFAULT 'completed',
                    score REAL NOT NULL DEFAULT 0,
                    max_score REAL NOT NULL DEFAULT 100,
                    percentage REAL NOT NULL DEFAULT 0,
                    execution_mode TEXT NOT NULL DEFAULT 'demo_rubric',
                    transcript_or_response TEXT NOT NULL DEFAULT '',
                    consent_given INTEGER NOT NULL DEFAULT 0,
                    started_at TEXT NOT NULL,
                    completed_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assessment_evaluations (
                    id TEXT PRIMARY KEY,
                    attempt_id TEXT NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    category TEXT NOT NULL,
                    overall_score REAL NOT NULL DEFAULT 0,
                    criteria_scores TEXT NOT NULL DEFAULT '{}',
                    evaluation_mode TEXT NOT NULL DEFAULT 'demo_rubric',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assessment_feedback (
                    id TEXT PRIMARY KEY,
                    attempt_id TEXT NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    strengths TEXT NOT NULL DEFAULT '[]',
                    improvements TEXT NOT NULL DEFAULT '[]',
                    improved_example TEXT NOT NULL DEFAULT '',
                    recommended_exercises TEXT NOT NULL DEFAULT '[]',
                    suggested_next TEXT NOT NULL DEFAULT '[]',
                    summary TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assessment_skill_evidence (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    attempt_id TEXT NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                    skill_name TEXT NOT NULL,
                    assessment_category TEXT NOT NULL,
                    proficiency_achieved TEXT NOT NULL,
                    score_percentage REAL NOT NULL DEFAULT 0,
                    evidence_note TEXT NOT NULL DEFAULT '',
                    validated_skill INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS claimed_skills (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    conversation_id TEXT NULL,
                    skill_id TEXT NULL,
                    skill_name TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Programming',
                    stated_proficiency TEXT NOT NULL DEFAULT 'Beginner',
                    concepts_known TEXT NOT NULL DEFAULT '[]',
                    practical_experience TEXT DEFAULT '',
                    projects_evidence TEXT DEFAULT '',
                    verification_status TEXT NOT NULL DEFAULT 'Claimed',
                    latest_attempt_id TEXT NULL,
                    latest_score REAL NULL,
                    correct_answers INTEGER NULL,
                    total_questions INTEGER NULL,
                    last_assessed_at TEXT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(student_id, skill_name)
                );

                CREATE TABLE IF NOT EXISTS skill_verification_attempts (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    skill_id TEXT NULL,
                    skill_name TEXT NOT NULL,
                    stated_proficiency TEXT NOT NULL DEFAULT 'Beginner',
                    difficulty TEXT NOT NULL DEFAULT 'Beginner',
                    status TEXT NOT NULL DEFAULT 'in_progress',
                    total_questions INTEGER NOT NULL DEFAULT 15,
                    correct_answers INTEGER NOT NULL DEFAULT 0,
                    incorrect_answers INTEGER NOT NULL DEFAULT 0,
                    score_percentage REAL NOT NULL DEFAULT 0,
                    passed INTEGER NOT NULL DEFAULT 0,
                    verification_status TEXT NOT NULL DEFAULT 'In Progress',
                    evaluation_mode TEXT NOT NULL DEFAULT 'objective',
                    questions_snapshot TEXT NOT NULL DEFAULT '[]',
                    answers_snapshot TEXT NOT NULL DEFAULT '[]',
                    started_at TEXT NOT NULL,
                    completed_at TEXT NULL
                );

                CREATE TABLE IF NOT EXISTS student_question_history (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    attempt_id TEXT NOT NULL REFERENCES skill_verification_attempts(id) ON DELETE CASCADE,
                    skill_name TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    question_type TEXT NOT NULL,
                    concept TEXT NOT NULL DEFAULT '',
                    question_hash TEXT NOT NULL,
                    normalized_prompt TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS streak_activities (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    activity_type TEXT NOT NULL,
                    related_record_id TEXT NOT NULL,
                    activity_date TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    UNIQUE(student_id, activity_type, related_record_id)
                );

                CREATE TABLE IF NOT EXISTS streak_milestones (
                    id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    streak_type TEXT NOT NULL,
                    milestone_days INTEGER NOT NULL,
                    awarded_at TEXT NOT NULL,
                    UNIQUE(student_id, streak_type, milestone_days)
                );
                """
            )
            # Safe additive column migrations for existing local SQLite databases
            sk_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(student_skills)").fetchall()
            }
            for col_name, col_def in [
                ("test_attempt_id", "TEXT NULL"),
                ("correct_answers", "INTEGER NULL"),
                ("total_questions", "INTEGER NULL"),
                ("assessment_date", "TEXT NULL"),
            ]:
                if col_name not in sk_cols:
                    conn.execute(f"ALTER TABLE student_skills ADD COLUMN {col_name} {col_def}")
            existing_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(coding_questions)").fetchall()
            }
            for col_name, col_def in [
                ("requirements", "TEXT NOT NULL DEFAULT ''"),
                ("scoring_criteria", "TEXT NOT NULL DEFAULT ''"),
                ("reference_solutions", "TEXT NOT NULL DEFAULT '{}'"),
                ("admin_notes", "TEXT NOT NULL DEFAULT ''"),
            ]:
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE coding_questions ADD COLUMN {col_name} {col_def}")

            opp_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(opportunities)").fetchall()
            }
            for col_name, col_def in [
                ("provider_name", "TEXT NOT NULL DEFAULT 'Sample MVP Listing'"),
                ("provider_job_id", "TEXT NOT NULL DEFAULT ''"),
                ("company_logo_url", "TEXT NOT NULL DEFAULT ''"),
                ("work_mode", "TEXT NOT NULL DEFAULT 'Not specified'"),
                ("employment_type", "TEXT NOT NULL DEFAULT 'Internship'"),
                ("experience_level", "TEXT NOT NULL DEFAULT 'Not provided'"),
                ("posting_date", "TEXT NOT NULL DEFAULT ''"),
                ("application_deadline", "TEXT NOT NULL DEFAULT ''"),
                ("source_url", "TEXT NOT NULL DEFAULT ''"),
                ("job_status", "TEXT NOT NULL DEFAULT 'Active'"),
                ("first_fetched_at", "TEXT NOT NULL DEFAULT ''"),
                ("last_verified_at", "TEXT NOT NULL DEFAULT ''"),
                ("last_updated_at", "TEXT NOT NULL DEFAULT ''"),
                ("expiry_date", "TEXT NOT NULL DEFAULT ''"),
                ("missing_sync_count", "INTEGER NOT NULL DEFAULT 0"),
            ]:
                if col_name not in opp_cols:
                    conn.execute(f"ALTER TABLE opportunities ADD COLUMN {col_name} {col_def}")
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_opportunities_provider_unique ON opportunities(provider_name, provider_job_id) WHERE provider_job_id <> ''"
            )

    def _seed_catalog(self) -> None:
        now = utc_now_iso()
        with self._connect() as conn:
            # Seed skills
            skill_count = conn.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
            if skill_count == 0:
                for sk in SKILLS_CATALOG:
                    conn.execute(
                        "INSERT INTO skills (id, name, category, description, created_at) VALUES (?, ?, ?, ?, ?)",
                        (str(uuid.uuid4()), sk["name"], sk["category"], sk["description"], now),
                    )

            # Seed job roles & role_skills
            role_count = conn.execute("SELECT COUNT(*) FROM job_roles").fetchone()[0]
            if role_count == 0:
                for role in JOB_ROLES_CATALOG:
                    role_id = str(uuid.uuid4())
                    conn.execute(
                        "INSERT INTO job_roles (id, title, description, experience_level, avg_learning_weeks, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (role_id, role["title"], role["description"], role["experience_level"], role["avg_learning_weeks"], now),
                    )
                    for skill_name, req_level, weight, is_core in role["skills"]:
                        conn.execute(
                            "INSERT INTO role_skills (id, role_id, skill_name, required_level, weight, is_core) VALUES (?, ?, ?, ?, ?, ?)",
                            (str(uuid.uuid4()), role_id, skill_name, req_level, weight, 1 if is_core else 0),
                        )

            # Seed assessment questions
            q_count = conn.execute("SELECT COUNT(*) FROM assessment_questions").fetchone()[0]
            if q_count == 0:
                for q in ASSESSMENT_QUESTIONS_CATALOG:
                    conn.execute(
                        """
                        INSERT INTO assessment_questions
                        (id, skill_name, difficulty, question_type, prompt, options, correct_answer, rubric, explanation, max_points, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            q["skill_name"],
                            q["difficulty"],
                            q["question_type"],
                            q["prompt"],
                            json.dumps(q.get("options", [])),
                            q.get("correct_answer", ""),
                            q.get("rubric", ""),
                            q.get("explanation", ""),
                            q.get("max_points", 10),
                            now,
                        ),
                    )

            # Seed resources
            res_count = conn.execute("SELECT COUNT(*) FROM resources").fetchone()[0]
            if res_count == 0:
                for r in RESOURCES_CATALOG:
                    conn.execute(
                        "INSERT INTO resources (id, skill_name, title, resource_type, url, provider, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (str(uuid.uuid4()), r["skill_name"], r["title"], r["resource_type"], r["url"], r["provider"], now),
                    )

            # Seed projects
            proj_count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
            if proj_count == 0:
                for p in PROJECTS_CATALOG:
                    conn.execute(
                        """
                        INSERT INTO projects
                        (id, title, description, difficulty, skills_covered, target_roles, learning_outcomes, suggested_features, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            p["title"],
                            p["description"],
                            p["difficulty"],
                            json.dumps(p["skills_covered"]),
                            json.dumps(p["target_roles"]),
                            json.dumps(p["learning_outcomes"]),
                            json.dumps(p["suggested_features"]),
                            now,
                        ),
                    )

            # Seed sample opportunities
            opp_count = conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0]
            if opp_count == 0:
                for o in OPPORTUNITIES_CATALOG:
                    work_mode = "Remote" if "remote" in o["location"].lower() else ("Hybrid" if "hybrid" in o["location"].lower() else "Onsite")
                    conn.execute(
                        """
                        INSERT INTO opportunities
                        (id, title, company, opportunity_type, role_category, description, required_skills, location, eligibility, application_url, source_label, is_sample, last_checked_at, provider_name, provider_job_id, work_mode, employment_type, experience_level, posting_date, job_status, first_fetched_at, last_verified_at, last_updated_at, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            o["title"],
                            o["company"],
                            o["opportunity_type"],
                            o["role_category"],
                            o["description"],
                            json.dumps(o["required_skills"]),
                            o["location"],
                            o["eligibility"],
                            o["application_url"],
                            o["source_label"],
                            1 if o["is_sample"] else 0,
                            o["last_checked_at"],
                            "Sample MVP Listing",
                            "",
                            work_mode,
                            o["opportunity_type"],
                            "Entry-Level / Intern",
                            o["last_checked_at"],
                            "Active",
                            now,
                            now,
                            now,
                            now,
                        ),
                    )

            # Seed or migrate coding questions & test cases (ensure starter_code is empty template only)
            cq_count = conn.execute("SELECT COUNT(*) FROM coding_questions").fetchone()[0]
            if cq_count == 0:
                for cq in CODING_QUESTIONS_CATALOG:
                    cq_id = str(uuid.uuid4())
                    conn.execute(
                        """
                        INSERT INTO coding_questions
                        (id, title, category, difficulty, language_tags, problem_statement, scenario, requirements, input_format, output_format, constraints, sample_inputs, sample_outputs, expected_concepts, scoring_criteria, starter_code, reference_solutions, admin_notes, time_limit_seconds, skills_evaluated, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            cq_id,
                            cq["title"],
                            cq["category"],
                            cq["difficulty"],
                            json.dumps(cq["language_tags"]),
                            cq["problem_statement"],
                            cq["scenario"],
                            cq.get("requirements", ""),
                            cq["input_format"],
                            cq["output_format"],
                            cq["constraints"],
                            json.dumps(cq["sample_inputs"]),
                            json.dumps(cq["sample_outputs"]),
                            json.dumps(cq["expected_concepts"]),
                            cq.get("scoring_criteria", ""),
                            json.dumps(cq["starter_code"]),
                            json.dumps(cq.get("reference_solutions", {})),
                            cq.get("admin_notes", ""),
                            cq["time_limit_seconds"],
                            json.dumps(cq["skills_evaluated"]),
                            now,
                        ),
                    )
                    for tc in cq.get("test_cases", []):
                        conn.execute(
                            """
                            INSERT INTO coding_test_cases
                            (id, question_id, input_data, expected_output, is_hidden, explanation, weight, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                str(uuid.uuid4()),
                                cq_id,
                                tc["input_data"],
                                tc["expected_output"],
                                1 if tc.get("is_hidden") else 0,
                                tc.get("explanation", ""),
                                tc.get("weight", 1),
                                now,
                            ),
                        )
            else:
                # Scrub any pre-written solution code from previously seeded coding_questions
                catalog_by_title = {c["title"]: c for c in CODING_QUESTIONS_CATALOG}
                existing_rows = conn.execute("SELECT id, title, language_tags FROM coding_questions").fetchall()
                for row in existing_rows:
                    cat = catalog_by_title.get(row["title"])
                    tags = json.loads(row["language_tags"] or "[]")
                    clean_starter = {lang: EMPTY_STARTER_TEMPLATES.get(lang, "") for lang in tags}
                    if cat:
                        conn.execute(
                            """
                            UPDATE coding_questions
                            SET starter_code = ?,
                                requirements = CASE WHEN requirements = '' THEN ? ELSE requirements END,
                                scoring_criteria = CASE WHEN scoring_criteria = '' THEN ? ELSE scoring_criteria END,
                                reference_solutions = CASE WHEN reference_solutions = '{}' THEN ? ELSE reference_solutions END,
                                admin_notes = CASE WHEN admin_notes = '' THEN ? ELSE admin_notes END
                            WHERE id = ?
                            """,
                            (
                                json.dumps(clean_starter),
                                cat.get("requirements", ""),
                                cat.get("scoring_criteria", ""),
                                json.dumps(cat.get("reference_solutions", {})),
                                cat.get("admin_notes", ""),
                                row["id"],
                            ),
                        )
                    else:
                        conn.execute(
                            "UPDATE coding_questions SET starter_code = ? WHERE id = ?",
                            (json.dumps(clean_starter), row["id"]),
                        )

            # Seed communication questions
            comm_count = conn.execute("SELECT COUNT(*) FROM communication_questions").fetchone()[0]
            if comm_count == 0:
                for cm in COMMUNICATION_QUESTIONS_CATALOG:
                    conn.execute(
                        """
                        INSERT INTO communication_questions
                        (id, assessment_type, title, prompt, scenario_context, difficulty, estimated_minutes, skills_evaluated, rubric, sample_improved_response, practice_exercises, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            cm["assessment_type"],
                            cm["title"],
                            cm["prompt"],
                            cm["scenario_context"],
                            cm["difficulty"],
                            cm["estimated_minutes"],
                            json.dumps(cm["skills_evaluated"]),
                            cm["rubric"],
                            cm["sample_improved_response"],
                            json.dumps(cm["practice_exercises"]),
                            now,
                        ),
                    )

            # Seed voice questions
            vq_count = conn.execute("SELECT COUNT(*) FROM voice_questions").fetchone()[0]
            if vq_count == 0:
                for vq in VOICE_QUESTIONS_CATALOG:
                    conn.execute(
                        """
                        INSERT INTO voice_questions
                        (id, category, title, prompt, instructions, difficulty, estimated_minutes, skills_evaluated, rubric, sample_improved_response, next_practice_prompt, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            vq["category"],
                            vq["title"],
                            vq["prompt"],
                            vq["instructions"],
                            vq["difficulty"],
                            vq["estimated_minutes"],
                            json.dumps(vq["skills_evaluated"]),
                            vq["rubric"],
                            vq["sample_improved_response"],
                            vq["next_practice_prompt"],
                            now,
                        ),
                    )

            # Seed demo student and demo admin accounts if not present
            demo_student = conn.execute(
                "SELECT id FROM students WHERE email = ?", ("student@skillbridge.demo",)
            ).fetchone()
            if not demo_student:
                student_id = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO students
                    (id, full_name, email, password_hash, role, college, education_level, course_branch, interests, career_goals, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 'student', ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        "Aarav Sharma (Demo Student)",
                        "student@skillbridge.demo",
                        hash_password("StudentDemo123!"),
                        "State Institute of Technology",
                        "Undergraduate (3rd Year)",
                        "B.Tech Computer Science",
                        json.dumps(["Backend Engineering", "AI Applications"]),
                        "Become a backend or Python developer building reliable web APIs.",
                        now,
                        now,
                    ),
                )
                # Give demo student 2 realistic starter skills (1 project-supported, 1 self-reported)
                conn.execute(
                    """
                    INSERT INTO student_skills
                    (id, student_id, skill_name, category, proficiency, concepts_known, practical_experience, projects_evidence, evidence_source, validation_status, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        student_id,
                        "Python",
                        "Programming",
                        "Beginner",
                        json.dumps(["Variables", "Loops", "Functions", "Lists", "Dictionaries"]),
                        "Built small CLI scripts and coursework assignments",
                        "CLI Calculator",
                        "Project-supported",
                        "Project-supported",
                        now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO student_skills
                    (id, student_id, skill_name, category, proficiency, concepts_known, practical_experience, projects_evidence, evidence_source, validation_status, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        student_id,
                        "HTML & CSS",
                        "Frontend",
                        "Beginner",
                        json.dumps(["Forms", "Flexbox", "Basic responsive styling"]),
                        "Built static personal page for college assignment",
                        "",
                        "Self-reported",
                        "Self-reported",
                        now,
                    ),
                )

            demo_admin = conn.execute(
                "SELECT id FROM students WHERE email = ?", ("admin@skillbridge.demo",)
            ).fetchone()
            if not demo_admin:
                conn.execute(
                    """
                    INSERT INTO students
                    (id, full_name, email, password_hash, role, college, education_level, course_branch, interests, career_goals, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 'admin', ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        "SkillBridge Admin (Demo)",
                        "admin@skillbridge.demo",
                        hash_password("AdminDemo123!"),
                        "SkillBridge Platform Team",
                        "Staff",
                        "Platform Operations",
                        json.dumps(["Curriculum Design", "Assessments"]),
                        "Maintain accurate skills, roles, rubrics, and learning resources.",
                        now,
                        now,
                    ),
                )

    @staticmethod
    def _row_to_dict(row: Optional[sqlite3.Row], json_fields: Optional[List[str]] = None, bool_fields: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        data = dict(row)
        for jf in (json_fields or []):
            if jf in data and isinstance(data[jf], str):
                try:
                    data[jf] = json.loads(data[jf])
                except Exception:
                    pass
        for bf in (bool_fields or []):
            if bf in data:
                data[bf] = bool(data[bf])
        return data

    # --- Generic helpers ---
    def fetch_all(self, query: str, params: tuple = (), json_fields: Optional[List[str]] = None, bool_fields: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_dict(r, json_fields, bool_fields) for r in rows]

    def fetch_one(self, query: str, params: tuple = (), json_fields: Optional[List[str]] = None, bool_fields: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(query, params).fetchone()
            return self._row_to_dict(row, json_fields, bool_fields)

    def execute(self, query: str, params: tuple = ()) -> int:
        with self._connect() as conn:
            cur = conn.execute(query, params)
            return cur.rowcount


class SupabaseRestClient:
    """Thin REST client for Supabase Auth + PostgREST when credentials are provided."""

    def __init__(self, url: str, service_key: str):
        self.url = url.rstrip("/")
        self.service_key = service_key
        self.headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    def select(self, table: str, filters: Optional[Dict[str, str]] = None, order: Optional[str] = None) -> List[Dict[str, Any]]:
        params: Dict[str, str] = {"select": "*"}
        if filters:
            for k, v in filters.items():
                params[k] = v
        if order:
            params["order"] = order
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(f"{self.url}/rest/v1/{table}", headers=self.headers, params=params)
            resp.raise_for_status()
            return resp.json()

    def insert(self, table: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(f"{self.url}/rest/v1/{table}", headers=self.headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data[0] if isinstance(data, list) and data else data

    def update(self, table: str, filters: Dict[str, str], payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        with httpx.Client(timeout=15.0) as client:
            resp = client.patch(f"{self.url}/rest/v1/{table}", headers=self.headers, params=filters, json=payload)
            resp.raise_for_status()
            return resp.json()

    def delete(self, table: str, filters: Dict[str, str]) -> None:
        with httpx.Client(timeout=15.0) as client:
            resp = client.delete(f"{self.url}/rest/v1/{table}", headers=self.headers, params=filters)
            resp.raise_for_status()

    def auth_signup(self, email: str, password: str, user_metadata: Dict[str, Any]) -> Dict[str, Any]:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                f"{self.url}/auth/v1/admin/users",
                headers=self.headers,
                json={"email": email, "password": password, "email_confirm": True, "user_metadata": user_metadata},
            )
            resp.raise_for_status()
            return resp.json()

    def auth_signin(self, email: str, password: str) -> Dict[str, Any]:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                f"{self.url}/auth/v1/token?grant_type=password",
                headers={"apikey": self.service_key, "Content-Type": "application/json"},
                json={"email": email, "password": password},
            )
            resp.raise_for_status()
            return resp.json()

    def auth_get_user(self, access_token: str) -> Optional[Dict[str, Any]]:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(
                f"{self.url}/auth/v1/user",
                headers={"apikey": self.service_key, "Authorization": f"Bearer {access_token}"},
            )
            if resp.status_code != 200:
                return None
            return resp.json()


# Global instances
local_store = LocalSQLiteStore(settings.DEMO_SQLITE_PATH)
supabase_client: Optional[SupabaseRestClient] = (
    SupabaseRestClient(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
    if settings.is_supabase_configured
    else None
)
