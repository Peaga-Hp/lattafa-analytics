select {{ dbt_utils.generate_surrogate_key(["product_id"]) }} as product_key, product_id, sku, product_name, category,
    list_price_brl, launched_on
from {{ ref('stg_shop__products') }}
