select
    customer_id,
    {{ clean_email('email') }} as email,
    {{ clean_name('full_name') }} as full_name,
    created_at,
    country_code,
    {{ clean_uf('state') }} as state
from {{ source('raw_shop', 'customers') }}
where lower(btrim(email)) not like '%@teste.com'
