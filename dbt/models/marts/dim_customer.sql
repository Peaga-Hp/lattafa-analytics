select {{ dbt_utils.generate_surrogate_key(["customer_id"]) }} as customer_key, customer_id, email, full_name,
    (created_at at time zone 'America/Sao_Paulo')::date as signup_date, country_code, state
from {{ ref('stg_shop__customers') }}
