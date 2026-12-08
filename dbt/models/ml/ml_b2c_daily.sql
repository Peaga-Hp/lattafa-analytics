-- Daily B2C revenue with the calendar (step 2.4), for the forecast (2.6) and the alerts (2.7). Same definition as the
-- administrative revenue: purchases on the day of purchase, refunds on the day of the refund.
-- The demand effect of the seasonal seed is left out on purpose: it is what the generator used to create the peaks.
with days as (
    select date_day, weekday, is_weekend, month_start, seasonal_event
    from {{ ref('dim_date') }}
    where date_day between date '2025-12-01' and date '{{ var("data_end") }}'
),
sales as (
    select order_date as date_day, count(*) as orders, sum(net_revenue_brl) as sales_revenue
    from {{ ref('int_orders_enriched') }} where status in ('paid', 'refunded') group by 1
),
refunds as (
    select date_day, sum(net_revenue_reversed_brl) as refunded_revenue from {{ ref('fct_refunds') }} group by 1
),
events as (select data as event_date from {{ ref('datas_sazonais') }})
select
    d.date_day,
    coalesce(s.orders, 0) as orders,
    coalesce(s.sales_revenue, 0) as sales_revenue,
    coalesce(r.refunded_revenue, 0) as refunded_revenue,
    coalesce(s.sales_revenue, 0) - coalesce(r.refunded_revenue, 0) as revenue,
    d.weekday,
    d.is_weekend,
    extract(day from d.date_day)::int as day_of_month,
    d.month_start,
    d.seasonal_event,
    (select min(e.event_date) - d.date_day from events e where e.event_date >= d.date_day) as days_to_next_event
from days d
left join sales s using (date_day)
left join refunds r using (date_day)
