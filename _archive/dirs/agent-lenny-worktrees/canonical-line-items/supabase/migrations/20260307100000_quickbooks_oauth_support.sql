-- QuickBooks OAuth support: add realm_id to integration_tokens + CSRF state table

-- Add realm_id column for QBO company identifier
alter table public.integration_tokens
  add column if not exists realm_id text;

-- CSRF state table for OAuth flows (short-lived, cleaned up after use)
create table if not exists public.integration_states (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  provider text not null check (provider in ('quickbooks', 'planswift', 'bluebeam', 'procore')),
  state text not null,
  created_at timestamptz not null default now(),
  unique(user_id, provider)
);

create index if not exists idx_integration_states_lookup
  on public.integration_states(user_id, provider);

-- RLS: users can only access their own states
alter table public.integration_states enable row level security;

drop policy if exists "integration_states_select_own" on public.integration_states;
create policy "integration_states_select_own"
on public.integration_states
for select
using (auth.uid() = user_id);

drop policy if exists "integration_states_write_own" on public.integration_states;
create policy "integration_states_write_own"
on public.integration_states
for all
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- Auto-cleanup: delete states older than 10 minutes (run via pg_cron or app-level)
-- For now, the callback route deletes used states immediately.
