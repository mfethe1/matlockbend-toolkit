-- =============================================================================
-- Enterprise Security Migration — BuildBid Phase 1
-- Adds: organizations, ai_calculation_logs, project_warnings tables
-- Adds: organization_id to profiles, estimates, cost_items
-- Enables: Row Level Security on all tables with proper policies
-- =============================================================================

-- 1. Create organizations table
CREATE TABLE IF NOT EXISTS organizations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  slug TEXT UNIQUE NOT NULL,
  plan TEXT DEFAULT 'starter',  -- starter, pro, enterprise
  created_at TIMESTAMPTZ DEFAULT NOW(),
  settings JSONB DEFAULT '{}'::jsonb
);

-- 2. Add organization_id to existing tables (nullable for now)
ALTER TABLE profiles ADD COLUMN IF NOT EXISTS organization_id UUID;
ALTER TABLE estimates ADD COLUMN IF NOT EXISTS organization_id UUID;
ALTER TABLE cost_items ADD COLUMN IF NOT EXISTS organization_id UUID;

-- 3. Create ai_calculation_logs table (immutable audit log)
CREATE TABLE IF NOT EXISTS ai_calculation_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  timestamp TIMESTAMPTZ DEFAULT NOW() NOT NULL,
  project_id UUID REFERENCES estimates(id),
  user_id UUID REFERENCES profiles(id),
  organization_id UUID,
  ai_model_version TEXT NOT NULL,
  raw_prompt TEXT,
  raw_response TEXT,
  formula_used TEXT,
  confidence_score NUMERIC(5,2),
  source_document_citation TEXT,
  line_item_id UUID,
  calculation_input JSONB,
  calculation_output JSONB,
  flags TEXT[],
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Make ai_calculation_logs append-only: revoke UPDATE and DELETE from authenticated role
REVOKE UPDATE, DELETE ON ai_calculation_logs FROM authenticated;

-- 4. Create project_warnings table
CREATE TABLE IF NOT EXISTS project_warnings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES estimates(id) NOT NULL,
  warning_type TEXT NOT NULL,  -- SPEC_CONTRADICTION, NIC_RISK, ADDENDUM_CHANGED, LOW_CONFIDENCE
  severity TEXT DEFAULT 'medium',  -- low, medium, high, critical
  description TEXT NOT NULL,
  blueprint_reference TEXT,  -- e.g. "Sheet C-3, Detail 4"
  spec_reference TEXT,
  resolved BOOLEAN DEFAULT FALSE,
  resolved_by UUID,
  resolved_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 5. Enable Row Level Security on all tables
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE estimates ENABLE ROW LEVEL SECURITY;
ALTER TABLE cost_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_calculation_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE project_warnings ENABLE ROW LEVEL SECURITY;
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;

-- 6. RLS Policies

-- Drop existing policies to avoid conflicts, then recreate
DO $$ BEGIN
  -- profiles policies
  DROP POLICY IF EXISTS "Users see own profile" ON profiles;
  DROP POLICY IF EXISTS "Users can view own profile" ON profiles;
  DROP POLICY IF EXISTS "Users can update own profile" ON profiles;
  DROP POLICY IF EXISTS "Users can insert own profile" ON profiles;
  -- estimates policies
  DROP POLICY IF EXISTS "Users see own estimates" ON estimates;
  DROP POLICY IF EXISTS "Users can view own estimates" ON estimates;
  DROP POLICY IF EXISTS "Users can insert own estimates" ON estimates;
  DROP POLICY IF EXISTS "Users can update own estimates" ON estimates;
  DROP POLICY IF EXISTS "Anyone can view anonymous estimates" ON estimates;
  -- cost_items policies
  DROP POLICY IF EXISTS "Users see own cost items" ON cost_items;
  DROP POLICY IF EXISTS "Anyone can read cost items" ON cost_items;
  DROP POLICY IF EXISTS "cost_items_read_all" ON cost_items;
END $$;

-- profiles: users can only see/modify their own profile
CREATE POLICY "Users see own profile"
  ON profiles FOR ALL
  USING (auth.uid() = id);

-- estimates: users see only their own estimates
CREATE POLICY "Users see own estimates"
  ON estimates FOR ALL
  USING (auth.uid() = user_id);

-- cost_items: shared reference data, readable by all authenticated users
CREATE POLICY "Authenticated users read cost items"
  ON cost_items FOR SELECT
  USING (auth.role() = 'authenticated');

-- ai_calculation_logs: users see their own logs, can only insert their own
CREATE POLICY "Users see own logs"
  ON ai_calculation_logs FOR SELECT
  USING (user_id = auth.uid());

CREATE POLICY "Users insert own logs"
  ON ai_calculation_logs FOR INSERT
  WITH CHECK (user_id = auth.uid());

-- project_warnings: users see warnings for their projects
CREATE POLICY "Users see own warnings"
  ON project_warnings FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM estimates
      WHERE estimates.id = project_warnings.project_id
      AND estimates.user_id = auth.uid()
    )
  );

-- organizations: placeholder policy (org members will be added in Phase 2)
CREATE POLICY "Org members see own org"
  ON organizations FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM profiles
      WHERE profiles.organization_id = organizations.id
      AND profiles.id = auth.uid()
    )
  );

-- 7. Performance indexes
CREATE INDEX IF NOT EXISTS idx_estimates_user_id ON estimates(user_id);
CREATE INDEX IF NOT EXISTS idx_estimates_org_id ON estimates(organization_id);
CREATE INDEX IF NOT EXISTS idx_ai_logs_project_id ON ai_calculation_logs(project_id);
CREATE INDEX IF NOT EXISTS idx_ai_logs_user_id ON ai_calculation_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_warnings_project_id ON project_warnings(project_id);
CREATE INDEX IF NOT EXISTS idx_profiles_org_id ON profiles(organization_id);
