select
    account_id,
    {{ only_digits('cnpj') }} as cnpj,
    account_type,
    {{ clean_uf('state') }} as state,
    created_at
from {{ source('raw_crm', 'accounts') }}
