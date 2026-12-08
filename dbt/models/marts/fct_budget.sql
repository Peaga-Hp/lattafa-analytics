select
    budget_month as date_day, kpi, business_line,
    {{ dbt_utils.generate_surrogate_key(["channel"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["0"]) }} as seller_key,
    target_value
from {{ ref('stg_finance__budget_monthly') }}
union all
select
    target_month, kpi, 'b2b',
    {{ dbt_utils.generate_surrogate_key(["'all'"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(user_id, 0)"]) }} as seller_key,
    target_value
from {{ ref('stg_crm__sales_targets') }}
