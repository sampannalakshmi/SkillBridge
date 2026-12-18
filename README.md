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
- `FRONTEND_ORIGIN` — Allowed CORS origin (default `http://localhost:5173`)
- `AUTH_SECRET` — Secret key for signing local JWT sessions
- `DEMO_SQLITE_PATH` — Local SQLite file path used in Demo Mode (default `./skillbridge_demo.db`)

### Frontend (`frontend/.env`)

- `VITE_API_BASE_URL` — Backend URL (default `http://localhost:8000`)
- `VITE_SUPABASE_URL` — Optional public Supabase URL
- `VITE_SUPABASE_ANON_KEY` — Optional public Supabase anon key

> Never put `SUPABASE_SERVICE_ROLE_KEY` or `AI_API_KEY` in `frontend/.env`.

---

## Supabase Configuration

1. Create a new Supabase project.
2. Run [`supabase/migrations/001_initial_schema.sql`](supabase/migrations/001_initial_schema.sql), [`supabase/migrations/002_seed_data.sql`](supabase/migrations/002_seed_data.sql), and [`supabase/migrations/003_assessment_upgrade.sql`](supabase/migrations/003_assessment_upgrade.sql) in the Supabase SQL Editor.
3. Add `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` to `backend/.env` (and optionally `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY` to `frontend/.env`).
4. To grant admin access to an account in Supabase, update `role = 'admin'` in the `students` table directly in SQL.

---

## Upgraded Assessment Platform

- **Assessment Dashboard (`/assessment`):** Three dedicated tracks (Real-World Coding, Written Communication, Voice-Based Communication) plus preserved Topic Validation Quizzes.
- **Coding IDE (`/assessment/coding`):** Monaco Editor supporting Python, JavaScript, Java, C, C++, and SQL with sample/hidden test cases, Run Code, Submit Solution, and submission history.
- **Written Communication (`/assessment/communication`):** Written, situational, and technical explanation prompts graded across 8 communication criteria.
- **Voice Communication (`/assessment/voice`):** Browser `MediaRecorder` + `SpeechRecognition` with local audio playback, editable transcripts, consent requirement, delete controls, and manual transcript fallback.
- **Unified Results (`/assessment/results`):** Keeps Coding, Written Communication, and Voice Communication scores strictly separate, updates relevant skill evidence only, and links directly to career recommendations and roadmaps.

---

## AI API Configuration

Set `AI_API_KEY`, `AI_BASE_URL`, and `AI_MODEL` in `backend/.env`. All LLM responses are requested in JSON format and validated using Pydantic schemas before use.

---

## Demo Mode Explanation

When `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` or `AI_API_KEY` are not provided, SkillBridge automatically runs in a clearly labelled **Demo Mode**:

- **Database Demo Mode:** Persists all registrations, discovery conversations, skills, assessments, roadmaps, and project completions in a local SQLite database (`backend/skillbridge_demo.db`).
- **Demo Accounts (seeded locally):**
  - Student: `student@skillbridge.demo` / `StudentDemo123!`
  - Admin: `admin@skillbridge.demo` / `AdminDemo123!`
- **Simulated AI Mode:** Uses an adaptive context-aware conversation engine across 11 skill domains and transparent rubric keyword evaluation for written assessment answers, clearly marked as Demo Mode in the UI.
- **Sample Opportunities:** Opportunity listings are clearly marked `Sample MVP Listing` so no fake external jobs or URLs are presented as live openings.

---

## Deployment

- **Frontend (Vercel):** Set root directory to `frontend`, build command `npm run build`, output directory `dist`, and configure `VITE_API_BASE_URL` pointing to your Render backend URL. `vercel.json` handles SPA routing.
- **Backend (Render):** Use `render.yaml` (`rootDir: backend`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`) and configure `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `AI_API_KEY`, `FRONTEND_ORIGIN`, and `AUTH_SECRET`.
