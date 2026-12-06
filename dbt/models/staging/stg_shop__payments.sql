-- Fixes 4 (dedupe, keep the last export) and 5 (test orders). Raw is untouched.
with ranked as (
  select *, row_number() over (partition by payment_id order by exported_at desc) as _rn
  from {{ source('raw_shop', 'payments') }}
  where order_id not in (select order_id from {{ source('raw_shop', 'orders') }} where customer_id in (select customer_id from {{ source('raw_shop', 'customers') }} where lower(btrim(email)) like '%@teste.com'))
)
select
    payment_id,
    order_id,
    attempt_number,
    method,
    installments,
    amount,
    status,
    created_at,
    exported_at
from ranked
where _rn = 1
