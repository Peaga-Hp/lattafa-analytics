select
    segments_date,
    campaign_name,
    customer_currency_code,
    metrics_cost_micros,
    {{ from_micros('metrics_cost_micros') }} as cost
from {{ source('raw_ads', 'google_ads_daily') }}
