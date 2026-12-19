# SkillBridge — Find What You Don't Know

SkillBridge is an AI-powered skill discovery, validation, and career guidance platform for students. Instead of relying on resume uploads, SkillBridge uncovers what students actually know through adaptive conversations, validates those skills through assessments, recommends matching career roles, builds personalized learning roadmaps, and tracks measurable progress over time.

**Core Workflow:**
`DISCOVER → ASSESS → RECOMMEND → LEARN → REASSESS → CONNECT`

---

## Technology Stack

- **Frontend:** React.js, Vite, JavaScript, Tailwind CSS, React Router, Lucide React, Recharts
- **Backend:** Python, FastAPI, Pydantic, HTTPX, Passlib/Bcrypt, Python-JOSE
- **Database & Auth:** Supabase PostgreSQL + Supabase Auth + Row Level Security (with persistent local SQLite Demo Mode when Supabase credentials are omitted)
- **AI Integration:** OpenAI-compatible LLM API (`AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`) with structured JSON Pydantic validation (and clearly labelled Demo AI fallback when unconfigured)
- **Deployment:** Vercel (frontend) & Render (backend)

---

## Folder Structure

```text
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── db_repo.py
│   │   ├── dependencies.py
│   │   ├── routers/          # auth, chat, skills, assessments, careers, roadmaps, projects, progress, opportunities, admin
│   │   ├── schemas/          # Pydantic request/response & AI output schemas
│   │   └── services/         # ai_service, skill_discovery, assessment_service, recommendation_service, roadmap_service, seed_catalog
│   └── tests/
│       └── test_api.py
├── frontend/
│   ├── .env.example
│   ├── package.json
│   └── src/
│       ├── context/AuthContext.jsx
│       ├── services/api.js
│       ├── components/       # Layout, ProtectedRoute, Badge, EmptyState
│       └── pages/            # Landing, Login, Register, Dashboard, Discovery, Skills, Assessment, CareerRoles, Roadmap, Projects, Progress, Opportunities, Admin
├── supabase/
│   └── migrations/
│       ├── 001_initial_schema.sql
│       └── 002_seed_data.sql
├── render.yaml
└── vercel.json
```

---

## Installation & Running Locally

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Start the FastAPI backend:

```bash
uvicorn app.main:app --reload --port 8000
```

API docs are available at `http://localhost:8000/docs`.

### 2. Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Environment Variables

### Backend (`backend/.env`)

- `SUPABASE_URL` — Your Supabase project URL (optional for Demo Mode)
- `SUPABASE_SERVICE_ROLE_KEY` — Supabase service role key (keep secret, backend-only)
- `AI_API_KEY` — OpenAI-compatible API key (optional for Demo Mode)
- `AI_MODEL` — Model name (default `gpt-4o-mini`)
- `AI_BASE_URL` — OpenAI-compatible base URL (default `https://api.openai.com/v1`)
- `CODE_EXECUTION_API_URL` — Optional isolated code execution endpoint (Piston `/execute` or Judge0 CE). Leave blank for clearly labelled Preview / Static Analysis Mode (untrusted code is never executed on the FastAPI server).
- `CODE_EXECUTION_API_KEY` — Optional API key for the remote code execution provider
- `CODE_EXECUTION_PROVIDER` — `piston` (default) or `judge0`
- `FRONTEND_ORIGIN` — Allowed CORS origin(s), comma-separated (default `http://localhost:5173`)
- `FRONTEND_ORIGIN_REGEX` — Optional regex for Vercel preview URLs (e.g. `https://skillbridge-.*\.vercel\.app`)
- `AUTH_SECRET` — Secret key for signing local JWT sessions
- `DEMO_SQLITE_PATH` — Local SQLite file path used in Demo Mode (default `./skillbridge_demo.db`)
- `LINKEDIN_ACCESS_TOKEN` — Optional authorized LinkedIn Partner API OAuth token (disabled unless explicitly configured; never scrapes LinkedIn)
- `LINKEDIN_PARTNER_API_URL` — Optional authorized LinkedIn Partner Job Search endpoint URL
- `REMOTIVE_API_URL` — Remotive public API endpoint (default `https://remotive.com/api/remote-jobs`)
- `ARBEITNOW_API_URL` — Arbeitnow public API endpoint (default `https://www.arbeitnow.com/api/job-board-api`)
- `JOB_SYNC_CRON_SECRET` — Shared secret header (`X-Cron-Secret`) protecting `POST /api/opportunities/sync/cron`
- `ENABLE_DAILY_JOB_SYNC` — Enable in-process daily background scheduler alongside external cron (`true` by default)

### Frontend (`frontend/.env`)

- `VITE_API_BASE_URL` — Backend URL (default `http://localhost:8000`)
- `VITE_SUPABASE_URL` — Optional public Supabase URL
- `VITE_SUPABASE_ANON_KEY` — Optional public Supabase anon key

> Never put `SUPABASE_SERVICE_ROLE_KEY`, `AI_API_KEY`, `LINKEDIN_ACCESS_TOKEN`, or `JOB_SYNC_CRON_SECRET` in `frontend/.env`.

---

## Supabase Configuration

1. Open your **SkillBridge** Supabase project SQL Editor.
2. Run the SQL migrations in exact order:
   1. [`supabase/migrations/001_initial_schema.sql`](supabase/migrations/001_initial_schema.sql)
   2. [`supabase/migrations/002_seed_data.sql`](supabase/migrations/002_seed_data.sql)
   3. [`supabase/migrations/003_assessment_upgrade.sql`](supabase/migrations/003_assessment_upgrade.sql)
   4. [`supabase/migrations/004_coding_evaluation_security.sql`](supabase/migrations/004_coding_evaluation_security.sql)
   5. [`supabase/migrations/005_live_job_vacancies.sql`](supabase/migrations/005_live_job_vacancies.sql)
   6. [`supabase/migrations/006_skill_verification_tests.sql`](supabase/migrations/006_skill_verification_tests.sql)
   7. [`supabase/migrations/007_independent_streaks.sql`](supabase/migrations/007_independent_streaks.sql)
   8. [`supabase/migrations/008_supabase_production_fixes.sql`](supabase/migrations/008_supabase_production_fixes.sql)
3. On first backend startup with `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`, SkillBridge automatically populates any empty catalogue tables (`role_skills`, `assessment_questions`, `resources`, `projects`, `coding_questions`, `coding_test_cases`, `communication_questions`, `voice_questions`).
4. Add `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` to your backend `.env` / Render environment variables (and optionally `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY` to Vercel/frontend `.env`).
5. To grant admin access to an account in Supabase, update `role = 'admin'` in the `students` table directly in SQL.

---

## Upgraded Assessment & Skill Verification Platform

- **AI Skill Discovery -> Claimed Skills (`/discovery`):** Discovered skills are stored in `claimed_skills` with direct per-skill assessment buttons (`Take <Skill> Assessment`). Claimed skills do NOT increase Verified My Skills or Career Recommendations readiness until verified.
- **15-Question Adaptive Skill Verification (`/assessment/skill-test`):** Every test generates exactly **15 questions** (**5 Basic · 5 Intermediate · 5 Advanced**) across MCQs, coding, fill-in-the-blanks, missing code sections, output prediction, debugging, and conceptual application. Passing requires **>= 75% (12 / 15)**. Retakes track `student_question_history` (SHA-256 + near-duplicate rejection), target weak concepts, exclude previously seen questions, and preserve full historical attempts.
- **Assessment Dashboard (`/assessment`):** Three dedicated tracks (Real-World Coding, Written Communication, Voice-Based Communication) plus 15-Question Skill Verification and Topic Quizzes.
- **Coding IDE (`/assessment/coding`):** Monaco Editor supporting Python, JavaScript, Java, C, C++, and SQL with sample/hidden test cases, Run Code, Submit Solution, and submission history.
- **Written Communication (`/assessment/communication`):** Written, situational, and technical explanation prompts graded across 8 communication criteria.
- **Voice Communication (`/assessment/voice`):** Browser `MediaRecorder` + `SpeechRecognition` with local audio playback, editable transcripts, consent requirement, delete controls, and manual transcript fallback.
- **Unified Results (`/assessment/results`):** Keeps Coding, Written Communication, and Voice Communication scores strictly separate, updates relevant skill evidence only, and links directly to career recommendations and roadmaps.

---

## Live Job Vacancies & Personalized Matching

- **Authorized Multi-Provider Architecture:**
  - **LinkedIn (`LinkedInAuthorizedProvider`):** Opt-in adapter active only when both `LINKEDIN_ACCESS_TOKEN` and `LINKEDIN_PARTNER_API_URL` are configured. Never scrapes LinkedIn or fabricates LinkedIn vacancies when unconfigured.
  - **Remotive (`RemotiveProvider`) & Arbeitnow (`ArbeitnowProvider`):** Free public job JSON feeds normalized into a common opportunity schema preserving exact original provider application URLs.
- **Personalized Job Matching (`/opportunities`):** Connects each vacancy to the student's `student_skills`, assessment-validated evidence, AI-recommended career roles (`compute_role_recommendations`), and selected career goal—clearly separating `Assessment-validated` skills from unvalidated skills and never presenting relevance scores as hiring probability.
- **Apply Now Security:** Backend `validate_safe_http_url` allows only valid `http://` and `https://` URLs (blocking `javascript:`, `data:`, and malformed links) and opens the exact original provider URL in a new tab (`rel="noopener noreferrer"`).
- **Daily Synchronization & Idempotency:** Runs via Render Cron (`render.yaml` `skillbridge-daily-job-sync` calling `POST /api/opportunities/sync/cron` with `X-Cron-Secret`), in-process daily scheduler, or Admin manual trigger (`POST /api/admin/opportunities/sync`). Uses overlap locking, provider unique indexes, grace-period status reconciliation (`Verification pending` before `Closed`), and `job_sync_logs` audit history while preserving existing jobs on provider failure.

---

## AI API Configuration

Set `AI_API_KEY`, `AI_BASE_URL`, and `AI_MODEL` in `backend/.env`. All LLM responses are requested in JSON format and validated using Pydantic schemas before use.

---

## Demo Mode Explanation

When `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` or `AI_API_KEY` are not provided, SkillBridge automatically runs in a clearly labelled **Demo Mode**:

- **Database Demo Mode:** Persists all registrations, discovery conversations, skills, assessments, roadmaps, synced job vacancies, and project completions in a local SQLite database (`backend/skillbridge_demo.db`).
- **Demo Accounts (seeded locally):**
  - Student: `student@skillbridge.demo` / `StudentDemo123!`
  - Admin: `admin@skillbridge.demo` / `AdminDemo123!`
- **Simulated AI Mode:** Uses an adaptive context-aware conversation engine across 11 skill domains and transparent rubric keyword evaluation for written assessment answers, clearly marked as Demo Mode in the UI.
- **Opportunities:** Sample fallback listings are clearly marked `Sample MVP Listing`, while synced vacancies display their verified live provider (`Remotive`, `Arbeitnow`, or `LinkedIn` when partner credentials are active).

---

## Deployment

- **Frontend (Vercel):** Set Root Directory to `frontend`, build command `npm run build`, output directory `dist`, and configure `VITE_API_BASE_URL` pointing to your Render backend URL. Both root `vercel.json` and `frontend/vercel.json` configure SPA routing.
- **Backend (Render):** Deploy via [`render.yaml`](render.yaml) (`rootDir: backend`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/api/health`) and configure `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `AI_API_KEY`, `FRONTEND_ORIGIN` (your Vercel URL), `AUTH_SECRET`, and `JOB_SYNC_CRON_SECRET`.
- **Daily Job Sync Cron (GitHub Actions):** Set repository secrets `BACKEND_URL` (your Render URL) and `JOB_SYNC_CRON_SECRET` matching Render's secret so [`.github/workflows/daily_job_sync.yml`](.github/workflows/daily_job_sync.yml) triggers `POST /api/opportunities/sync/cron` daily at `03:00 UTC`.
