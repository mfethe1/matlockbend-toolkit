-- Migration: Continuous Learning Tables
-- The system gets smarter over time by recording:
--   1. User corrections to AI-generated estimates
--   2. Bid outcomes (win/loss/delta)
--   3. Pricing observations from all sources

-- ============================================================
-- Cost Corrections — every time a user fixes an AI price
-- ============================================================
CREATE TABLE IF NOT EXISTS public.cost_corrections (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  original_description text NOT NULL,
  original_unit_cost numeric(12,2),
  corrected_unit_cost numeric(12,2) NOT NULL,
  corrected_by text DEFAULT 'user' CHECK (corrected_by IN ('user', 'agent', 'market_data')),
  project_domain text,
  region text DEFAULT 'National Average',
  reason text,
  created_at timestamptz DEFAULT now()
);

CREATE INDEX idx_cost_corrections_desc ON public.cost_corrections USING gin (to_tsvector('english', original_description));
CREATE INDEX idx_cost_corrections_domain_region ON public.cost_corrections(project_domain, region);

ALTER TABLE public.cost_corrections ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Service role can manage cost corrections"
  ON public.cost_corrections FOR ALL USING (true);

-- ============================================================
-- Bid Outcomes — win/loss tracking for calibration
-- ============================================================
CREATE TABLE IF NOT EXISTS public.bid_outcomes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  estimate_id uuid REFERENCES public.estimates(id) ON DELETE SET NULL,
  project_domain text,
  total_bid numeric(14,2),
  outcome text CHECK (outcome IN ('won', 'lost', 'no_bid', 'pending')),
  winning_bid numeric(14,2),
  delta_percent numeric(6,2),
  region text DEFAULT 'National Average',
  created_at timestamptz DEFAULT now()
);

CREATE INDEX idx_bid_outcomes_domain_region ON public.bid_outcomes(project_domain, region);
CREATE INDEX idx_bid_outcomes_outcome ON public.bid_outcomes(outcome);

ALTER TABLE public.bid_outcomes ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Authenticated users can manage bid outcomes"
  ON public.bid_outcomes FOR ALL USING (true);

-- ============================================================
-- Pricing Observations — market data from all sources
-- ============================================================
CREATE TABLE IF NOT EXISTS public.pricing_observations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  cost_item_id text,
  description text NOT NULL,
  observed_cost numeric(12,2) NOT NULL,
  source text CHECK (source IN ('user_edit', 'market_api', 'bid_result', 'subcontractor_quote')),
  region text DEFAULT 'National Average',
  project_domain text,
  created_at timestamptz DEFAULT now()
);

CREATE INDEX idx_pricing_obs_desc ON public.pricing_observations USING gin (to_tsvector('english', description));
CREATE INDEX idx_pricing_obs_domain_region ON public.pricing_observations(project_domain, region);

ALTER TABLE public.pricing_observations ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Service role can manage pricing observations"
  ON public.pricing_observations FOR ALL USING (true);
