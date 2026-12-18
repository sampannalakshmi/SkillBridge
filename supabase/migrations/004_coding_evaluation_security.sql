-- SkillBridge Migration 004:
-- Secure separation of student-visible problem statements vs admin-only reference solutions & scoring criteria

ALTER TABLE public.coding_questions
  ADD COLUMN IF NOT EXISTS requirements TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS scoring_criteria TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS reference_solutions JSONB NOT NULL DEFAULT '{}'::jsonb,
  ADD COLUMN IF NOT EXISTS admin_notes TEXT NOT NULL DEFAULT '';

-- Enforce strict student-facing view / RLS safety:
-- Students read coding_questions via backend API which strips reference_solutions and admin_notes.
