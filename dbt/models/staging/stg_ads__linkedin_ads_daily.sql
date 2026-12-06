select
    date_range_start,
    campaign_name,
    cost_in_usd
from {{ source('raw_ads', 'linkedin_ads_daily') }}
