select
    contract_id,
    deal_id,
    {{ only_digits('cnpj') }} as cnpj,
    signed_on,
    start_month,
    term_months,
    discount_pct,
    {{ parse_brl('total_value') }} as total_value,
    canceled_on
from {{ source('raw_billing', 'contracts') }}
