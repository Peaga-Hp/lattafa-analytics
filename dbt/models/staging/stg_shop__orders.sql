select
    order_id,
    customer_id,
    {{ to_sao_paulo('created_at') }} as created_at,
    status,
    currency,
    items_amount,
    coupon_discount,
    payment_discount,
    shipping_fee,
    total_amount,
    coupon_code,
    {{ clean_channel('utm_source', 'utm_source') }} as utm_source,
    utm_medium,
    utm_campaign
from {{ source('raw_shop', 'orders') }}
where order_id not in (select order_id from {{ source('raw_shop', 'orders') }} where customer_id in (select customer_id from {{ source('raw_shop', 'customers') }} where lower(btrim(email)) like '%@teste.com'))
