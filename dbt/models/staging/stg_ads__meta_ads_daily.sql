select
    date_start,
    campaign_name,
    account_currency,
    spend,
    impressions,
    clicks
from {{ source('raw_ads', 'meta_ads_daily') }}
