-- Monthly Revenue: what happened and what is expected (step 2.8). Actual months come from the management DRE; the
-- months ahead come from ml.forecast_monthly. Component quarter_total sits on the first month of the quarter.
with admin as (select * from {{ ref('mart_admin_monthly') }}),
happened as (
    select month, 'total' as component, revenue as actual from admin
    union all select month, 'b2c', revenue_b2c from admin
    union all select month, 'b2b', revenue_b2b from admin
),
ahead as (select * from {{ source('ml', 'forecast_monthly') }})
select
    month, component, actual::numeric(14, 2) as actual,
    null::numeric(14, 2) as p10, null::numeric(14, 2) as p50, null::numeric(14, 2) as p90,
    null::numeric(14, 2) as target, null::numeric(5, 4) as probability_of_target
from happened
union all
select
    month, component, null,
    p10::numeric(14, 2), p50::numeric(14, 2), p90::numeric(14, 2),
    target::numeric(14, 2), probability_of_target::numeric(5, 4)
from ahead
