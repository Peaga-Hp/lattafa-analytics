-- Acquisition DRE (step 2.2): month x business line x channel, counted on the date of the sale. B2B enters with the
-- whole contract, revenue and costs. Ratios are per row; to aggregate, add the amounts and divide again. The shipping
-- fee charged to the customer is deducted from the carrier cost (shipping_net).
with b2c as (
    select
        date_trunc('month', o.order_date)::date as month,
        'b2c' as business_line,
        coalesce(o.campaign_channel, 'pdv_fisico') as channel,
        count(*) filter (where o.status = 'paid') as sales_count,
        coalesce(sum(o.net_revenue_brl) filter (where o.status = 'paid'), 0) as new_revenue,
        coalesce(sum(c.cogs_brl) filter (where o.status = 'paid'), 0) as cogs,          -- refunded goods come back
        coalesce(sum(o.freight_cost_brl), 0) as shipping_cost,                          -- the trip was paid anyway
        coalesce(sum(round(o.shipping_fee * o.fx_rate_buy, 2)) filter (where o.status = 'paid'), 0) as shipping_fee_charged
    from {{ ref('int_orders_enriched') }} o
    left join {{ ref('int_order_costs') }} c using (order_id)
    where o.status in ('paid', 'refunded')
    group by 1, 2, 3
),
b2b as (
    select
        date_trunc('month', k.signed_on)::date as month,
        'b2b' as business_line,
        coalesce(k.lead_source, 'nao_informado') as channel,
        count(*) as sales_count,
        sum(k.total_value) as new_revenue,
        sum(c.cogs_brl) as cogs,
        sum(c.shipping_cost_brl) as shipping_cost,
        0 as shipping_fee_charged
    from {{ ref('int_deals_contracts') }} k
    join {{ ref('int_contract_costs') }} c using (contract_id)
    where not k.is_legacy
    group by 1, 2, 3
),
sales as (select * from b2c union all select * from b2b),
costs as (
    select month, business_line, coalesce(channel, 'nao_informado') as channel,
        sum(marketing_brl) as marketing, sum(commercial_brl) as commercial_team, sum(new_count) as new_count
    from {{ ref('int_acquisition_costs') }}
    group by 1, 2, 3
),
joined as (
    select
        month, business_line, channel,
        coalesce(s.sales_count, 0) as sales_count,
        coalesce(c.new_count, 0) as new_count,
        coalesce(s.new_revenue, 0) as new_revenue,
        coalesce(s.cogs, 0) as cogs,
        coalesce(s.shipping_cost, 0) as shipping_cost,
        coalesce(s.shipping_fee_charged, 0) as shipping_fee_charged,
        coalesce(c.marketing, 0) as marketing,
        coalesce(c.commercial_team, 0) as commercial_team
    from sales s
    full join costs c using (month, business_line, channel)
),
dre as (
    select j.*, j.shipping_cost - j.shipping_fee_charged as shipping_net,
        j.new_revenue * {{ tax_rate('j.month') }} as taxes
    from joined j
),
profit as (
    select d.*,
        new_revenue - taxes as net_revenue,
        new_revenue - taxes - cogs - shipping_net as gross_profit,
        new_revenue - taxes - cogs - shipping_net - marketing - commercial_team as contribution_margin
    from dre d
)
select
    month, business_line, channel, sales_count, new_count,
    new_revenue, taxes, net_revenue, cogs, shipping_cost, shipping_net, gross_profit, marketing, commercial_team, contribution_margin,
    shipping_fee_charged,
    case when business_line = 'b2c' then new_revenue / nullif(marketing, 0) end as roas,
    (marketing + commercial_team) / nullif(new_count, 0) as cac,
    contribution_margin / nullif(marketing + commercial_team + cogs + shipping_net, 0) as roi
from profit
