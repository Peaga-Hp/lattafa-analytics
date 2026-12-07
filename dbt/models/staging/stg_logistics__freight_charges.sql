select
    shipment_id,
    reference,
    {{ order_number('reference') }} as order_id,
    {{ invoice_number('reference') }} as invoice_id,
    shipped_on,
    destination_country,
    destination_state,
    freight_cost_brl
from {{ source('raw_logistics', 'freight_charges') }}
