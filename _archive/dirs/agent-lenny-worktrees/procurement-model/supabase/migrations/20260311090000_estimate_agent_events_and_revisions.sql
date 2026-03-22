-- Agent mutation auditability + optimistic revision safety

-- 1) Monotonic revision token on estimates for optimistic concurrency.
alter table public.estimates
  add column if not exists revision integer not null default 0;

update public.estimates
set revision = coalesce(revision, 0)
where revision is null;

create index if not exists idx_estimates_revision on public.estimates (id, revision);

-- 2) Agent mutation event ledger (append-only).
create table if not exists public.estimate_agent_events (
  id bigserial primary key,
  estimate_id uuid not null references public.estimates(id) on delete cascade,
  actor_user_id uuid references public.profiles(id) on delete set null,
  source text not null,
  event_type text not null,
  expected_revision integer,
  resulting_revision integer,
  tool_calls jsonb not null default '[]'::jsonb,
  mutation_summary jsonb not null default '{}'::jsonb,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_estimate_agent_events_estimate_created
  on public.estimate_agent_events (estimate_id, created_at desc);

alter table public.estimate_agent_events enable row level security;

create policy "Users can view own estimate agent events"
  on public.estimate_agent_events for select
  using (
    exists (
      select 1 from public.estimates e
      where e.id = estimate_id and e.user_id = auth.uid()
    )
  );

create policy "Users can insert own estimate agent events"
  on public.estimate_agent_events for insert
  with check (
    exists (
      select 1 from public.estimates e
      where e.id = estimate_id and e.user_id = auth.uid()
    )
  );

create or replace function public.prevent_estimate_agent_event_mutation()
returns trigger
language plpgsql
as $$
begin
  raise exception 'estimate_agent_events is append-only';
end;
$$;

create trigger estimate_agent_events_no_update
  before update on public.estimate_agent_events
  for each row execute function public.prevent_estimate_agent_event_mutation();

create trigger estimate_agent_events_no_delete
  before delete on public.estimate_agent_events
  for each row execute function public.prevent_estimate_agent_event_mutation();
