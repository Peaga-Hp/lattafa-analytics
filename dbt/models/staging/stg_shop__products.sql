select
    product_id,
    sku,
    product_name,
    category,
    list_price_brl,
    launched_on
from {{ source('raw_shop', 'products') }}
