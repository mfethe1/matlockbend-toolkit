-- Share tokens for public estimate links
-- Allows unauthenticated access to specific estimates via unique token

-- Add share_token column
ALTER TABLE public.estimates
ADD COLUMN IF NOT EXISTS share_token text UNIQUE;

-- Index for fast token lookups
CREATE INDEX IF NOT EXISTS idx_estimates_share_token
ON public.estimates(share_token) WHERE share_token IS NOT NULL;

-- Drop permissive policy if it exists
DROP POLICY IF EXISTS "Anyone can view shared estimates" ON public.estimates;

-- RLS policy: unauthenticated users must present a matching share token header.
-- Supabase/PostgREST exposes request headers via current_setting('request.headers', true).
-- Expected header: x-share-token: <token>
CREATE POLICY "Anyone can view shared estimates"
  ON public.estimates FOR SELECT
  USING (
    share_token IS NOT NULL
    AND share_token = NULLIF(
      (current_setting('request.headers', true)::json ->> 'x-share-token'),
      ''
    )
  );

-- Function to generate a random 12-char alphanumeric token
CREATE OR REPLACE FUNCTION generate_share_token()
RETURNS text AS $$
DECLARE
  chars text := 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  result text := '';
  i integer;
BEGIN
  FOR i IN 1..12 LOOP
    result := result || substr(chars, floor(random() * length(chars) + 1)::integer, 1);
  END LOOP;
  RETURN result;
END;
$$ LANGUAGE plpgsql;
