-- SkillBridge Initial PostgreSQL Schema for Supabase
-- Includes all 17 core tables, relationships, indexes, and Row Level Security (RLS) policies.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Helper function to check admin role from students table
CREATE OR REPLACE FUNCTION public.is_admin(uid UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.students s
    WHERE s.auth_user_id = uid AND s.role = 'admin'
  );
$$;

-- 1. students (linked 1:1 with auth.users)
CREATE TABLE IF NOT EXISTS public.students (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  auth_user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
  full_name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin')),
  college TEXT DEFAULT '',
  education_level TEXT NOT NULL DEFAULT 'Undergraduate',
  course_branch TEXT NOT NULL DEFAULT 'Computer Science',
  selected_role_id UUID NULL,
  interests TEXT[] DEFAULT '{}',
  career_goals TEXT DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2. conversations
CREATE TABLE IF NOT EXISTS public.conversations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  title TEXT NOT NULL DEFAULT 'Skill Discovery Session',
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed')),
  covered_topics TEXT[] DEFAULT '{}',
  turn_count INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. messages
CREATE TABLE IF NOT EXISTS public.messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id UUID NOT NULL REFERENCES public.conversations(id) ON DELETE CASCADE,
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  sender TEXT NOT NULL CHECK (sender IN ('ai', 'student', 'system')),
  content TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 4. skills (catalogue)
CREATE TABLE IF NOT EXISTS public.skills (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT UNIQUE NOT NULL,
  category TEXT NOT NULL CHECK (category IN (
    'Programming', 'Frontend', 'Backend', 'Databases', 'Tools', 'Computer Science', 'Soft Skills'
  )),
  description TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 5. student_skills
CREATE TABLE IF NOT EXISTS public.student_skills (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  skill_id UUID REFERENCES public.skills(id) ON DELETE SET NULL,
  skill_name TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT 'Programming',
  proficiency TEXT NOT NULL DEFAULT 'Beginner' CHECK (proficiency IN ('Beginner', 'Intermediate', 'Advanced')),
  concepts_known TEXT[] DEFAULT '{}',
  practical_experience TEXT DEFAULT '',
  projects_evidence TEXT DEFAULT '',
  evidence_source TEXT NOT NULL DEFAULT 'Self-reported' CHECK (evidence_source IN (
    'Self-reported', 'Student-confirmed', 'Assessment-validated', 'Project-supported'
  )),
  validation_status TEXT NOT NULL DEFAULT 'Self-reported' CHECK (validation_status IN (
    'Self-reported', 'Student-confirmed', 'Assessment-validated', 'Project-supported'
  )),
  validated_score NUMERIC(5,2) NULL,
  last_updated TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (student_id, skill_name)
);

-- 6. assessments
CREATE TABLE IF NOT EXISTS public.assessments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  skill_name TEXT NOT NULL,
  difficulty TEXT NOT NULL CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
  status TEXT NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed')),
  is_reassessment BOOLEAN NOT NULL DEFAULT FALSE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ NULL
);

-- 7. assessment_questions
CREATE TABLE IF NOT EXISTS public.assessment_questions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  skill_name TEXT NOT NULL,
  difficulty TEXT NOT NULL CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
  question_type TEXT NOT NULL CHECK (question_type IN ('mcq', 'true_false', 'short_written', 'coding_concept')),
  prompt TEXT NOT NULL,
  options JSONB DEFAULT '[]'::jsonb,
  correct_answer TEXT DEFAULT '',
  rubric TEXT DEFAULT '',
  explanation TEXT DEFAULT '',
  max_points INTEGER NOT NULL DEFAULT 10,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 8. assessment_answers
CREATE TABLE IF NOT EXISTS public.assessment_answers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assessment_id UUID NOT NULL REFERENCES public.assessments(id) ON DELETE CASCADE,
  question_id UUID NOT NULL REFERENCES public.assessment_questions(id) ON DELETE CASCADE,
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  answer_text TEXT NOT NULL,
  is_correct BOOLEAN NULL,
  points_awarded NUMERIC(5,2) NOT NULL DEFAULT 0,
  feedback TEXT DEFAULT '',
  evaluation_mode TEXT NOT NULL DEFAULT 'objective',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 9. assessment_results
CREATE TABLE IF NOT EXISTS public.assessment_results (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assessment_id UUID UNIQUE NOT NULL REFERENCES public.assessments(id) ON DELETE CASCADE,
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  skill_name TEXT NOT NULL,
  difficulty TEXT NOT NULL,
  total_score NUMERIC(5,2) NOT NULL,
  max_score NUMERIC(5,2) NOT NULL,
  percentage NUMERIC(5,2) NOT NULL,
  feedback_summary TEXT NOT NULL DEFAULT '',
  evaluation_mode TEXT NOT NULL DEFAULT 'objective',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 10. job_roles
CREATE TABLE IF NOT EXISTS public.job_roles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title TEXT UNIQUE NOT NULL,
  description TEXT NOT NULL,
  experience_level TEXT NOT NULL DEFAULT 'Entry-Level / Intern',
  avg_learning_weeks INTEGER NOT NULL DEFAULT 12,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 11. role_skills
CREATE TABLE IF NOT EXISTS public.role_skills (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  role_id UUID NOT NULL REFERENCES public.job_roles(id) ON DELETE CASCADE,
  skill_name TEXT NOT NULL,
  required_level TEXT NOT NULL DEFAULT 'Intermediate' CHECK (required_level IN ('Beginner', 'Intermediate', 'Advanced')),
  weight INTEGER NOT NULL DEFAULT 1,
  is_core BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE (role_id, skill_name)
);

-- 12. roadmaps
CREATE TABLE IF NOT EXISTS public.roadmaps (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  role_id UUID NOT NULL REFERENCES public.job_roles(id) ON DELETE CASCADE,
  role_title TEXT NOT NULL,
  existing_skills TEXT[] DEFAULT '{}',
  missing_skills TEXT[] DEFAULT '{}',
  improvement_skills TEXT[] DEFAULT '{}',
  summary TEXT DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 14. resources (defined before roadmap_modules for optional references)
CREATE TABLE IF NOT EXISTS public.resources (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  skill_name TEXT NOT NULL,
  title TEXT NOT NULL,
  resource_type TEXT NOT NULL CHECK (resource_type IN ('documentation', 'video', 'course', 'practice')),
  url TEXT NOT NULL,
  provider TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 13. roadmap_modules
CREATE TABLE IF NOT EXISTS public.roadmap_modules (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  roadmap_id UUID NOT NULL REFERENCES public.roadmaps(id) ON DELETE CASCADE,
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  module_order INTEGER NOT NULL,
  title TEXT NOT NULL,
  target_skill TEXT NOT NULL,
  learning_objectives TEXT[] DEFAULT '{}',
  topics TEXT[] DEFAULT '{}',
  resources JSONB NOT NULL DEFAULT '[]'::jsonb,
  video_links JSONB NOT NULL DEFAULT '[]'::jsonb,
  doc_links JSONB NOT NULL DEFAULT '[]'::jsonb,
  practice_exercises TEXT[] DEFAULT '{}',
  practical_project TEXT NOT NULL DEFAULT '',
  is_completed BOOLEAN NOT NULL DEFAULT FALSE,
  completed_at TIMESTAMPTZ NULL
);

-- 15. projects
CREATE TABLE IF NOT EXISTS public.projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title TEXT UNIQUE NOT NULL,
  description TEXT NOT NULL,
  difficulty TEXT NOT NULL CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
  skills_covered TEXT[] DEFAULT '{}',
  target_roles TEXT[] DEFAULT '{}',
  learning_outcomes TEXT[] DEFAULT '{}',
  suggested_features TEXT[] DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 16. student_projects
CREATE TABLE IF NOT EXISTS public.student_projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'completed' CHECK (status IN ('in_progress', 'completed')),
  evidence_notes TEXT NOT NULL DEFAULT '',
  repo_or_demo_url TEXT DEFAULT '',
  completed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (student_id, project_id)
);

-- 17. opportunities
CREATE TABLE IF NOT EXISTS public.opportunities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title TEXT NOT NULL,
  company TEXT NOT NULL,
  opportunity_type TEXT NOT NULL CHECK (opportunity_type IN ('Internship', 'Full-Time', 'Part-Time', 'Apprenticeship')),
  role_category TEXT NOT NULL,
  description TEXT NOT NULL,
  required_skills TEXT[] DEFAULT '{}',
  location TEXT NOT NULL,
  eligibility TEXT NOT NULL,
  application_url TEXT NOT NULL DEFAULT '',
  source_label TEXT NOT NULL DEFAULT 'Sample MVP Listing',
  is_sample BOOLEAN NOT NULL DEFAULT TRUE,
  last_checked_at DATE NOT NULL DEFAULT CURRENT_DATE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_conversations_student ON public.conversations(student_id);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON public.messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_student_skills_student ON public.student_skills(student_id);
CREATE INDEX IF NOT EXISTS idx_assessments_student ON public.assessments(student_id);
CREATE INDEX IF NOT EXISTS idx_assessment_results_student ON public.assessment_results(student_id, skill_name);
CREATE INDEX IF NOT EXISTS idx_roadmaps_student ON public.roadmaps(student_id);
CREATE INDEX IF NOT EXISTS idx_roadmap_modules_roadmap ON public.roadmap_modules(roadmap_id);
CREATE INDEX IF NOT EXISTS idx_student_projects_student ON public.student_projects(student_id);

-- Enable Row Level Security on all tables
ALTER TABLE public.students ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessment_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessment_answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assessment_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.job_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.role_skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.roadmaps ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.roadmap_modules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.resources ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.opportunities ENABLE ROW LEVEL SECURITY;

-- Private student-owned policies (students see only their own rows; admins see all)
CREATE POLICY "students_select_own_or_admin" ON public.students
  FOR SELECT USING (auth.uid() = auth_user_id OR public.is_admin(auth.uid()));

CREATE POLICY "students_update_own_safe" ON public.students
  FOR UPDATE USING (auth.uid() = auth_user_id)
  WITH CHECK (auth.uid() = auth_user_id AND role = (SELECT role FROM public.students WHERE auth_user_id = auth.uid()));

CREATE POLICY "students_insert_self" ON public.students
  FOR INSERT WITH CHECK (auth.uid() = auth_user_id AND role = 'student');

CREATE POLICY "conversations_owner_or_admin" ON public.conversations
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "messages_owner_or_admin" ON public.messages
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "student_skills_owner_or_admin" ON public.student_skills
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "assessments_owner_or_admin" ON public.assessments
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "assessment_answers_owner_or_admin" ON public.assessment_answers
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "assessment_results_owner_or_admin" ON public.assessment_results
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "roadmaps_owner_or_admin" ON public.roadmaps
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "roadmap_modules_owner_or_admin" ON public.roadmap_modules
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

CREATE POLICY "student_projects_owner_or_admin" ON public.student_projects
  FOR ALL USING (
    student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid())
    OR public.is_admin(auth.uid())
  );

-- Public/authenticated catalogue read policies, admin write policies
CREATE POLICY "catalogue_skills_read" ON public.skills FOR SELECT TO authenticated USING (true);
CREATE POLICY "catalogue_skills_admin" ON public.skills FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "catalogue_questions_read" ON public.assessment_questions FOR SELECT TO authenticated USING (true);
CREATE POLICY "catalogue_questions_admin" ON public.assessment_questions FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "catalogue_roles_read" ON public.job_roles FOR SELECT TO authenticated USING (true);
CREATE POLICY "catalogue_roles_admin" ON public.job_roles FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "catalogue_role_skills_read" ON public.role_skills FOR SELECT TO authenticated USING (true);
CREATE POLICY "catalogue_role_skills_admin" ON public.role_skills FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "catalogue_resources_read" ON public.resources FOR SELECT TO authenticated USING (true);
CREATE POLICY "catalogue_resources_admin" ON public.resources FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "catalogue_projects_read" ON public.projects FOR SELECT TO authenticated USING (true);
CREATE POLICY "catalogue_projects_admin" ON public.projects FOR ALL USING (public.is_admin(auth.uid()));

CREATE POLICY "catalogue_opportunities_read" ON public.opportunities FOR SELECT TO authenticated USING (true);
CREATE POLICY "catalogue_opportunities_admin" ON public.opportunities FOR ALL USING (public.is_admin(auth.uid()));
