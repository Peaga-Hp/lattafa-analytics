-- One row per calendar day and currency, with the last quote published up to that day (rule K7).
-- Weekends and bank holidays carry the previous banking day.
with days as (
    select d::date as day from generate_series((select min(quote_date) from {{ ref('stg_fx__ptax_daily') }}), '2026-12-01'::date, interval '1 day') d
),
currencies as (select distinct currency from {{ ref('stg_fx__ptax_daily') }})
select
    days.day,
    currencies.currency,
    (select q.buy_rate from {{ ref('stg_fx__ptax_daily') }} q
      where q.currency = currencies.currency and q.quote_date <= days.day order by q.quote_date desc limit 1) as buy_rate,
    (select q.sell_rate from {{ ref('stg_fx__ptax_daily') }} q
      where q.currency = currencies.currency and q.quote_date <= days.day order by q.quote_date desc limit 1) as sell_rate
from days cross join currencies
