alter table public.users
  add column if not exists archived integer not null default 0;
