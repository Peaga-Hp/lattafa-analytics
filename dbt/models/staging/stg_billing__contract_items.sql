select
    contract_id,
    line_number,
    product_id,
    quantity,
    {{ parse_brl('monthly_amount') }} as monthly_amount
from {{ source('raw_billing', 'contract_items') }}
