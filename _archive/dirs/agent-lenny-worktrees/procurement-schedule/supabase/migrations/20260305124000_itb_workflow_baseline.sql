-- ITB workflow baseline: trade-scoped invites + subcontractor bid submissions

create table if not exists public.itb_invites (
  id uuid primary key default gen_random_uuid(),
  estimate_id uuid not null references public.estimates(id) on delete cascade,
  division_code text not null,
  division_name text not null,
  trade_label text not null,
  subcontractor_email text not null,
  subcontractor_name text,
  invite_token text not null unique,
  status text not null default 'sent' check (status in ('sent','opened','responded','expired')),
  scoped_snapshot jsonb not null default '{}'::jsonb,
  created_by uuid not null references public.profiles(id) on delete cascade,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_itb_invites_created_by on public.itb_invites(created_by);
create index if not exists idx_itb_invites_estimate_division on public.itb_invites(estimate_id, division_code);

create table if not exists public.itb_bid_submissions (
  id uuid primary key default gen_random_uuid(),
  invite_id uuid not null unique references public.itb_invites(id) on delete cascade,
  estimate_id uuid not null references public.estimates(id) on delete cascade,
  division_code text not null,
  quoted_amount numeric(12,2) not null check (quoted_amount >= 0),
  lead_time_days integer,
  exclusions text,
  notes text,
  bidder_name text,
  bidder_email text,
  submitted_at timestamptz not null default now()
);

create index if not exists idx_itb_bid_submissions_estimate_division on public.itb_bid_submissions(estimate_id, division_code);

alter table public.itb_invites enable row level security;
alter table public.itb_bid_submissions enable row level security;

create policy "gc can read own itb invites"
  on public.itb_invites for select
  using (auth.uid() = created_by);

create policy "gc can create own itb invites"
  on public.itb_invites for insert
  with check (auth.uid() = created_by);

create policy "gc can update own itb invites"
  on public.itb_invites for update
  using (auth.uid() = created_by);

create policy "gc can read submissions for own invites"
  on public.itb_bid_submissions for select
  using (
    exists (
      select 1 from public.itb_invites i
      where i.id = itb_bid_submissions.invite_id
        and i.created_by = auth.uid()
    )
  );

-- keep submission insert service-role/token based via API route;
-- anonymous users do not get direct table insert rights.

create trigger itb_invites_updated_at
  before update on public.itb_invites
  for each row execute function public.update_updated_at();
