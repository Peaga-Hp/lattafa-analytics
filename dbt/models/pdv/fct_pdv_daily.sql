-- PDV x day (step 3.3, part 2): what entered the store, what left on the counter sales, what came back, and the
-- stock at the opening and the close of the day. Also the paid and refunded counter orders, for the refund rate.
-- Units leave on the order date of every order that was paid at the counter (status paid or later refunded) and
-- come back on the first full refund (refund_type refund: the bottle returns to the shelf; a chargeback does not).
with stores as (
    select pdv_id, geography_key from {{ ref('dim_pdv') }}
),
days as (
    select d.date_day
    from {{ ref('dim_date') }} d
    where d.date_day between (select min(moved_on) from {{ ref('stg_retail__stock_moves') }})
                         and (select max(date_day) from {{ ref('fct_orders') }})
),
entries as (
    select store_code as pdv_id, moved_on as date_day,
        sum(quantity) as units_in,
        sum(quantity) filter (where move_type = 'transferencia') as units_transfer
    from {{ ref('stg_retail__stock_moves') }}
    group by 1, 2
),
counter_items as (
    select s.pdv_id, i.order_id, i.date_day, i.status, i.quantity
    from {{ ref('fct_order_items') }} i
    join {{ ref('dim_channel') }} c using (channel_key)
    join stores s using (geography_key)
    where c.channel = 'pdv_fisico' and i.status in ('paid', 'refunded')
),
sold as (
    select pdv_id, date_day, sum(quantity) as units_sold from counter_items group by 1, 2
),
first_refund as (
    select order_id, min((refunded_at at time zone 'America/Sao_Paulo')::date) as date_day
    from {{ ref('stg_shop__refunds') }}
    where refund_type = 'refund'
    group by 1
),
returned as (
    select i.pdv_id, r.date_day, sum(i.quantity) as units_returned
    from counter_items i
    join first_refund r using (order_id)
    where i.status = 'refunded'
    group by 1, 2
),
orders as (
    select s.pdv_id, o.date_day,
        count(*) filter (where o.status = 'paid') as orders_paid,
        count(*) filter (where o.status = 'refunded') as orders_refunded
    from {{ ref('fct_orders') }} o
    join {{ ref('dim_channel') }} c using (channel_key)
    join stores s using (geography_key)
    where c.channel = 'pdv_fisico' and o.status in ('paid', 'refunded')
    group by 1, 2
),
grid as (
    select s.pdv_id, d.date_day,
        coalesce(e.units_in, 0) as units_in,
        coalesce(e.units_transfer, 0) as units_transfer,
        coalesce(so.units_sold, 0) as units_sold,
        coalesce(r.units_returned, 0) as units_returned,
        coalesce(o.orders_paid, 0) as orders_paid,
        coalesce(o.orders_refunded, 0) as orders_refunded
    from stores s
    cross join days d
    left join entries e using (pdv_id, date_day)
    left join sold so using (pdv_id, date_day)
    left join returned r using (pdv_id, date_day)
    left join orders o using (pdv_id, date_day)
)
select
    pdv_id, date_day,
    sum(units_in - units_sold + units_returned) over w - (units_in - units_sold + units_returned) as stock_open,
    units_in, units_transfer, units_sold, units_returned,
    sum(units_in - units_sold + units_returned) over w as stock_close,
    orders_paid, orders_refunded
from grid
window w as (partition by pdv_id order by date_day rows between unbounded preceding and current row)
