select
    change_id,
    deal_id,
    from_stage,
    to_stage,
    changed_at
from {{ source('raw_crm', 'deal_stage_changes') }}
