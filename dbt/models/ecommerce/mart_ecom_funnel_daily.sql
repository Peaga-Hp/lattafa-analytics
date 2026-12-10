-- Online funnel of the paid media, day x channel (step 3.4): impressions and clicks from the ad platforms, sessions,
-- add to cart and begin checkout from the site (GA4), placed and approved orders from the shop. Only the B2C channels
-- with an ad platform (Google, Meta, TikTok), the ones that have every step.
with campaigns as (
    select campaign_name, channel from {{ ref('dim_campaign') }} where business_line = 'b2c'
),
ads as (
    select date_start as date_day, campaign_name, impressions, clicks from {{ ref('stg_ads__meta_ads_daily') }}
    union all
    select segments_date, campaign_name, metrics_impressions, metrics_clicks from {{ ref('stg_ads__google_ads_daily') }}
    union all
    select stat_time_day::date, campaign_name, impressions, clicks from {{ ref('stg_ads__tiktok_ads_daily') }}
),
ads_by_channel as (
    select a.date_day, c.channel, sum(a.impressions) as impressions, sum(a.clicks) as clicks
    from ads a join campaigns c using (campaign_name)
    group by 1, 2
),
web as (
    select w.event_date as date_day, c.channel,
        sum(w.sessions) as sessions, sum(w.add_to_cart) as add_to_cart, sum(w.begin_checkout) as begin_checkout
    from {{ ref('stg_web__ga4_daily') }} w join campaigns c on c.campaign_name = w.utm_campaign
    group by 1, 2
),
orders as (
    select o.date_day, c.channel,
        count(*) as orders_placed,
        count(*) filter (where o.status in ('paid', 'refunded')) as orders_paid
    from {{ ref('fct_orders') }} o
    join {{ ref('dim_channel') }} c using (channel_key)
    where c.channel in (select channel from ads_by_channel)
    group by 1, 2
)
select
    date_day, channel,
    coalesce(a.impressions, 0) as impressions,
    coalesce(a.clicks, 0) as clicks,
    coalesce(w.sessions, 0) as sessions,
    coalesce(w.add_to_cart, 0) as add_to_cart,
    coalesce(w.begin_checkout, 0) as begin_checkout,
    coalesce(o.orders_placed, 0) as orders_placed,
    coalesce(o.orders_paid, 0) as orders_paid
from ads_by_channel a
full join web w using (date_day, channel)
full join orders o using (date_day, channel)
