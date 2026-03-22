-- Integration tokens + sync log for BuildBid third-party connectors

create extension if not exists pgcrypto;

create table if not exists public.integration_tokens (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  provider text not null check (provider in ('quickbooks', 'planswift', 'bluebeam', 'procore')),
  access_token text not null,
  refresh_token text,
  expires_at timestamptz,
  scopes text[] default '{}',
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique(user_id, provider)
);

create index if not exists idx_integration_tokens_user_provider
  on public.integration_tokens(user_id, provider);

create table if not exists public.integration_sync_log (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  provider text not null check (provider in ('quickbooks', 'planswift', 'bluebeam', 'procore')),
  status text not null check (status in ('success', 'error')),
  details jsonb not null default '{}'::jsonb,
  error_text text,
  created_at timestamptz not null default now()
);

create index if not exists idx_integration_sync_log_lookup
  on public.integration_sync_log(user_id, provider, created_at desc);

create or replace function public.set_updated_at_integration_tokens()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists trg_set_updated_at_integration_tokens on public.integration_tokens;
create trigger trg_set_updated_at_integration_tokens
before update on public.integration_tokens
for each row
execute function public.set_updated_at_integration_tokens();

alter table public.integration_tokens enable row level security;
alter table public.integration_sync_log enable row level security;

drop policy if exists "integration_tokens_select_own" on public.integration_tokens;
create policy "integration_tokens_select_own"
on public.integration_tokens
for select
using (auth.uid() = user_id);

drop policy if exists "integration_tokens_write_own" on public.integration_tokens;
create policy "integration_tokens_write_own"
on public.integration_tokens
for all
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

drop policy if exists "integration_sync_log_select_own" on public.integration_sync_log;
create policy "integration_sync_log_select_own"
on public.integration_sync_log
for select
using (auth.uid() = user_id);

drop policy if exists "integration_sync_log_write_own" on public.integration_sync_log;
create policy "integration_sync_log_write_own"
on public.integration_sync_log
for all
using (auth.uid() = user_id)
with check (auth.uid() = user_id);
