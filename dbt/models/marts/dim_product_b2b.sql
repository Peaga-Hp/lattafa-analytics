select {{ dbt_utils.generate_surrogate_key(["product_id"]) }} as product_key, product_id, product_code, product_name,
    list_monthly_price
from {{ ref('stg_billing__b2b_products') }}
