select
    move_id,
    store_code,
    sku,
    moved_on,
    move_type,
    quantity
from {{ source('raw_retail', 'stock_moves') }}
