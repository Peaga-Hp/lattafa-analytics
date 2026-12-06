select
    refund_id,
    order_id,
    refund_type,
    amount,
    refunded_at
from {{ source('raw_shop', 'refunds') }}
