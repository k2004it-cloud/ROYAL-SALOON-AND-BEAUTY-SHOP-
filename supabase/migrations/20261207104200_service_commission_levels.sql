alter table public.stylists
  add column if not exists commission_level text not null default 'amateur'
  check (commission_level in ('amateur', 'advanced', 'pro'));

create table if not exists public.service_commission_rates (
  catalog_item_id text not null references public.catalog_items(id) on delete cascade,
  commission_level text not null check (commission_level in ('amateur', 'advanced', 'pro')),
  commission_rate double precision not null check (commission_rate >= 0 and commission_rate <= 1),
  updated_at text not null,
  updated_by text not null default '',
  primary key (catalog_item_id, commission_level)
);

insert into public.service_commission_rates
  (catalog_item_id, commission_level, commission_rate, updated_at, updated_by)
select c.id, levels.commission_level, c.commission_rate, now()::text, ''
from public.catalog_items c
cross join (values ('amateur'), ('advanced'), ('pro')) as levels(commission_level)
where c.kind = 'service'
on conflict (catalog_item_id, commission_level) do nothing;

update public.catalog_items
set commission_rate = 0
where kind = 'product';

alter table public.service_commission_rates enable row level security;
