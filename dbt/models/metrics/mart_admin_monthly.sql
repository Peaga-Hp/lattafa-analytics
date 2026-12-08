-- Administrative DRE (step 2.2): one row per month, each amount in the month it happens. B2C sales count in the month
-- of purchase and refunds in the month of the refund; B2B counts the invoices of the month. The shipping fee charged to
-- the customer is deducted from the carrier cost (shipping_net), which is the transport line of the DRE.
with months as (
    select distinct month_start as month from {{ ref('dim_date') }} where date_day between '2025-12-01' and '2026-11-30'
),
sales as (
    select date_trunc('month', o.order_date)::date as month, sum(o.net_revenue_brl) as revenue, sum(c.cogs_brl) as cogs,
        sum(round(o.shipping_fee * o.fx_rate_buy, 2)) as shipping_fee
    from {{ ref('int_orders_enriched') }} o
    left join {{ ref('int_order_costs') }} c using (order_id)
    where o.status in ('paid', 'refunded')
    group by 1
),
refunds as (
    select date_trunc('month', r.date_day)::date as month, sum(r.net_revenue_reversed_brl) as revenue,
        sum(c.cogs_brl * r.amount / o.total_amount) as cogs,
        sum(r.shipping_fee_reversed_brl) as shipping_fee
    from {{ ref('fct_refunds') }} r
    join {{ ref('int_orders_enriched') }} o using (order_id)
    join {{ ref('int_order_costs') }} c using (order_id)
    group by 1
),
b2b as (
    select competence_month as month, sum(amount) as revenue from {{ ref('stg_billing__invoices') }} group by 1
),
b2b_cogs as (
    select v.competence_month as month, sum(i.quantity * c.unit_cost_brl) as cogs
    from {{ ref('stg_billing__invoices') }} v
    join {{ ref('stg_billing__contract_items') }} i using (contract_id)
    join {{ ref('stg_billing__b2b_products') }} p using (product_id)
    join {{ ref('stg_finance__product_costs') }} c on c.product_code = p.product_code and c.cost_month = v.competence_month
    group by 1
),
freight as (
    select date_trunc('month', shipped_on)::date as month, sum(freight_cost_brl) as shipping_cost,
        coalesce(sum(freight_cost_brl) filter (where order_id is not null), 0) as shipping_cost_b2c
    from {{ ref('stg_logistics__freight_charges') }} group by 1
),
media as (
    select date_trunc('month', spend_date)::date as month, sum(spend_brl) as marketing,
        coalesce(sum(spend_brl) filter (where business_line = 'b2c'), 0) as marketing_b2c
    from {{ ref('int_marketing_spend_unified') }} group by 1
),
payroll as (
    select payroll_month as month,
        coalesce(sum(base_salary + commission + employer_charges) filter (where area = 'commercial'), 0) as commercial_team,
        coalesce(sum(base_salary + commission + employer_charges) filter (where area <> 'commercial'), 0) as other_payroll
    from {{ ref('stg_finance__payroll_monthly') }} group by 1
),
acquired as (
    select month, sum(gross_profit) as ltv_month from {{ ref('mart_acquisition_monthly') }} group by 1
),
base as (
    select
        m.month,
        coalesce(s.revenue, 0) - coalesce(r.revenue, 0) as revenue_b2c,
        coalesce(b.revenue, 0) as revenue_b2b,
        coalesce(s.cogs, 0) - coalesce(r.cogs, 0) + coalesce(g.cogs, 0) as cogs,
        coalesce(s.cogs, 0) - coalesce(r.cogs, 0) as cogs_b2c,
        coalesce(f.shipping_cost, 0) as shipping_cost,
        coalesce(f.shipping_cost_b2c, 0) as shipping_cost_b2c,
        coalesce(k.marketing_b2c, 0) as marketing_b2c,
        coalesce(s.shipping_fee, 0) - coalesce(r.shipping_fee, 0) as shipping_fee_charged,
        coalesce(k.marketing, 0) as marketing,
        coalesce(p.commercial_team, 0) as commercial_team,
        coalesce(p.other_payroll, 0) as other_payroll,
        coalesce(a.ltv_month, 0) as ltv_month
    from months m
    left join sales s using (month)
    left join refunds r using (month)
    left join b2b b using (month)
    left join b2b_cogs g using (month)
    left join freight f using (month)
    left join media k using (month)
    left join payroll p using (month)
    left join acquired a using (month)
),
dre as (
    select b.*, shipping_cost - shipping_fee_charged as shipping_net, revenue_b2c + revenue_b2b as revenue, (revenue_b2c + revenue_b2b) * {{ tax_rate('b.month') }} as taxes
    from base b
),
profit as (
    select d.*,
        revenue - taxes as net_revenue,
        revenue - taxes - cogs - shipping_net as gross_profit,
        revenue - taxes - cogs - shipping_net - marketing - commercial_team as contribution_margin,
        revenue - taxes - cogs - shipping_net - marketing - commercial_team - other_payroll as operating_profit,
        cogs + shipping_net + marketing + commercial_team + other_payroll as total_costs,
        -- Each business line on its own (step 3.2): the other areas' payroll belongs to the whole company, so a line
        -- stops at the contribution margin. The commercial team works only for B2B.
        revenue_b2c * (1 - taxes / nullif(revenue, 0)) - cogs_b2c - (shipping_cost_b2c - shipping_fee_charged) - marketing_b2c
            as contribution_margin_b2c,
        revenue_b2b * (1 - taxes / nullif(revenue, 0)) - (cogs - cogs_b2c) - (shipping_cost - shipping_cost_b2c)
            - (marketing - marketing_b2c) - commercial_team as contribution_margin_b2b
    from dre d
)
select
    month, revenue_b2c, revenue_b2b, revenue, taxes, net_revenue, cogs, shipping_cost, shipping_fee_charged, shipping_net, gross_profit, marketing,
    commercial_team, contribution_margin, contribution_margin_b2c, contribution_margin_b2b, other_payroll, operating_profit, ltv_month, total_costs,
    operating_profit / nullif(total_costs, 0) as roi_month
from profit
