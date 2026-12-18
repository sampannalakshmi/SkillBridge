-- SkillBridge Migration 005:
-- Upgrade existing opportunities table for Live Job Vacancies & add job_sync_logs

ALTER TABLE public.opportunities
  ADD COLUMN IF NOT EXISTS provider_name TEXT NOT NULL DEFAULT 'Sample MVP Listing',
  ADD COLUMN IF NOT EXISTS provider_job_id TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS company_logo_url TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS work_mode TEXT NOT NULL DEFAULT 'Not specified',
  ADD COLUMN IF NOT EXISTS employment_type TEXT NOT NULL DEFAULT 'Internship',
  ADD COLUMN IF NOT EXISTS experience_level TEXT NOT NULL DEFAULT 'Not provided',
  ADD COLUMN IF NOT EXISTS posting_date TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS application_deadline TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS source_url TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS job_status TEXT NOT NULL DEFAULT 'Active' CHECK (job_status IN ('Active', 'Expired', 'Closed', 'Verification pending')),
  ADD COLUMN IF NOT EXISTS first_fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  ADD COLUMN IF NOT EXISTS last_verified_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  ADD COLUMN IF NOT EXISTS last_updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  ADD COLUMN IF NOT EXISTS expiry_date TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS missing_sync_count INTEGER NOT NULL DEFAULT 0;

CREATE UNIQUE INDEX IF NOT EXISTS idx_opportunities_provider_unique
  ON public.opportunities(provider_name, provider_job_id)
  WHERE provider_job_id <> '';

CREATE INDEX IF NOT EXISTS idx_opportunities_status_role
  ON public.opportunities(job_status, role_category);

CREATE TABLE IF NOT EXISTS public.job_sync_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  trigger_type TEXT NOT NULL DEFAULT 'manual' CHECK (trigger_type IN ('scheduled', 'manual', 'cron')),
  status TEXT NOT NULL DEFAULT 'success' CHECK (status IN ('success', 'partial', 'failed')),
  providers_attempted TEXT[] NOT NULL DEFAULT '{}',
  jobs_fetched INTEGER NOT NULL DEFAULT 0,
  jobs_inserted INTEGER NOT NULL DEFAULT 0,
  jobs_updated INTEGER NOT NULL DEFAULT 0,
  jobs_pending INTEGER NOT NULL DEFAULT 0,
  error_logs JSONB NOT NULL DEFAULT '[]'::jsonb,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE public.job_sync_logs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "job_sync_logs_admin_only" ON public.job_sync_logs
  FOR ALL USING (public.is_admin(auth.uid()));
