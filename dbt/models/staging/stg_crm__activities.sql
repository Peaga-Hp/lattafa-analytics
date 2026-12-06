select
    activity_id,
    lead_id,
    deal_id,
    user_id,
    activity_type,
    outcome,
    {{ to_sao_paulo('occurred_at') }} as occurred_at
from {{ source('raw_crm', 'activities') }}
