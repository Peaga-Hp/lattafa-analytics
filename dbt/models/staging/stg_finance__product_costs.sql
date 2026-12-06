select
    product_code,
    cost_month,
    unit_cost_brl
from {{ source('raw_finance', 'product_costs') }}
