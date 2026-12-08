select {{ dbt_utils.generate_surrogate_key(["coalesce(campaign_name, 'sem_campanha')"]) }} as campaign_key, campaign_name, channel, business_line, start_date, end_date
from {{ ref('stg_ads__campaigns') }}
union all
select {{ dbt_utils.generate_surrogate_key(["'sem_campanha'"]) }}, 'sem_campanha', null, null, null, null
