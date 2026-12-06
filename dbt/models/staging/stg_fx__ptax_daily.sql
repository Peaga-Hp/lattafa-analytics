select
    quote_date,
    currency,
    buy_rate,
    sell_rate
from {{ source('raw_fx', 'ptax_daily') }}
