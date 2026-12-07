-- Order + items + final payment + freight + campaign + exchange rate. Revenue in BRL: net = items - discounts, no shipping.
with items as (
    select order_id, count(*) as item_lines, sum(quantity) as units
    from {{ ref('stg_shop__order_items') }} group by 1
),
paid as (
    select distinct on (order_id) order_id, payment_id, method, installments, amount as paid_amount
    from {{ ref('stg_shop__payments') }} where status = 'approved'
    order by order_id, attempt_number desc
),
attempts as (
    select order_id, count(*) as payment_attempts from {{ ref('stg_shop__payments') }} group by 1
),
freight as (
    select order_id, sum(freight_cost_brl) as freight_cost_brl from {{ ref('stg_logistics__freight_charges') }}
    where order_id is not null group by 1
),
orders as (
    select o.*, (o.created_at at time zone 'America/Sao_Paulo')::date as order_date
    from {{ ref('stg_shop__orders') }} o
)
select
    o.order_id, o.customer_id, o.created_at, o.order_date, o.status, o.currency,
    o.items_amount, o.coupon_discount, o.payment_discount, o.shipping_fee, o.total_amount,
    o.coupon_code, o.utm_source, o.utm_medium, o.utm_campaign,
    c.channel as campaign_channel,
    coalesce(i.item_lines, 0) as item_lines, coalesce(i.units, 0) as units,
    p.payment_id, p.method as payment_method, p.installments, coalesce(a.payment_attempts, 0) as payment_attempts,
    f.freight_cost_brl,
    coalesce(fx.buy_rate, 1) as fx_rate_buy,
    round((o.items_amount - o.coupon_discount - o.payment_discount) * coalesce(fx.buy_rate, 1), 2) as net_revenue_brl,
    round(o.total_amount * coalesce(fx.buy_rate, 1), 2) as total_brl
from orders o
left join items i using (order_id)
left join paid p using (order_id)
left join attempts a using (order_id)
left join freight f using (order_id)
left join {{ ref('stg_ads__campaigns') }} c on c.campaign_name = o.utm_campaign
left join {{ ref('int_fx_rates') }} fx on fx.currency = o.currency and fx.day = o.order_date
