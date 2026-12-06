select
    user_id,
    target_month,
    kpi,
    target_value
from {{ source('raw_crm', 'sales_targets') }}
