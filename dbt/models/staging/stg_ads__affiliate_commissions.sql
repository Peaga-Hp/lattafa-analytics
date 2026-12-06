select
    commission_id,
    order_id,
    campaign_name,
    sale_date,
    sale_amount_brl,
    commission_brl,
    status
from {{ source('raw_ads', 'affiliate_commissions') }}
