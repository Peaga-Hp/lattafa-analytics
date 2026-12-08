-- Board targets against the actuals (step 2.2): month x KPI x business line x channel. Status: green at 100% of the
-- target or more, yellow from 90%, red below. For CAC, lower is better, so the attainment is inverted.
-- Step 2.8 adds the months ahead of the Monthly Revenue (kpi receita_mensal): forecast and quarter-target share of
-- each month, with no actual and no status yet. This is why the model is built after the predictive models run.
with acquisition as (select * from {{ ref('mart_acquisition_monthly') }}),
admin as (select * from {{ ref('mart_admin_monthly') }}),
actuals as (
    select month, 'receita_nova' as kpi, business_line, 'all' as channel, sum(new_revenue) as actual
    from acquisition group by 1, 3
    union all select month, 'receita_nova', 'total', 'all', sum(new_revenue) from acquisition group by 1
    union all select month, 'contratos_novos', 'b2b', 'all', sum(sales_count) from acquisition where business_line = 'b2b' group by 1
    union all select month, 'investimento_midia', business_line, channel, sum(marketing) from acquisition group by 1, 3, 4
    union all select month, 'investimento_midia', business_line, 'all', sum(marketing) from acquisition group by 1, 3
    union all select month, 'roas', business_line, channel, sum(new_revenue) / nullif(sum(marketing), 0)
        from acquisition where business_line = 'b2c' group by 1, 3, 4
    union all select month, 'cac', business_line, 'all', sum(marketing + commercial_team) / nullif(sum(new_count), 0)
        from acquisition group by 1, 3
    -- Step 3.2: the rest of the Sales tab. New KPIs per line and for the company; the monthly ones come from the
    -- administrative DRE, where a line stops at the contribution margin and the company reaches the operating profit.
    union all select month, 'receita_liquida_nova', business_line, 'all', sum(net_revenue) from acquisition group by 1, 3
    union all select month, 'receita_liquida_nova', 'total', 'all', sum(net_revenue) from acquisition group by 1
    union all select month, 'lucro_novo', business_line, 'all', sum(contribution_margin) from acquisition group by 1, 3
    union all select month, 'lucro_novo', 'total', 'all', sum(contribution_margin) from acquisition group by 1
    union all select month, 'roi', business_line, 'all',
        sum(contribution_margin) / nullif(sum(marketing + commercial_team + cogs + shipping_net), 0) from acquisition group by 1, 3
    union all select month, 'roi', 'total', 'all',
        sum(contribution_margin) / nullif(sum(marketing + commercial_team + cogs + shipping_net), 0) from acquisition group by 1
    union all select month, 'receita_mensal', 'b2c', 'all', revenue_b2c from admin
    union all select month, 'receita_mensal', 'b2b', 'all', revenue_b2b from admin
    union all select month, 'receita_mensal', 'total', 'all', revenue from admin
    union all select month, 'lucro_mensal', 'b2c', 'all', contribution_margin_b2c from admin
    union all select month, 'lucro_mensal', 'b2b', 'all', contribution_margin_b2b from admin
    union all select month, 'lucro_mensal', 'total', 'all', operating_profit from admin
),
compared as (
    select
        t.budget_month as month, t.kpi, t.business_line, t.channel,
        a.actual,
        t.target_value as target,
        case when t.kpi = 'cac' then t.target_value / nullif(a.actual, 0)
             else a.actual / nullif(t.target_value, 0) end as attainment
    from {{ ref('stg_finance__budget_monthly') }} t
    left join actuals a
      on a.month = t.budget_month and a.kpi = t.kpi and a.business_line = t.business_line and a.channel = t.channel
)
select
    month, kpi, business_line, channel, actual, target, attainment,
    case when attainment is null then null
         when attainment >= 1 then 'green'
         when attainment >= 0.9 then 'yellow'
         else 'red' end as status,
    null::numeric as forecast
from compared
union all
select month, 'receita_mensal', 'total', 'all', null, target::numeric(14, 2), null, null, p50::numeric(14, 2)
from {{ source('ml', 'forecast_monthly') }}
where component = 'total'
