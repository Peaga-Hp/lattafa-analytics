-- Month x business line x channel: marketing spend, the commercial team (B2B, spread by share of new contracts) and the
-- customers or contracts won. CAC = (marketing + commercial) / new. B2C 'pdv_fisico' = counter sales at a physical store (orders with no paid campaign).
with spend as (
    select date_trunc('month', spend_date)::date as month, business_line, channel, sum(spend_brl) as marketing_brl
    from {{ ref('int_marketing_spend_unified') }} group by 1, 2, 3
),
first_orders as (
    select distinct on (o.customer_id) o.customer_id, o.order_date, coalesce(o.campaign_channel, 'pdv_fisico') as channel
    from {{ ref('int_orders_enriched') }} o
    join {{ ref('stg_shop__customers') }} c using (customer_id)
    where o.status in ('paid', 'refunded') and c.created_at >= '2025-12-01'   -- new customers: signed up in the period
    order by o.customer_id, o.created_at
),
new_customers as (
    select date_trunc('month', order_date)::date as month, 'b2c' as business_line, channel, count(*) as new_count
    from first_orders group by 1, 2, 3
),
new_contracts as (
    select date_trunc('month', signed_on)::date as month, 'b2b' as business_line, lead_source as channel, count(*) as new_count
    from {{ ref('int_deals_contracts') }} where not is_legacy group by 1, 2, 3
),
news as (select * from new_customers union all select * from new_contracts),
commercial as (
    select payroll_month as month, sum(base_salary + commission + employer_charges) as commercial_brl
    from {{ ref('stg_finance__payroll_monthly') }} where area = 'commercial' group by 1
),
keys as (select month, business_line, channel from spend union select month, business_line, channel from news),
joined as (
    select k.month, k.business_line, k.channel, coalesce(s.marketing_brl, 0) as marketing_brl, coalesce(n.new_count, 0) as new_count
    from keys k
    left join spend s using (month, business_line, channel)
    left join news n using (month, business_line, channel)
)
select
    j.month, j.business_line, j.channel, j.marketing_brl, j.new_count,
    case when j.business_line = 'b2b' and sum(j.new_count) over (partition by j.month, j.business_line) > 0
         then round(m.commercial_brl * j.new_count / sum(j.new_count) over (partition by j.month, j.business_line), 2)
         else 0 end as commercial_brl
from joined j
left join commercial m on m.month = j.month
