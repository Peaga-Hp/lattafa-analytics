-- B2B funnel per day, origin and campaign (step 3.5): clicks from the ad platforms (Google Search B2B and LinkedIn, the
-- origins with ads), then each lead counted on the day it reached each stage: lead, MQL, SAL (the SQL stage, when the
-- meeting with a closer is scheduled) and won. An origin without a campaign has an empty campaign.
with campaigns as (
    select campaign_key, campaign_name, channel from {{ ref('dim_campaign') }} where business_line = 'b2b'
),
leads as (
    select l.date_day, l.mql_date, l.sql_date, l.won_date, c.channel as origin, coalesce(k.campaign_name, '') as campaign
    from {{ ref('fct_leads') }} l
    join {{ ref('dim_channel') }} c using (channel_key)
    left join campaigns k using (campaign_key)
),
events as (
    select date_day, origin, campaign, 1 as leads, 0 as mqls, 0 as sals, 0 as wins from leads
    union all select mql_date, origin, campaign, 0, 1, 0, 0 from leads where mql_date is not null
    union all select sql_date, origin, campaign, 0, 0, 1, 0 from leads where sql_date is not null
    union all select won_date, origin, campaign, 0, 0, 0, 1 from leads where won_date is not null
),
stages as (
    select date_day, origin, campaign, sum(leads) as leads, sum(mqls) as mqls, sum(sals) as sals, sum(wins) as wins
    from events group by 1, 2, 3
),
ads as (
    select segments_date as date_day, campaign_name, metrics_clicks as clicks from {{ ref('stg_ads__google_ads_daily') }}
    union all
    select date_range_start::date, campaign_name, clicks from {{ ref('stg_ads__linkedin_ads_daily') }}
),
clicks as (
    select a.date_day, k.channel as origin, k.campaign_name as campaign, sum(a.clicks) as clicks
    from ads a join campaigns k using (campaign_name)
    group by 1, 2, 3
)
select
    date_day, origin, campaign,
    coalesce(c.clicks, 0) as clicks,
    coalesce(s.leads, 0) as leads,
    coalesce(s.mqls, 0) as mqls,
    coalesce(s.sals, 0) as sals,
    coalesce(s.wins, 0) as wins
from stages s
full join clicks c using (date_day, origin, campaign)
