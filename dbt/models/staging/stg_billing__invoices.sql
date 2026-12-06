select
    invoice_id,
    contract_id,
    competence_month,
    {{ parse_brl('amount') }} as amount
from {{ source('raw_billing', 'invoices') }}
