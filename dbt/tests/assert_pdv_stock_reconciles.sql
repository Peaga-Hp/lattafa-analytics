-- The daily PDV stock adds up to the source: every unit that entered the stores, every counter unit sold.
with fct as (select sum(units_in) as units_in, sum(units_sold) as units_sold from {{ ref('fct_pdv_daily') }}),
src as (select sum(quantity) as units_in from {{ ref('stg_retail__stock_moves') }}),
sales as (
    select sum(i.quantity) as units_sold
    from {{ ref('fct_order_items') }} i join {{ ref('dim_channel') }} c using (channel_key)
    where c.channel = 'pdv_fisico' and i.status in ('paid', 'refunded')
)
select * from fct, src, sales where fct.units_in <> src.units_in or fct.units_sold <> sales.units_sold
