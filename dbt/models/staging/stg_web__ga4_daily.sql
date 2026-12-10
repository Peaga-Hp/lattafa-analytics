select
    event_date,
    utm_campaign,
    sessions,
    add_to_cart,
    begin_checkout,
    purchase
from {{ source('raw_web', 'ga4_daily') }}
