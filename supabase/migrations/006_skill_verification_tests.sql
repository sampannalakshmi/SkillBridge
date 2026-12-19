-- SkillBridge Migration 006:
-- Claimed Skills, 15-Question Skill Verification Tests, Attempts, and Verified My Skills Metadata

-- 1. Extend student_skills with verification test metadata (retains UNIQUE (student_id, skill_name))
ALTER TABLE public.student_skills ADD COLUMN IF NOT EXISTS test_attempt_id UUID NULL;
ALTER TABLE public.student_skills ADD COLUMN IF NOT EXISTS correct_answers INTEGER NULL;
ALTER TABLE public.student_skills ADD COLUMN IF NOT EXISTS total_questions INTEGER NULL;
ALTER TABLE public.student_skills ADD COLUMN IF NOT EXISTS assessment_date TIMESTAMPTZ NULL;

-- 2. claimed_skills: Stores skills extracted from AI Skill Discovery or claimed manually BEFORE verification.
-- Does NOT contribute to Verified My Skills or Career Recommendations until a verification test (>= 75%) is passed.
CREATE TABLE IF NOT EXISTS public.claimed_skills (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  conversation_id UUID NULL REFERENCES public.conversations(id) ON DELETE SET NULL,
  skill_id UUID NULL REFERENCES public.skills(id) ON DELETE SET NULL,
  skill_name TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT 'Programming',
  stated_proficiency TEXT NOT NULL DEFAULT 'Beginner' CHECK (stated_proficiency IN ('Beginner', 'Intermediate', 'Advanced')),
  concepts_known TEXT[] DEFAULT '{}',
  practical_experience TEXT DEFAULT '',
  projects_evidence TEXT DEFAULT '',
  verification_status TEXT NOT NULL DEFAULT 'Claimed' CHECK (verification_status IN ('Claimed', 'Not Verified', 'Verified')),
  latest_attempt_id UUID NULL,
  latest_score NUMERIC(5,2) NULL,
  correct_answers INTEGER NULL,
  total_questions INTEGER NULL,
  last_assessed_at TIMESTAMPTZ NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (student_id, skill_name)
);

CREATE INDEX IF NOT EXISTS idx_claimed_skills_student ON public.claimed_skills(student_id);

-- 3. skill_verification_attempts: Stores every 15-question verification attempt and historical retakes.
CREATE TABLE IF NOT EXISTS public.skill_verification_attempts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  skill_id UUID NULL REFERENCES public.skills(id) ON DELETE SET NULL,
  skill_name TEXT NOT NULL,
  stated_proficiency TEXT NOT NULL DEFAULT 'Beginner',
  difficulty TEXT NOT NULL DEFAULT 'Beginner',
  status TEXT NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed')),
  total_questions INTEGER NOT NULL DEFAULT 15,
  correct_answers INTEGER NOT NULL DEFAULT 0,
  incorrect_answers INTEGER NOT NULL DEFAULT 0,
  score_percentage NUMERIC(5,2) NOT NULL DEFAULT 0,
  passed BOOLEAN NOT NULL DEFAULT FALSE,
  verification_status TEXT NOT NULL DEFAULT 'In Progress' CHECK (verification_status IN ('In Progress', 'Verified', 'Not Verified')),
  evaluation_mode TEXT NOT NULL DEFAULT 'objective',
  questions_snapshot JSONB NOT NULL DEFAULT '[]'::jsonb,
  answers_snapshot JSONB NOT NULL DEFAULT '[]'::jsonb,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS idx_skill_verif_attempts_student ON public.skill_verification_attempts(student_id, skill_name, started_at DESC);

-- 4. student_question_history: Tracks every question generated for a student & skill to guarantee unique non-duplicate questions across retakes.
CREATE TABLE IF NOT EXISTS public.student_question_history (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  attempt_id UUID NOT NULL REFERENCES public.skill_verification_attempts(id) ON DELETE CASCADE,
  skill_name TEXT NOT NULL,
  difficulty TEXT NOT NULL CHECK (difficulty IN ('Basic', 'Intermediate', 'Advanced')),
  question_type TEXT NOT NULL,
  concept TEXT NOT NULL DEFAULT '',
  question_hash TEXT NOT NULL,
  normalized_prompt TEXT NOT NULL,
  prompt TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_student_q_history_lookup ON public.student_question_history(student_id, skill_name);
CREATE INDEX IF NOT EXISTS idx_student_q_history_hash ON public.student_question_history(student_id, question_hash);

-- RLS Policies
ALTER TABLE public.claimed_skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.skill_verification_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_question_history ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Students manage own claimed skills" ON public.claimed_skills
  FOR ALL USING (student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid()));

CREATE POLICY "Admins read claimed skills" ON public.claimed_skills
  FOR SELECT USING (public.is_admin(auth.uid()));

CREATE POLICY "Students manage own verification attempts" ON public.skill_verification_attempts
  FOR ALL USING (student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid()));

CREATE POLICY "Admins read verification attempts" ON public.skill_verification_attempts
  FOR SELECT USING (public.is_admin(auth.uid()));

CREATE POLICY "Students read own question history" ON public.student_question_history
  FOR SELECT USING (student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid()));

CREATE POLICY "Admins read question history" ON public.student_question_history
  FOR SELECT USING (public.is_admin(auth.uid()));
