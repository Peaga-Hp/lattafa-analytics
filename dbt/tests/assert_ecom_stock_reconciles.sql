-- The daily CD stock adds up to the sources: every unit counted or received, every online unit sold.
with fct as (select sum(units_in) as units_in, sum(units_sold) as units_sold from {{ ref('fct_ecom_stock_daily') }}),
src as (
    select (select sum(quantity) from {{ ref('stg_logistics__inventory_counts') }})
         + (select sum(quantity) from {{ ref('stg_logistics__purchase_orders') }} where received_on is not null) as units_in
),
sales as (
    select sum(i.quantity) as units_sold
    from {{ ref('fct_order_items') }} i join {{ ref('dim_channel') }} c using (channel_key)
    where c.channel <> 'pdv_fisico' and i.status in ('paid', 'refunded')
)
select * from fct, src, sales where fct.units_in <> src.units_in or fct.units_sold <> sales.units_sold
