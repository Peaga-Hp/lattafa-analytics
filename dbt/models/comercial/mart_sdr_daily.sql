-- Each SDR per day (step 3.5): leads received, and of their leads the ones that became MQL, the meetings scheduled with
-- a closer (SAL) and the contracts won, each counted on the day it happened, for the SDR conversion (MQL to SAL).
with leads as (
    select owner_user_id as user_id,
        (created_at at time zone 'America/Sao_Paulo')::date as lead_day,
        (mql_at at time zone 'America/Sao_Paulo')::date as mql_day,
        (sql_at at time zone 'America/Sao_Paulo')::date as sal_day,
        (converted_at at time zone 'America/Sao_Paulo')::date as won_day
    from {{ ref('stg_crm__leads') }}
    where owner_user_id is not null
),
events as (
    select user_id, lead_day as date_day, 1 as leads, 0 as mqls, 0 as sals, 0 as wins from leads
    union all select user_id, mql_day, 0, 1, 0, 0 from leads where mql_day is not null
    union all select user_id, sal_day, 0, 0, 1, 0 from leads where sal_day is not null
    union all select user_id, won_day, 0, 0, 0, 1 from leads where won_day is not null
)
select user_id, date_day, sum(leads) as leads, sum(mqls) as mqls, sum(sals) as sals, sum(wins) as wins
from events
group by 1, 2
