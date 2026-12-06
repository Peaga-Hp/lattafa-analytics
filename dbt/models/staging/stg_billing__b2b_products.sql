select
    product_id,
    product_code,
    product_name,
    {{ parse_brl('list_monthly_price') }} as list_monthly_price
from {{ source('raw_billing', 'b2b_products') }}
