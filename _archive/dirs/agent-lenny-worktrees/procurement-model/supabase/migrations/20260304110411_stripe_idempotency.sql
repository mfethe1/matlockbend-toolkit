CREATE TABLE IF NOT EXISTS public.stripe_events (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Enable RLS but restrict all to service role
ALTER TABLE public.stripe_events ENABLE ROW LEVEL SECURITY;

-- Create an RPC to safely increment credits if the event hasn't been processed
CREATE OR REPLACE FUNCTION public.increment_user_credits(
  p_user_id UUID,
  p_credits INT,
  p_event_id TEXT,
  p_event_type TEXT
) RETURNS JSONB AS $$
DECLARE
  v_new_balance INT;
BEGIN
  -- 1. Check if event exists (idempotency key)
  IF EXISTS (SELECT 1 FROM public.stripe_events WHERE id = p_event_id) THEN
    RETURN jsonb_build_object('status', 'already_processed');
  END IF;

  -- 2. Insert event to prevent future processing
  INSERT INTO public.stripe_events (id, type) VALUES (p_event_id, p_event_type);

  -- 3. Atomically increment the user's credits
  UPDATE public.profiles
  SET 
    credits = COALESCE(credits, 0) + p_credits,
    updated_at = now()
  WHERE id = p_user_id
  RETURNING credits INTO v_new_balance;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'User profile not found';
  END IF;

  RETURN jsonb_build_object(
    'status', 'success',
    'new_balance', v_new_balance
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
