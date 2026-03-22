-- 1. Create a public profiles table that mirrors auth.users
create table if not exists public.profiles (
  id uuid references auth.users on delete cascade not null primary key,
  email text,
  credits integer default 10, -- 10 free credits
  created_at timestamptz default now()
);

-- 2. Enable Row Level Security (RLS) for profiles
alter table public.profiles enable row level security;

create policy "Users can view own profile"
  on profiles for select
  using (auth.uid() = id);

create policy "Users can update own profile"
  on profiles for update
  using (auth.uid() = id);

-- 3. Auto-create profile on signup (Trigger)
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, email)
  values (new.id, new.email);
  return new;
end;
$$ language plpgsql security definer;

-- Drop trigger if exists to avoid error on rerun
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

-- 4. Create estimates table for storing project data
create table if not exists public.estimates (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id) on delete cascade not null,
  project_name text,
  status text default 'review',
  data jsonb,
  created_at timestamptz default now()
);

-- 5. Enable RLS for estimates
alter table public.estimates enable row level security;

create policy "Users can view own estimates"
  on estimates for select
  using (auth.uid() = user_id);

create policy "Users can insert own estimates"
  on estimates for insert
  with check (auth.uid() = user_id);
