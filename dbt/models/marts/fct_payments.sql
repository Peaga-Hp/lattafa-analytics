select
    p.payment_id, p.order_id,
    (p.created_at at time zone 'America/Sao_Paulo')::date as date_day,
    {{ dbt_utils.generate_surrogate_key(["coalesce(o.campaign_channel, 'pdv_fisico')"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["o.customer_id"]) }} as customer_key,
    p.attempt_number, p.method, p.installments, p.status, p.amount,
    round(p.amount * o.fx_rate_buy, 2) as amount_brl
from {{ ref('stg_shop__payments') }} p
join {{ ref('int_orders_enriched') }} o using (order_id)
