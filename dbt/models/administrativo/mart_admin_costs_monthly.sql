-- Every cost of the administrative DRE by month, category and component (step 3.6), for the drill-down of the
-- Administrativo tab. Category: impostos, cmv, frete, marketing, folha. Component: the tax (the single rate of the
-- aliquotas seed split by the impostos_composicao seed, an assumption: the generator has one rate), the product line,
-- the freight segment, the media channel or the company area. area and kind say who owns the cost and what it is, for
-- the "despesas por área" chart (null for taxes and product cost, which are no area's expense). Each category adds up
-- to its line of mart_admin_monthly (tests/assert_admin_costs_reconcile.sql).
with admin as (select * from {{ ref('mart_admin_monthly') }}),
taxes as (
    select a.month, 'impostos' as category, t.tributo as component, null::text as area, 'imposto' as kind,
        a.taxes * t.participacao as amount
    from admin a cross join {{ ref('impostos_composicao') }} t
),
b2c_items as (     -- product cost of the e-commerce and store sales, by product category, in the month of the sale
    select date_trunc('month', o.order_date)::date as month, p.category, o.order_id, o.total_amount,
        sum(i.quantity * c.unit_cost_brl) as cogs
    from {{ ref('stg_shop__order_items') }} i
    join {{ ref('int_orders_enriched') }} o using (order_id)
    join {{ ref('stg_shop__products') }} p using (product_id)
    join {{ ref('stg_finance__product_costs') }} c on c.product_code = p.sku and c.cost_month = date_trunc('month', o.order_date)::date
    where o.status in ('paid', 'refunded')
    group by 1, 2, 3, 4
),
b2c_cogs as (
    select month, category, sum(cogs) as amount from b2c_items group by 1, 2
),
b2c_refunds as (   -- refunds give the product cost back in the month of the refund, in proportion to the amount
    select date_trunc('month', r.date_day)::date as month, b.category, sum(b.cogs * r.amount / b.total_amount) as amount
    from {{ ref('fct_refunds') }} r join b2c_items b using (order_id)
    group by 1, 2
),
cogs as (
    select coalesce(s.month, r.month) as month, 'cmv' as category, 'b2c_' || coalesce(s.category, r.category) as component,
        null::text as area, 'produto' as kind, coalesce(s.amount, 0) - coalesce(r.amount, 0) as amount
    from b2c_cogs s full join b2c_refunds r using (month, category)
    union all
    select v.competence_month, 'cmv', 'b2b_' || lower(p.product_name), null, 'produto', sum(i.quantity * c.unit_cost_brl)
    from {{ ref('stg_billing__invoices') }} v
    join {{ ref('stg_billing__contract_items') }} i using (contract_id)
    join {{ ref('stg_billing__b2b_products') }} p using (product_id)
    join {{ ref('stg_finance__product_costs') }} c on c.product_code = p.product_code and c.cost_month = v.competence_month
    group by 1, 3
),
freight_gross as (
    select date_trunc('month', shipped_on)::date as month,
        coalesce(sum(freight_cost_brl) filter (where order_id is not null and destination_country = 'BR'), 0) as b2c_br,
        coalesce(sum(freight_cost_brl) filter (where order_id is not null and destination_country <> 'BR'), 0) as b2c_intl,
        coalesce(sum(freight_cost_brl) filter (where order_id is null), 0) as b2b
    from {{ ref('stg_logistics__freight_charges') }} group by 1
),
freight as (       -- net of the fee charged to the customer, which only B2C pays: split by the gross cost of each
    select f.month, 'frete' as category, x.component, 'operations' as area, 'frete' as kind, x.amount
    from freight_gross f join admin a using (month)
    cross join lateral (values
        ('b2c_nacional', f.b2c_br - a.shipping_fee_charged * f.b2c_br / nullif(f.b2c_br + f.b2c_intl, 0)),
        ('b2c_internacional', f.b2c_intl - a.shipping_fee_charged * f.b2c_intl / nullif(f.b2c_br + f.b2c_intl, 0)),
        ('b2b', f.b2b)) x(component, amount)
),
media as (
    select date_trunc('month', spend_date)::date as month, 'marketing' as category, channel as component,
        case when business_line = 'b2b' then 'commercial' else 'marketing' end as area,
        case when channel = 'trade_shows' then 'feiras' else 'midia' end as kind, sum(spend_brl) as amount
    from {{ ref('int_marketing_spend_unified') }}
    group by 1, 3, 4, 5
),
payroll as (
    select p.payroll_month as month, 'folha' as category, p.area as component, p.area, x.kind, sum(x.amount) as amount
    from {{ ref('stg_finance__payroll_monthly') }} p
    cross join lateral (values ('salario', p.base_salary), ('comissao', p.commission), ('encargos', p.employer_charges)) x(kind, amount)
    group by 1, 3, 4, 5
)
select month, category, component, area, kind, round(amount::numeric, 2) as amount
from (
    select * from taxes
    union all select * from cogs
    union all select * from freight
    union all select * from media
    union all select * from payroll
) u
where month between '2025-12-01' and '2026-11-01' and amount <> 0
