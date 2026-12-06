select
    date_start,
    campaign_name,
    account_currency,
    spend
from {{ source('raw_ads', 'meta_ads_daily') }}
