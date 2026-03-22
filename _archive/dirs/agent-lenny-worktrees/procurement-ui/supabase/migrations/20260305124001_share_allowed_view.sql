-- Enforce least-privilege share links by persisting allowed view on each share token

ALTER TABLE public.estimates
ADD COLUMN IF NOT EXISTS allowed_view text NOT NULL DEFAULT 'contractor';

DO $$
BEGIN
  ALTER TABLE public.estimates
    ADD CONSTRAINT estimates_allowed_view_check
    CHECK (allowed_view IN ('contractor', 'customer', 'subcontractor'));
EXCEPTION
  WHEN duplicate_object THEN NULL;
END $$;

CREATE INDEX IF NOT EXISTS idx_estimates_share_allowed_view
ON public.estimates(share_token, allowed_view)
WHERE share_token IS NOT NULL;
