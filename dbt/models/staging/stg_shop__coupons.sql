select
    coupon_code,
    discount_type,
    discount_value,
    valid_from,
    valid_to
from {{ source('raw_shop', 'coupons') }}
