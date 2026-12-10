select
    stat_time_day,
    campaign_name,
    spend,
    impressions,
    clicks
from {{ source('raw_ads', 'tiktok_ads_daily') }}
