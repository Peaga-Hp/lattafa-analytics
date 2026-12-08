-- B2B funnel (step 2.2): month x stage x lead source, counting each lead in the month it reached the stage. The value
-- of the won stage is the Revenue step of the funnel, equal to the B2B New Revenue.
with leads as (
    select l.*, c.channel as origin
    from {{ ref('fct_leads') }} l
    join {{ ref('dim_channel') }} c using (channel_key)
),
events as (
    select 1 as stage_order, 'lead' as stage, date_day as reached_on, origin, null::numeric as value from leads
    union all select 2, 'mql', mql_date, origin, null from leads
    union all select 3, 'sql', sql_date, origin, null from leads
    union all select 4, 'opportunity', opportunity_date, origin, deal_total_value from leads
    union all select 5, 'proposal', proposal_date, origin, deal_total_value from leads
    union all select 6, 'negotiation', negotiation_date, origin, deal_total_value from leads
    union all select 7, 'won', won_date, origin, deal_total_value from leads
    union all select 8, 'lost', lost_date, origin, deal_total_value from leads
)
select
    date_trunc('month', reached_on)::date as month,
    stage_order,
    stage,
    origin,
    count(*) as lead_count,
    sum(value) as deal_value
from events
where reached_on is not null
group by 1, 2, 3, 4
