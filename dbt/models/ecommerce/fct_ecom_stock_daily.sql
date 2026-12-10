-- SKU x day in the e-commerce's distribution centre (step 3.4): what arrived from the purchase orders, what left on the
-- online orders, what came back, and the stock at the opening and the close of the day. The starting point is the
-- inventory count; a SKU launched in the period starts with its launch purchase order. Online orders are the B2C ones
-- with a campaign (the PDV counters have their own stock): units leave on the order date of every order paid (status
-- paid or later refunded) and come back on the first full refund. Also the units on the way and the next arrival as
-- the day closes, for the restock countdown.
with days as (
    select d.date_day
    from {{ ref('dim_date') }} d
    where d.date_day between (select min(counted_on) from {{ ref('stg_logistics__inventory_counts') }})
                         and (select max(date_day) from {{ ref('fct_orders') }})
),
skus as (
    select distinct sku from {{ ref('stg_logistics__purchase_orders') }}
    union select distinct sku from {{ ref('stg_logistics__inventory_counts') }}
),
counted as (
    select sku, counted_on as date_day, sum(quantity) as units_counted
    from {{ ref('stg_logistics__inventory_counts') }} group by 1, 2
),
received as (
    select sku, received_on as date_day, sum(quantity) as units_in,
        sum(quantity) filter (where po_type = 'emergencia') as units_emergency
    from {{ ref('stg_logistics__purchase_orders') }}
    where received_on is not null
    group by 1, 2
),
online_items as (
    select p.sku, i.order_id, i.date_day, i.status, i.quantity
    from {{ ref('fct_order_items') }} i
    join {{ ref('dim_channel') }} c using (channel_key)
    join {{ ref('dim_product_b2c') }} p using (product_key)
    where c.channel <> 'pdv_fisico' and i.status in ('paid', 'refunded')
),
sold as (
    select sku, date_day, sum(quantity) as units_sold from online_items group by 1, 2
),
first_refund as (
    select order_id, min((refunded_at at time zone 'America/Sao_Paulo')::date) as date_day
    from {{ ref('stg_shop__refunds') }}
    where refund_type = 'refund'
    group by 1
),
returned as (
    select i.sku, r.date_day, sum(i.quantity) as units_returned
    from online_items i
    join first_refund r using (order_id)
    where i.status = 'refunded'
    group by 1, 2
),
grid as (
    select s.sku, d.date_day,
        coalesce(k.units_counted, 0) + coalesce(e.units_in, 0) as units_in,
        coalesce(e.units_emergency, 0) as units_emergency,
        coalesce(so.units_sold, 0) as units_sold,
        coalesce(r.units_returned, 0) as units_returned
    from skus s
    cross join days d
    left join counted k using (sku, date_day)
    left join received e using (sku, date_day)
    left join sold so using (sku, date_day)
    left join returned r using (sku, date_day)
),
stock as (
    select
        sku, date_day,
        sum(units_in - units_sold + units_returned) over w - (units_in - units_sold + units_returned) as stock_open,
        units_in, units_emergency, units_sold, units_returned,
        sum(units_in - units_sold + units_returned) over w as stock_close
    from grid
    window w as (partition by sku order by date_day rows between unbounded preceding and current row)
)
select
    s.*,
    coalesce(w.units_on_order, 0) as units_on_order,
    w.next_arrival_on
from stock s
left join lateral (
    select sum(p.quantity) as units_on_order, min(p.expected_on) as next_arrival_on
    from {{ ref('stg_logistics__purchase_orders') }} p
    where p.sku = s.sku and p.ordered_on <= s.date_day and coalesce(p.received_on, '9999-12-31') > s.date_day
) w on true
