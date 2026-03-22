-- 1. Add subscription columns to profiles
alter table public.profiles add column if not exists subscription_tier text default 'free';
alter table public.profiles add column if not exists subscription_status text default 'inactive';
alter table public.profiles add column if not exists stripe_customer_id text;
alter table public.profiles add column if not exists stripe_subscription_id text;
alter table public.profiles add column if not exists subscription_current_period_end timestamptz;
alter table public.profiles add column if not exists monthly_credit_limit integer default 1;
alter table public.profiles add column if not exists credits_used_this_period integer default 0;

-- 2. Reduce free tier default credits from 10 to 1
alter table public.profiles alter column credits set default 1;

-- 3. Update signup trigger to give 1 free credit instead of 10
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, email, full_name, credits, subscription_tier, monthly_credit_limit)
  values (new.id, new.email, new.raw_user_meta_data->>'full_name', 1, 'free', 1)
  on conflict (id) do nothing;
  return new;
end;
$$ language plpgsql security definer;

-- 4. Subscription events log for audit trail
create table if not exists public.subscription_events (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id),
  event_type text not null, -- 'created', 'renewed', 'canceled', 'upgraded', 'downgraded', 'credits_refilled'
  stripe_event_id text unique, -- idempotency
  tier text,
  credits_added integer default 0,
  metadata jsonb default '{}',
  created_at timestamptz default now()
);

create index if not exists idx_subscription_events_user on public.subscription_events(user_id);
create index if not exists idx_subscription_events_stripe on public.subscription_events(stripe_event_id);

-- 5. Function to refill credits on subscription renewal
create or replace function public.refill_subscription_credits(
  p_user_id uuid,
  p_tier text,
  p_stripe_event_id text
)
returns jsonb as $$
declare
  v_credit_limit integer;
  v_existing record;
begin
  -- Idempotency check
  select id into v_existing from public.subscription_events
    where stripe_event_id = p_stripe_event_id;
  if found then
    return jsonb_build_object('status', 'already_processed');
  end if;

  -- Determine credit limit by tier
  v_credit_limit := case p_tier
    when 'starter' then 15
    when 'pro' then 50
    when 'enterprise' then 200
    else 1
  end;

  -- Reset credits to tier limit and reset usage counter
  update public.profiles
  set credits = v_credit_limit,
      credits_used_this_period = 0,
      monthly_credit_limit = v_credit_limit,
      subscription_tier = p_tier,
      updated_at = now()
  where id = p_user_id;

  -- Log the event
  insert into public.subscription_events (user_id, event_type, stripe_event_id, tier, credits_added)
  values (p_user_id, 'credits_refilled', p_stripe_event_id, p_tier, v_credit_limit);

  return jsonb_build_object('status', 'success', 'credits', v_credit_limit);
end;
$$ language plpgsql security definer;
