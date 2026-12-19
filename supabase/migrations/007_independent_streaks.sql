-- SkillBridge Migration 007:
-- Two Strictly Independent Streak Systems: Skill Assessment Streak & Project Submission Streak

-- 1. streak_activities: Stores assessment and project qualifying events separately
CREATE TABLE IF NOT EXISTS public.streak_activities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  activity_type TEXT NOT NULL CHECK (activity_type IN ('assessment', 'project')),
  related_record_id TEXT NOT NULL,
  activity_date DATE NOT NULL DEFAULT CURRENT_DATE,
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (student_id, activity_type, related_record_id)
);

CREATE INDEX IF NOT EXISTS idx_streak_activities_lookup
  ON public.streak_activities(student_id, activity_type, occurred_at DESC);

-- 2. streak_milestones: Stores independently earned milestones (3, 7, 15, 30, 60 days)
-- Preserved permanently even if a current streak later breaks.
CREATE TABLE IF NOT EXISTS public.streak_milestones (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
  streak_type TEXT NOT NULL CHECK (streak_type IN ('assessment', 'project')),
  milestone_days INTEGER NOT NULL CHECK (milestone_days IN (3, 7, 15, 30, 60)),
  awarded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (student_id, streak_type, milestone_days)
);

CREATE INDEX IF NOT EXISTS idx_streak_milestones_lookup
  ON public.streak_milestones(student_id, streak_type, milestone_days ASC);

-- Allow 'draft' and 'submitted' statuses alongside 'in_progress' and 'completed' for student_projects
ALTER TABLE public.student_projects DROP CONSTRAINT IF EXISTS student_projects_status_check;
ALTER TABLE public.student_projects ADD CONSTRAINT student_projects_status_check
  CHECK (status IN ('draft', 'in_progress', 'submitted', 'completed'));

-- RLS Policies
ALTER TABLE public.streak_activities ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.streak_milestones ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Students read own streak activities" ON public.streak_activities
  FOR SELECT USING (student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid()));

CREATE POLICY "Admins read streak activities" ON public.streak_activities
  FOR SELECT USING (public.is_admin(auth.uid()));

CREATE POLICY "Students read own streak milestones" ON public.streak_milestones
  FOR SELECT USING (student_id IN (SELECT id FROM public.students WHERE auth_user_id = auth.uid()));

CREATE POLICY "Admins read streak milestones" ON public.streak_milestones
  FOR SELECT USING (public.is_admin(auth.uid()));
