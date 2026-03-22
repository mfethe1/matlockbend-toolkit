-- Add credits and premium columns if profiles already exists from 001
alter table public.profiles add column if not exists credits integer default 10;
alter table public.profiles add column if not exists is_premium boolean default false;
alter table public.profiles add column if not exists updated_at timestamptz default now();

-- Trigger to create profile on signup
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, email, full_name, credits)
  values (new.id, new.email, new.raw_user_meta_data->>'full_name', 10);
  return new;
end;
$$ language plpgsql security definer;

create or replace trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

-- Credit deduction function (safe decrement)
create or replace function deduct_credits(uid uuid, amount int)
returns boolean as $$
declare
  current_credits int;
begin
  select credits into current_credits from public.profiles where id = uid;
  if current_credits >= amount then
    update public.profiles set credits = credits - amount where id = uid;
    return true;
  else
    return false;
  end if;
end;
$$ language plpgsql security definer;
