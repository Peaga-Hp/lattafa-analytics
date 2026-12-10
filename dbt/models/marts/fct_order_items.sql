select
    i.order_id, i.line_number,
    o.order_date as date_day,
    {{ dbt_utils.generate_surrogate_key(["coalesce(o.campaign_channel, 'pdv_fisico')"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["c.country_code", "coalesce(c.state, '--')"]) }} as geography_key,
    {{ dbt_utils.generate_surrogate_key(["o.customer_id"]) }} as customer_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(o.utm_campaign, 'sem_campanha')"]) }} as campaign_key,
    {{ dbt_utils.generate_surrogate_key(["i.product_id"]) }} as product_key,
    o.status, i.quantity, i.unit_price,
    round(i.quantity * i.unit_price * o.fx_rate_buy, 2) as gross_amount_brl
from {{ ref('stg_shop__order_items') }} i
join {{ ref('int_orders_enriched') }} o using (order_id)
join {{ ref('stg_shop__customers') }} c using (customer_id)
