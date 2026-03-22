-- Migration: Civil/Utility Cost Database Support & Project Routing
-- Description: Upgrades the schema from residential-only to multi-domain (Civil, Commercial, Industrial, Residential)
-- Author: Macklemore

-- 1. Create Project Types Enum
DO $$ BEGIN
    CREATE TYPE project_domain AS ENUM ('residential', 'commercial', 'civil', 'industrial');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- 2. Upgrade the Estimates Table
ALTER TABLE public.estimates 
ADD COLUMN IF NOT EXISTS project_type project_domain DEFAULT 'residential';

-- 3. Upgrade the Cost Items Table (Cost Database)
ALTER TABLE public.cost_items 
ADD COLUMN IF NOT EXISTS project_domain project_domain DEFAULT 'residential',
ADD COLUMN IF NOT EXISTS cost_variance_min numeric(10,2),
ADD COLUMN IF NOT EXISTS cost_variance_max numeric(10,2),
ADD COLUMN IF NOT EXISTS driving_variables jsonb DEFAULT '{}'::jsonb;

-- 4. Create an index for faster cross-domain querying
CREATE INDEX IF NOT EXISTS idx_cost_items_domain ON public.cost_items(project_domain);
CREATE INDEX IF NOT EXISTS idx_cost_items_category_domain ON public.cost_items(project_domain, category);

-- 5. Insert initial Civil/Utility seed data (for testing the $480K -> $1.8M fix)
INSERT INTO public.cost_items 
  (project_domain, category, subcategory, description, unit, unit_cost, cost_variance_min, cost_variance_max, driving_variables, source)
VALUES
  ('civil', 'Sewer', 'Main Line', '8" PVC SDR-26 sewer by depth', 'lf', 55.00, 32.00, 85.00, '{"depth_ft": "0-16"}', 'Market Average 2026'),
  ('civil', 'Sewer', 'Main Line', '8" DIP sewer by depth', 'lf', 48.00, 42.00, 55.00, '{"depth_ft": "0-16"}', 'Market Average 2026'),
  ('civil', 'Sewer', 'Laterals', '6" PVC laterals', 'lf', 38.00, 30.00, 45.00, '{}', 'Market Average 2026'),
  ('civil', 'Sewer', 'Manholes', '48" Manhole Base + Frame', 'ea', 1850.00, 1500.00, 2200.00, '{}', 'Market Average 2026'),
  ('civil', 'Sewer', 'Manholes', '48" Manhole Vertical Foot', 'vf', 310.00, 280.00, 360.00, '{}', 'Market Average 2026'),
  ('civil', 'Crossings', 'Jack & Bore', 'Jack & bore crossings', 'lf', 385.00, 300.00, 500.00, '{"soil_type": "all"}', 'Market Average 2026'),
  ('civil', 'Earthwork', 'Bedding', 'Bedding material', 'tn', 28.50, 22.00, 35.00, '{}', 'Market Average 2026')
ON CONFLICT DO NOTHING;
