select
    spend_date as date_day,
    {{ dbt_utils.generate_surrogate_key(["channel"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(campaign_name, 'sem_campanha')"]) }} as campaign_key,
    platform, business_line,
    sum(spend_brl) as spend_brl
from {{ ref('int_marketing_spend_unified') }}
group by 1, 2, 3, 4, 5
