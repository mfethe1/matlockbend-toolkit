create table if not exists public.usage_events (
  id uuid primary key default gen_random_uuid(),
  route text not null,
  event_name text not null,
  status_code integer not null,
  success boolean not null default false,
  blocked boolean not null default false,
  estimate_id uuid null references public.estimates(id) on delete set null,
  user_id uuid null references public.profiles(id) on delete set null,
  user_email text null,
  subscription_tier text null,
  subscription_status text null,
  payment_status text null,
  credits integer null,
  monthly_credit_limit integer null,
  credits_used_this_period integer null,
  raw_input jsonb not null default '{}'::jsonb,
  upload_refs jsonb not null default '[]'::jsonb,
  generated_output jsonb not null default '{}'::jsonb,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_usage_events_created_at on public.usage_events(created_at desc);
create index if not exists idx_usage_events_route_created_at on public.usage_events(route, created_at desc);
create index if not exists idx_usage_events_user_id on public.usage_events(user_id);
