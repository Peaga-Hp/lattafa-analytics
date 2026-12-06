select
    lead_id,
    created_at,
    {{ clean_name('contact_name') }} as contact_name,
    {{ clean_email('email') }} as email,
    company_type,
    store_count,
    {{ clean_uf('state') }} as state,
    {{ clean_channel('lead_source', 'canal') }} as lead_source,
    utm_campaign,
    owner_user_id,
    status,
    mql_at,
    sql_at,
    converted_at,
    disqualified_at
from {{ source('raw_crm', 'leads') }}
