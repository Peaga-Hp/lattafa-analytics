select
    deal_id,
    lead_id,
    account_id,
    owner_user_id,
    created_at,
    stage,
    monthly_amount,
    term_months,
    discount_pct,
    closed_at,
    lost_reason
from {{ source('raw_crm', 'deals') }}
