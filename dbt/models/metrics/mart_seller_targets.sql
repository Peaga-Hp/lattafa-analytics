-- Seller targets against actuals (step 2.3): month x seller x KPI. SDR: SQLs of the leads they own, in the month of the
-- SQL. Closer: contracts won and revenue of the deals they own, in the month of closing.
-- Sales closed after their owner left have no target row; a dbt test checks that this is the only gap.
-- The unit of the new_revenue target is not defined: the config value matches the monthly fee sold, while the metric
-- dictionary counts the whole contract. Both actuals are kept and the status stays empty until that is decided.
with targets as (select user_id, target_month as month, kpi, target_value from {{ ref('stg_crm__sales_targets') }}),
sqls as (
    select owner_user_id as user_id, date_trunc('month', sql_at at time zone 'America/Sao_Paulo')::date as month, count(*) as n
    from {{ ref('stg_crm__leads') }} where sql_at is not null group by 1, 2
),
won as (
    select owner_user_id as user_id, date_trunc('month', closed_at at time zone 'America/Sao_Paulo')::date as month,
        count(*) as contracts, sum(monthly_amount) as monthly_fee, sum(monthly_amount * term_months) as total_value
    from {{ ref('stg_crm__deals') }} where stage = 'won' group by 1, 2
),
compared as (
    select
        t.month, t.user_id, u.full_name, u.role, t.kpi,
        case t.kpi when 'sqls' then coalesce(s.n, 0)
                   when 'contracts_won' then coalesce(w.contracts, 0)
                   else coalesce(w.total_value, 0) end as actual,
        case when t.kpi = 'new_revenue' then coalesce(w.monthly_fee, 0) end as actual_monthly_fee,
        t.target_value as target
    from targets t
    join {{ ref('stg_crm__users') }} u using (user_id)
    left join sqls s on s.user_id = t.user_id and s.month = t.month
    left join won w on w.user_id = t.user_id and w.month = t.month
)
select
    c.*,
    case when kpi <> 'new_revenue' then actual / nullif(target, 0) end as attainment,
    case when kpi = 'new_revenue' then null
         when actual / nullif(target, 0) >= 1 then 'green'
         when actual / nullif(target, 0) >= 0.9 then 'yellow'
         else 'red' end as status
from compared c
