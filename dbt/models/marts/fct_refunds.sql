select
    r.refund_id, r.order_id,
    (r.refunded_at at time zone 'America/Sao_Paulo')::date as date_day,
    {{ dbt_utils.generate_surrogate_key(["coalesce(o.campaign_channel, 'pdv_fisico')"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["c.country_code", "coalesce(c.state, '--')"]) }} as geography_key,
    {{ dbt_utils.generate_surrogate_key(["o.customer_id"]) }} as customer_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(o.utm_campaign, 'sem_campanha')"]) }} as campaign_key,
    o.order_date, r.refund_type, o.currency, r.amount,
    round(r.amount * o.fx_rate_buy, 2) as amount_brl,
    round(o.net_revenue_brl * r.amount / o.total_amount, 2) as net_revenue_reversed_brl,
    round(o.shipping_fee * o.fx_rate_buy * r.amount / o.total_amount, 2) as shipping_fee_reversed_brl
from {{ ref('stg_shop__refunds') }} r
join {{ ref('int_orders_enriched') }} o using (order_id)
join {{ ref('stg_shop__customers') }} c using (customer_id)
