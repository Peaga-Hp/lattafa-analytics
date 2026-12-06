select
    payment_id,
    campaign_name,
    paid_on,
    amount_brl
from {{ source('raw_ads', 'influencer_payments') }}
