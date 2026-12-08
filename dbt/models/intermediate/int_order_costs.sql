-- CMV of each e-commerce order: units x unit cost of the sale month.
select
    i.order_id,
    sum(i.quantity * c.unit_cost_brl) as cogs_brl
from {{ ref('stg_shop__order_items') }} i
join {{ ref('int_orders_enriched') }} o using (order_id)
join {{ ref('stg_shop__products') }} p using (product_id)
join {{ ref('stg_finance__product_costs') }} c
  on c.product_code = p.sku and c.cost_month = date_trunc('month', o.order_date)::date
group by 1
