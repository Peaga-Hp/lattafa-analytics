-- A contract or SQL may be missing from mart_seller_targets only when its owner had already left the company before
-- that month (nobody holds a target for it). Any other missing owner-month is a lost sale.
with actuals as (
    select 'contracts_won' as kpi, owner_user_id as user_id,
        date_trunc('month', closed_at at time zone 'America/Sao_Paulo')::date as month
    from {{ ref('stg_crm__deals') }} where stage = 'won'
    union all
    select 'sqls', owner_user_id, date_trunc('month', sql_at at time zone 'America/Sao_Paulo')::date
    from {{ ref('stg_crm__leads') }} where sql_at is not null
)
select a.*
from actuals a
left join {{ ref('mart_seller_targets') }} m on m.user_id = a.user_id and m.month = a.month and m.kpi = a.kpi
left join {{ ref('stg_crm__users') }} u on u.user_id = a.user_id
where m.user_id is null and not coalesce(u.terminated_on <= a.month, false)
