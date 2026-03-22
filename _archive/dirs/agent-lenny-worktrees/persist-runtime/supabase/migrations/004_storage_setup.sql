-- Storage bucket for blueprints
-- Run in Supabase SQL Editor (storage schema)

insert into storage.buckets (id, name, public)
values ('blueprints', 'blueprints', true)
on conflict (id) do nothing;

-- Allow authenticated users to upload
do $$ begin
  create policy "Authenticated users can upload blueprints"
    on storage.objects for insert
    with check (
      bucket_id = 'blueprints'
      and auth.role() = 'authenticated'
    );
exception when duplicate_object then null;
end $$;

-- Allow anyone to read (public bucket for demo)
do $$ begin
  create policy "Anyone can view blueprints"
    on storage.objects for select
    using (bucket_id = 'blueprints');
exception when duplicate_object then null;
end $$;

-- Allow anon uploads for demo mode
do $$ begin
  create policy "Anon can upload for demo"
    on storage.objects for insert
    with check (
      bucket_id = 'blueprints'
      and auth.role() = 'anon'
    );
exception when duplicate_object then null;
end $$;
