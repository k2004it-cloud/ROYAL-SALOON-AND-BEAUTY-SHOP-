alter table public.catalog_items
  add column if not exists loyalty_rewardable integer not null default 0
  check (loyalty_rewardable in (0, 1));

alter table public.ticket_items
  add column if not exists loyalty_rewardable integer not null default 0
  check (loyalty_rewardable in (0, 1));

-- Preserve the service details for loyalty points awarded before eligibility
-- was explicitly configured on the service catalog.
update public.ticket_items ti
set loyalty_rewardable = 1
from public.tickets t
where ti.ticket_id = t.id
  and ti.kind = 'service'
  and t.status = 'Paid'
  and t.loyalty_points_earned > 0;
