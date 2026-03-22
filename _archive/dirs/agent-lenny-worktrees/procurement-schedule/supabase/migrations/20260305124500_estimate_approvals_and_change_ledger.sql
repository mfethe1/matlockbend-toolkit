-- Persisted estimate approvals + immutable change ledger

create table if not exists public.estimate_approvals (
  estimate_id uuid primary key references public.estimates(id) on delete cascade,
  approved_by uuid references public.profiles(id) on delete set null,
  approved_at timestamptz not null default now(),
  reason text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.estimate_approvals enable row level security;

create policy "Users can view own estimate approvals"
  on public.estimate_approvals for select
  using (
    exists (
      select 1 from public.estimates e
      where e.id = estimate_id and e.user_id = auth.uid()
    )
  );

create policy "Users can upsert own estimate approvals"
  on public.estimate_approvals for all
  using (
    exists (
      select 1 from public.estimates e
      where e.id = estimate_id and e.user_id = auth.uid()
    )
  )
  with check (
    exists (
      select 1 from public.estimates e
      where e.id = estimate_id and e.user_id = auth.uid()
    )
  );

create trigger estimate_approvals_updated_at
  before update on public.estimate_approvals
  for each row execute function public.update_updated_at();

create table if not exists public.estimate_change_events (
  id bigserial primary key,
  estimate_id uuid not null references public.estimates(id) on delete cascade,
  actor_user_id uuid references public.profiles(id) on delete set null,
  event_type text not null,
  details jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_estimate_change_events_estimate_id_created_at
  on public.estimate_change_events (estimate_id, created_at desc);

alter table public.estimate_change_events enable row level security;

create policy "Users can view own estimate change events"
  on public.estimate_change_events for select
  using (
    exists (
      select 1 from public.estimates e
      where e.id = estimate_id and e.user_id = auth.uid()
    )
  );

create policy "Users can insert own estimate change events"
  on public.estimate_change_events for insert
  with check (
    exists (
      select 1 from public.estimates e
      where e.id = estimate_id and e.user_id = auth.uid()
    )
  );

create or replace function public.prevent_estimate_change_event_mutation()
returns trigger
language plpgsql
as $$
begin
  raise exception 'estimate_change_events is append-only';
end;
$$;

create trigger estimate_change_events_no_update
  before update on public.estimate_change_events
  for each row execute function public.prevent_estimate_change_event_mutation();

create trigger estimate_change_events_no_delete
  before delete on public.estimate_change_events
  for each row execute function public.prevent_estimate_change_event_mutation();
