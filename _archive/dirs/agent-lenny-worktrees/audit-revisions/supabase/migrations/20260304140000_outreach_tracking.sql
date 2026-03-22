-- Migration to track outreach emails sent to users

CREATE TABLE IF NOT EXISTS outreach_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    email_type TEXT NOT NULL,
    sent_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, email_type)
);

-- RLS Policies
ALTER TABLE outreach_tracking ENABLE ROW LEVEL SECURITY;

-- Allow read access for the specific user
CREATE POLICY "Users can view their own outreach records"
    ON outreach_tracking FOR SELECT
    USING (auth.uid() = user_id);

-- Service role will bypass RLS to insert records
