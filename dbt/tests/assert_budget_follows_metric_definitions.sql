-- The board sets targets within 15% of what the plan delivers (generator config budget_target_noise). Measured with the
-- metric dictionary, the B2C New Revenue and the B2C CAC must stay inside that range every month and, because the noise
-- averages out, within 6% over the year. A wider gap means target and metric are defined differently.
with revenue as (
    select date_trunc('month', date_day)::date as month, 'receita_nova' as kpi, sum(net_revenue_brl) as realized
    from {{ ref('fct_orders') }} where status = 'paid' group by 1
),
cac as (
    select month, 'cac' as kpi, sum(marketing_brl) / nullif(sum(new_count), 0) as realized
    from {{ ref('int_acquisition_costs') }} where business_line = 'b2c' group by 1
),
realized as (select * from revenue union all select * from cac),
targets as (
    select date_day as month, kpi, target_value from {{ ref('fct_budget') }}
    where business_line = 'b2c' and kpi in ('receita_nova', 'cac')
),
compared as (
    select t.month, t.kpi, r.realized, t.target_value
    from targets t
    left join realized r using (month, kpi)
)
select month, kpi, realized, target_value
from compared
where realized is null or realized / target_value not between 0.86 and 1.19
union all
select null, kpi, sum(realized), sum(target_value)
from compared
group by kpi
having sum(realized) / sum(target_value) not between 0.94 and 1.06
