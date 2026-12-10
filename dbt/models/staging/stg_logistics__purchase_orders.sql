select
    po_id,
    sku,
    po_type,
    ordered_on,
    expected_on,
    received_on,
    quantity
from {{ source('raw_logistics', 'purchase_orders') }}
