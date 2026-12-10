select
    o.order_id,
    o.order_date as date_day,
    {{ dbt_utils.generate_surrogate_key(["coalesce(o.campaign_channel, 'pdv_fisico')"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["c.country_code", "coalesce(c.state, '--')"]) }} as geography_key,
    {{ dbt_utils.generate_surrogate_key(["o.customer_id"]) }} as customer_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(o.utm_campaign, 'sem_campanha')"]) }} as campaign_key,
    o.status, o.currency, o.payment_method, o.installments, o.payment_attempts, o.item_lines, o.units, o.fx_rate_buy,
    o.net_revenue_brl, o.total_brl, o.freight_cost_brl
from {{ ref('int_orders_enriched') }} o
join {{ ref('stg_shop__customers') }} c using (customer_id)
