-- BuildBid Initial Schema
-- Run this in Supabase SQL Editor or via CLI migration

-- Enable UUID generation
-- uuid-ossp not needed, Supabase has gen_random_uuid() built-in

-- ============================================================
-- Users (minimal auth — Supabase Auth handles the heavy lifting)
-- ============================================================
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text,
  full_name text,
  company text,
  created_at timestamptz default now()
);

-- RLS: users can only read/update their own profile
alter table public.profiles enable row level security;

create policy "Users can view own profile"
  on public.profiles for select
  using (auth.uid() = id);

create policy "Users can update own profile"
  on public.profiles for update
  using (auth.uid() = id);

-- Auto-create profile on signup
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, email, full_name)
  values (new.id, new.email, new.raw_user_meta_data->>'full_name');
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ============================================================
-- Estimates
-- ============================================================
create table if not exists public.estimates (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.profiles(id) on delete set null,
  project_name text not null default 'Untitled Project',
  status text not null default 'processing'
    check (status in ('processing', 'review', 'finalized')),
  blueprint_url text,
  data jsonb not null default '{}'::jsonb,
  -- data contains: { rooms: Room[], lineItems: LineItem[], subtotal, markup, total }
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

alter table public.estimates enable row level security;

create policy "Users can view own estimates"
  on public.estimates for select
  using (auth.uid() = user_id);

create policy "Users can insert own estimates"
  on public.estimates for insert
  with check (auth.uid() = user_id);

create policy "Users can update own estimates"
  on public.estimates for update
  using (auth.uid() = user_id);

-- Allow anonymous/demo estimates (user_id = null) to be read by anyone
create policy "Anyone can view demo estimates"
  on public.estimates for select
  using (user_id is null);

-- Updated_at trigger
create or replace function public.update_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

create trigger estimates_updated_at
  before update on public.estimates
  for each row execute function public.update_updated_at();

-- ============================================================
-- Cost Database (seed with residential construction items)
-- ============================================================
create table if not exists public.cost_items (
  id uuid primary key default gen_random_uuid(),
  category text not null,        -- e.g. 'Framing', 'Electrical', 'Plumbing'
  subcategory text,              -- e.g. 'Rough-in', 'Finish'
  description text not null,     -- e.g. '2x4 Wall Framing'
  unit text not null,            -- e.g. 'sqft', 'lf', 'ea'
  unit_cost numeric(10,2) not null,
  region text default 'US-National',
  source text,                   -- e.g. 'RSMeans 2024', 'Manual'
  updated_at timestamptz default now()
);

-- Cost items are read-only for regular users
alter table public.cost_items enable row level security;

create policy "Anyone can read cost items"
  on public.cost_items for select
  using (true);

-- Index for fast category lookups
create index idx_cost_items_category on public.cost_items(category);
