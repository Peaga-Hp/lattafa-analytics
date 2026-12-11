-- Each cost category of mart_admin_costs_monthly adds up to its line of the administrative DRE (mart_admin_monthly).
with costs as (
    select month, category, sum(amount) as amount from {{ ref('mart_admin_costs_monthly') }} group by 1, 2
),
dre as (
    select month, x.category, x.amount
    from {{ ref('mart_admin_monthly') }} a
    cross join lateral (values ('impostos', a.taxes), ('cmv', a.cogs), ('frete', a.shipping_net), ('marketing', a.marketing),
        ('folha', a.commercial_team + a.other_payroll)) x(category, amount)
)
select d.month, d.category, d.amount as dre, c.amount as costs
from dre d left join costs c using (month, category)
where abs(coalesce(c.amount, 0) - d.amount) > 1
