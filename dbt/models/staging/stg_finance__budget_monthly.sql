select
    budget_month,
    kpi,
    business_line,
    channel,
    target_value
from {{ source('raw_finance', 'budget_monthly') }}
