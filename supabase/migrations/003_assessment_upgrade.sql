-- SkillBridge Upgrade Migration 003:
-- Comprehensive Coding, Written Communication, Voice Communication & Unified Assessment Evidence

-- 1. coding_questions
CREATE TABLE IF NOT EXISTS public.coding_questions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  difficulty TEXT NOT NULL CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
  language_tags TEXT[] NOT NULL DEFAULT '{Python,JavaScript,Java,C,C++}',
  problem_statement TEXT NOT NULL,
  scenario TEXT NOT NULL DEFAULT '',
  input_format TEXT NOT NULL DEFAULT '',
  output_format TEXT NOT NULL DEFAULT '',
  constraints TEXT NOT NULL DEFAULT '',
  sample_inputs JSONB NOT NULL DEFAULT '[]'::jsonb,
  sample_outputs JSONB NOT NULL DEFAULT '[]'::jsonb,
  expected_concepts TEXT[] NOT NULL DEFAULT '{}',
  starter_code JSONB NOT NULL DEFAULT '{}'::jsonb,
  time_limit_seconds INTEGER NOT NULL DEFAULT 5,
  skills_evaluated TEXT[] NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2. coding_test_cases
CREATE TABLE IF NOT EXISTS public.coding_test_cases (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  question_id UUID NOT NULL REFERENCES public.coding_questions(id) ON DELETE CASCADE,
  input_data TEXT NOT NULL DEFAULT '',
  expected_output TEXT NOT NULL DEFAULT '',
  is_hidden BOOLEAN NOT NULL DEFAULT FALSE,
  explanation TEXT NOT NULL DEFAULT '',
  weight INTEGER NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. coding_submissions
CREATE TABLE IF NOT EXISTS public.coding_submissions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  question_id UUID NOT NULL REFERENCES public.coding_questions(id) ON DELETE CASCADE,
  language TEXT NOT NULL,
  source_code TEXT NOT NULL,
  is_final_submit BOOLEAN NOT NULL DEFAULT TRUE,
  execution_mode TEXT NOT NULL DEFAULT 'preview_demo',
  passed_count INTEGER NOT NULL DEFAULT 0,
  total_count INTEGER NOT NULL DEFAULT 0,
  pass_percentage NUMERIC(5,2) NOT NULL DEFAULT 0,
  score NUMERIC(5,2) NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'evaluated',
  test_results JSONB NOT NULL DEFAULT '[]'::jsonb,
  ai_feedback JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 4. communication_questions
CREATE TABLE IF NOT EXISTS public.communication_questions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assessment_type TEXT NOT NULL CHECK (assessment_type IN ('written', 'situational', 'technical_explanation')),
  title TEXT NOT NULL,
  prompt TEXT NOT NULL,
  scenario_context TEXT NOT NULL DEFAULT '',
  difficulty TEXT NOT NULL DEFAULT 'Beginner' CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
  estimated_minutes INTEGER NOT NULL DEFAULT 10,
  skills_evaluated TEXT[] NOT NULL DEFAULT '{"Problem Solving & Communication"}',
  rubric TEXT NOT NULL DEFAULT '',
  sample_improved_response TEXT NOT NULL DEFAULT '',
  practice_exercises TEXT[] NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 5. voice_questions
CREATE TABLE IF NOT EXISTS public.voice_questions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  category TEXT NOT NULL CHECK (category IN ('Self Introduction', 'Interview Practice', 'Technical Speaking', 'Workplace Communication')),
  title TEXT NOT NULL,
  prompt TEXT NOT NULL,
  instructions TEXT NOT NULL DEFAULT 'Speak clearly at a steady pace for 45-90 seconds. Review and edit your transcript before submitting.',
  difficulty TEXT NOT NULL DEFAULT 'Beginner' CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
  estimated_minutes INTEGER NOT NULL DEFAULT 5,
  skills_evaluated TEXT[] NOT NULL DEFAULT '{"Problem Solving & Communication"}',
  rubric TEXT NOT NULL DEFAULT '',
  sample_improved_response TEXT NOT NULL DEFAULT '',
  next_practice_prompt TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 6. assessment_attempts (unified log across coding, written_communication, voice_communication, quiz)
CREATE TABLE IF NOT EXISTS public.assessment_attempts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  category TEXT NOT NULL CHECK (category IN ('coding', 'written_communication', 'voice_communication', 'quiz')),
  reference_id TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL,
  difficulty TEXT NOT NULL DEFAULT 'Beginner',
  status TEXT NOT NULL DEFAULT 'completed',
  score NUMERIC(5,2) NOT NULL DEFAULT 0,
  max_score NUMERIC(5,2) NOT NULL DEFAULT 100,
  percentage NUMERIC(5,2) NOT NULL DEFAULT 0,
  execution_mode TEXT NOT NULL DEFAULT 'demo_rubric',
  transcript_or_response TEXT NOT NULL DEFAULT '',
  consent_given BOOLEAN NOT NULL DEFAULT FALSE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 7. assessment_evaluations
CREATE TABLE IF NOT EXISTS public.assessment_evaluations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  attempt_id UUID NOT NULL REFERENCES public.assessment_attempts(id) ON DELETE CASCADE,
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  category TEXT NOT NULL,
  overall_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  criteria_scores JSONB NOT NULL DEFAULT '{}'::jsonb,
  evaluation_mode TEXT NOT NULL DEFAULT 'demo_rubric',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 8. assessment_feedback
CREATE TABLE IF NOT EXISTS public.assessment_feedback (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  attempt_id UUID NOT NULL REFERENCES public.assessment_attempts(id) ON DELETE CASCADE,
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  strengths JSONB NOT NULL DEFAULT '[]'::jsonb,
  improvements JSONB NOT NULL DEFAULT '[]'::jsonb,
  improved_example TEXT NOT NULL DEFAULT '',
  recommended_exercises JSONB NOT NULL DEFAULT '[]'::jsonb,
  suggested_next JSONB NOT NULL DEFAULT '[]'::jsonb,
  summary TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 9. assessment_skill_evidence
CREATE TABLE IF NOT EXISTS public.assessment_skill_evidence (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  attempt_id UUID NOT NULL REFERENCES public.assessment_attempts(id) ON DELETE CASCADE,
  skill_name TEXT NOT NULL,
  assessment_category TEXT NOT NULL,
  proficiency_achieved TEXT NOT NULL CHECK (proficiency_achieved IN ('Beginner', 'Intermediate', 'Advanced')),
  score_percentage NUMERIC(5,2) NOT NULL DEFAULT 0,
  evidence_note TEXT NOT NULL DEFAULT '',
  validated_skill BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_coding_test_cases_q ON public.coding_test_cases(question_id);
CREATE INDEX IF NOT EXISTS idx_coding_submissions_student ON public.coding_submissions(student_id, question_id);
CREATE INDEX IF NOT EXISTS idx_assessment_attempts_student ON public.assessment_attempts(student_id, category);
CREATE INDEX IF NOT EXISTS idx_assessment_eval_attempt ON public.assessment_evaluations(attempt_id);
CREATE INDEX IF NOT EXISTS idx_assessment_fb_attempt ON public.assessment_feedback(attempt_id);
CREATE INDEX IF NOT EXISTS idx_assessment_skill_ev_student ON public.assessment_skill_evidence(student_id, skill_name);

-- RLS Policies
ALTER TABLE public.coding_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.coding_test_cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.coding_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.communication_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.voice_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessment_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessment_evaluations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessment_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessment_skill_evidence ENABLE ROW LEVEL SECURITY;

-- Catalogue read for authenticated, write for admin
CREATE POLICY "coding_questions_read" ON public.coding_questions FOR SELECT TO authenticated USING (true);
CREATE POLICY "coding_questions_admin" ON public.coding_questions FOR ALL USING (public.is_admin(auth.uid()));

-- Only visible test cases readable by students; admins manage all including hidden
CREATE POLICY "coding_test_cases_visible_read" ON public.coding_test_cases
  FOR SELECT TO authenticated USING (is_hidden = false OR public.is_admin(auth.uid()));
CREATE POLICY "coding_test_cases_admin" ON public.coding_test_cases
  FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "comm_questions_read" ON public.communication_questions FOR SELECT TO authenticated USING (true);
CREATE POLICY "comm_questions_admin" ON public.communication_questions FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "voice_questions_read" ON public.voice_questions FOR SELECT TO authenticated USING (true);
CREATE POLICY "voice_questions_admin" ON public.voice_questions FOR ALL USING (public.is_admin(auth.uid()));

-- Student-owned private assessment records (or admin)
CREATE POLICY "coding_submissions_owner_or_admin" ON public.coding_submissions
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "assessment_attempts_owner_or_admin" ON public.assessment_attempts
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "assessment_evaluations_owner_or_admin" ON public.assessment_evaluations
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "assessment_feedback_owner_or_admin" ON public.assessment_feedback
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "assessment_skill_evidence_owner_or_admin" ON public.assessment_skill_evidence
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );
