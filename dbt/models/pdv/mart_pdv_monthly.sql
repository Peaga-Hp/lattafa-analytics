-- PDV x month: paid counter sales, units and net revenue (BRL), plus the best-selling product of the PDV in the month.
with sales as (
    select p.pdv_id, date_trunc('month', o.date_day)::date as month, o.order_id, o.units, o.net_revenue_brl
    from {{ ref('fct_orders') }} o
    join {{ ref('dim_channel') }} c using (channel_key)
    join {{ ref('dim_pdv') }} p using (geography_key)
    where c.channel = 'pdv_fisico' and o.status = 'paid'
),
items as (
    select p.pdv_id, date_trunc('month', i.date_day)::date as month, i.product_key, sum(i.quantity) as units
    from {{ ref('fct_order_items') }} i
    join {{ ref('dim_channel') }} c using (channel_key)
    join {{ ref('dim_pdv') }} p using (geography_key)
    where c.channel = 'pdv_fisico' and i.status = 'paid'
    group by 1, 2, 3
),
top as (
    select distinct on (pdv_id, month) pdv_id, month, product_key, units as top_units
    from items order by pdv_id, month, units desc, product_key
)
select s.pdv_id, s.month, count(*) as orders, sum(s.units) as units, round(sum(s.net_revenue_brl), 2) as net_revenue_brl,
    t.product_key as top_product_key, t.top_units
from sales s
left join top t using (pdv_id, month)
group by s.pdv_id, s.month, t.product_key, t.top_units
