-- Persistent storage hardening for restart-safe BuildBid state
-- Adds durable tables for estimate snapshots, jobs, audit logs, and credit history.

-- Ensure credits remain persistent and never silently null
DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'profiles'
      AND column_name = 'credits'
  ) THEN
    UPDATE public.profiles
    SET credits = COALESCE(credits, 10)
    WHERE credits IS NULL;
  END IF;
END $$;

-- Estimate history/snapshots for recovery and rollback
CREATE TABLE IF NOT EXISTS public.estimate_snapshots (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  estimate_id uuid REFERENCES public.estimates(id) ON DELETE CASCADE,
  project_name text NOT NULL,
  payload jsonb NOT NULL,
  version integer DEFAULT 1,
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_estimate_snapshots_estimate_id ON public.estimate_snapshots(estimate_id);
CREATE INDEX IF NOT EXISTS idx_estimate_snapshots_created_at ON public.estimate_snapshots(created_at);

-- Agent job persistence (ensures background job history survives restarts)
CREATE TABLE IF NOT EXISTS public.agent_jobs (
  id text PRIMARY KEY,
  type text NOT NULL,
  status text NOT NULL CHECK (status IN ('pending', 'running', 'completed', 'failed', 'cancelled')),
  "userId" text,
  "orgId" text,
  "estimateId" text,
  input jsonb NOT NULL DEFAULT '{}'::jsonb,
  output jsonb,
  error text,
  progress integer DEFAULT 0,
  "createdAt" timestamptz DEFAULT now(),
  "startedAt" timestamptz,
  "completedAt" timestamptz,
  "retryCount" integer DEFAULT 0,
  "maxRetries" integer DEFAULT 3
);

CREATE INDEX IF NOT EXISTS idx_agent_jobs_status_createdat ON public.agent_jobs(status, "createdAt");
CREATE INDEX IF NOT EXISTS idx_agent_jobs_estimateId ON public.agent_jobs("estimateId");
CREATE INDEX IF NOT EXISTS idx_agent_jobs_userId ON public.agent_jobs("userId");

-- Agent calculation audit trail
CREATE TABLE IF NOT EXISTS public.ai_calculation_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  estimate_id uuid REFERENCES public.estimates(id) ON DELETE CASCADE,
  user_id uuid,
  action text NOT NULL,
  input_data jsonb,
  output_data jsonb,
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_ai_calculation_logs_estimate_id ON public.ai_calculation_logs(estimate_id);
CREATE INDEX IF NOT EXISTS idx_ai_calculation_logs_created_at ON public.ai_calculation_logs(created_at);

-- Credit transaction ledger (survives across restarts)
CREATE TABLE IF NOT EXISTS public.credit_transactions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  amount integer NOT NULL,
  reason text DEFAULT 'estimate_generation',
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_credit_transactions_user_id ON public.credit_transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_credit_transactions_created_at ON public.credit_transactions(created_at);
