-- The daily series adds up to the B2C revenue of the management DRE, and the months already billed of each open
-- contract equal its invoices.
with daily as (
    select month_start as month, sum(revenue) as revenue from {{ ref('ml_b2c_daily') }} group by 1
),
invoices as (
    select contract_id, count(distinct competence_month) as invoices from {{ ref('stg_billing__invoices') }} group by 1
)
select 'b2c_month' as problem, m.month::text as item
from {{ ref('mart_admin_monthly') }} m
left join daily d using (month)
where abs(m.revenue_b2c - coalesce(d.revenue, 0)) > 0.01
union all
select 'billed_months', p.contract_id::text
from {{ ref('ml_contract_portfolio') }} p
left join invoices i using (contract_id)
where p.months_billed <> coalesce(i.invoices, 0)
