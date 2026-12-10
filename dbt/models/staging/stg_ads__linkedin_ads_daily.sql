select
    date_range_start,
    campaign_name,
    cost_in_usd,
    impressions,
    clicks
from {{ source('raw_ads', 'linkedin_ads_daily') }}
