select
    event_id,
    campaign_name,
    event_date,
    cost_brl
from {{ source('raw_ads', 'trade_show_costs') }}
