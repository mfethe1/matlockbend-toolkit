-- Migration: Agent Audit Log + Chat Sessions
-- Description: Tables for the embedded AI agent's audit trail and conversation persistence

-- ============================================================
-- AI Agent Audit Log
-- Records every tool call made by the agent, with inputs and results
-- ============================================================
CREATE TABLE IF NOT EXISTS public.ai_agent_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
  estimate_id uuid REFERENCES public.estimates(id) ON DELETE CASCADE,
  user_message text,
  agent_reply text,
  tool_calls jsonb DEFAULT '[]'::jsonb,
  credits_used integer DEFAULT 0,
  created_at timestamptz DEFAULT now()
);

ALTER TABLE public.ai_agent_logs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own agent logs"
  ON public.ai_agent_logs FOR SELECT
  USING (auth.uid() = user_id);

CREATE INDEX idx_agent_logs_user ON public.ai_agent_logs(user_id);
CREATE INDEX idx_agent_logs_estimate ON public.ai_agent_logs(estimate_id);
CREATE INDEX idx_agent_logs_created ON public.ai_agent_logs(created_at DESC);

-- ============================================================
-- Chat Sessions (conversation persistence per estimate)
-- ============================================================
CREATE TABLE IF NOT EXISTS public.chat_sessions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid REFERENCES public.profiles(id) ON DELETE CASCADE,
  estimate_id uuid REFERENCES public.estimates(id) ON DELETE CASCADE,
  messages jsonb DEFAULT '[]'::jsonb,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now(),
  UNIQUE(user_id, estimate_id)
);

ALTER TABLE public.chat_sessions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can manage own chat sessions"
  ON public.chat_sessions FOR ALL
  USING (auth.uid() = user_id);

CREATE TRIGGER chat_sessions_updated_at
  BEFORE UPDATE ON public.chat_sessions
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at();
