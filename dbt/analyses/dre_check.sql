-- One month of the administrative DRE calculated by hand, from staging and seeds only (no intermediate, no marts
-- except the compared one). Every difference must be zero. Run with `make dre-check`.
{% set month = "date '2026-03-01'" %}
with rate as (select aliquota from {{ ref('aliquotas') }} where vigencia_inicio <= {{ month }} order by 1 desc limit 1),
orders as (
    select o.order_id, o.status, o.total_amount,
        (o.created_at at time zone 'America/Sao_Paulo')::date as order_date,
        round((o.items_amount - o.coupon_discount - o.payment_discount) * coalesce((
            select q.buy_rate from {{ ref('stg_fx__ptax_daily') }} q
            where q.currency = o.currency and q.quote_date <= (o.created_at at time zone 'America/Sao_Paulo')::date
            order by q.quote_date desc limit 1), 1), 2) as net_brl,
        o.shipping_fee * coalesce((
            select q.buy_rate from {{ ref('stg_fx__ptax_daily') }} q
            where q.currency = o.currency and q.quote_date <= (o.created_at at time zone 'America/Sao_Paulo')::date
            order by q.quote_date desc limit 1), 1) as fee_brl
    from {{ ref('stg_shop__orders') }} o
    where o.status in ('paid', 'refunded')
),
sold as (select * from orders where date_trunc('month', order_date) = {{ month }}),
refunded as (
    select o.order_id, o.order_date, o.net_brl * r.amount / o.total_amount as net_brl, r.amount / o.total_amount as share,
        round(o.fee_brl * r.amount / o.total_amount, 2) as fee_returned
    from {{ ref('stg_shop__refunds') }} r
    join orders o using (order_id)
    where date_trunc('month', r.refunded_at at time zone 'America/Sao_Paulo') = {{ month }}
),
item_cost as (
    select i.order_id, i.quantity * c.unit_cost_brl as cost, date_trunc('month', o.order_date)::date as sale_month
    from {{ ref('stg_shop__order_items') }} i
    join orders o using (order_id)
    join {{ ref('stg_shop__products') }} p using (product_id)
    join {{ ref('stg_finance__product_costs') }} c
      on c.product_code = p.sku and c.cost_month = date_trunc('month', o.order_date)::date
),
hand as (
    select
        (select sum(net_brl) from sold) - coalesce((select sum(net_brl) from refunded), 0)
            + (select sum(amount) from {{ ref('stg_billing__invoices') }} where competence_month = {{ month }}) as revenue,
        (select sum(cost) from item_cost where sale_month = {{ month }})
            - coalesce((select sum(k.cost * r.share) from item_cost k join refunded r using (order_id)), 0)
            + (select sum(i.quantity * c.unit_cost_brl)
               from {{ ref('stg_billing__invoices') }} v
               join {{ ref('stg_billing__contract_items') }} i using (contract_id)
               join {{ ref('stg_billing__b2b_products') }} p using (product_id)
               join {{ ref('stg_finance__product_costs') }} c on c.product_code = p.product_code and c.cost_month = {{ month }}
               where v.competence_month = {{ month }}) as cogs,
        (select sum(freight_cost_brl) from {{ ref('stg_logistics__freight_charges') }}
          where date_trunc('month', shipped_on) = {{ month }}) as shipping_cost,
        (select sum(round(fee_brl, 2)) from sold) - coalesce((select sum(fee_returned) from refunded), 0) as fee_charged,
        (select sum(case when s.currency = 'BRL' then s.amount else round(s.amount * (
                    select q.sell_rate from {{ ref('stg_fx__ptax_daily') }} q
                    where q.currency = s.currency and q.quote_date <= s.day order by q.quote_date desc limit 1), 2) end)
         from (
            select date_start as day, account_currency as currency, spend as amount from {{ ref('stg_ads__meta_ads_daily') }}
            union all select segments_date, customer_currency_code, cost from {{ ref('stg_ads__google_ads_daily') }}
            union all select stat_time_day, 'BRL', spend from {{ ref('stg_ads__tiktok_ads_daily') }}
            union all select date_range_start, 'USD', cost_in_usd from {{ ref('stg_ads__linkedin_ads_daily') }}
            union all select paid_on, 'BRL', amount_brl from {{ ref('stg_ads__influencer_payments') }}
            union all select sale_date, 'BRL', commission_brl from {{ ref('stg_ads__affiliate_commissions') }} where status = 'approved'
            union all select event_date, 'BRL', cost_brl from {{ ref('stg_ads__trade_show_costs') }}
         ) s where date_trunc('month', s.day) = {{ month }}) as marketing,
        (select sum(base_salary + commission + employer_charges) from {{ ref('stg_finance__payroll_monthly') }}
          where payroll_month = {{ month }}) as payroll
),
result as (
    select h.*, h.revenue * (select aliquota from rate) as taxes,
        h.revenue - h.revenue * (select aliquota from rate) - h.cogs - (h.shipping_cost - h.fee_charged) - h.marketing - h.payroll as operating_profit
    from hand h
),
mart as (select * from {{ ref('mart_admin_monthly') }} where month = {{ month }})
select line, round(by_hand, 2) as by_hand, round(in_mart, 2) as in_mart, round(by_hand - in_mart, 2) as difference
from result h
cross join mart m
cross join lateral (values
    (1, 'revenue', h.revenue, m.revenue),
    (2, 'taxes', h.taxes, m.taxes),
    (3, 'cogs', h.cogs, m.cogs),
    (4, 'shipping_cost', h.shipping_cost, m.shipping_cost),
    (5, 'shipping_fee', h.fee_charged, m.shipping_fee_charged),
    (6, 'marketing', h.marketing, m.marketing),
    (7, 'payroll', h.payroll, m.commercial_team + m.other_payroll),
    (8, 'operating_profit', h.operating_profit, m.operating_profit)
) v(position, line, by_hand, in_mart)
order by position
