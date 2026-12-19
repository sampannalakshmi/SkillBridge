-- SkillBridge Migration 008:
-- Production PostgreSQL Alignment for Live Job Sync, Claimed Skills, and Streak Queries

-- 1. Allow 'Contract' employment/opportunity type from normalized Remotive/Arbeitnow feeds
ALTER TABLE public.opportunities DROP CONSTRAINT IF EXISTS opportunities_opportunity_type_check;
ALTER TABLE public.opportunities ADD CONSTRAINT opportunities_opportunity_type_check
  CHECK (opportunity_type IN ('Internship', 'Full-Time', 'Part-Time', 'Apprenticeship', 'Contract'));

-- 2. Helpful production indexes
CREATE INDEX IF NOT EXISTS idx_claimed_skills_status
  ON public.claimed_skills(student_id, verification_status);

CREATE INDEX IF NOT EXISTS idx_streak_activities_date
  ON public.streak_activities(student_id, activity_type, activity_date DESC);

CREATE INDEX IF NOT EXISTS idx_opportunities_provider_lookup
  ON public.opportunities(provider_name, is_sample, job_status);
