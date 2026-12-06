select
    order_id,
    line_number,
    product_id,
    quantity,
    unit_price
from {{ source('raw_shop', 'order_items') }}
where order_id not in (select order_id from {{ source('raw_shop', 'orders') }} where customer_id in (select customer_id from {{ source('raw_shop', 'customers') }} where lower(btrim(email)) like '%@teste.com'))
