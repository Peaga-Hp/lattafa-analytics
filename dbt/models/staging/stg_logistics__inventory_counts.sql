select
    count_id,
    sku,
    counted_on,
    quantity
from {{ source('raw_logistics', 'inventory_counts') }}
