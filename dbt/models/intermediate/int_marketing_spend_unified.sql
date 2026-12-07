-- Every platform in one grain: day x campaign, in BRL. Foreign currency uses the sell rate (K7).
with raw_spend as (
    select date_start as spend_date, campaign_name, 'meta' as platform, account_currency as currency, spend as amount
      from {{ ref('stg_ads__meta_ads_daily') }}
    union all select segments_date, campaign_name, 'google', customer_currency_code, cost
      from {{ ref('stg_ads__google_ads_daily') }}
    union all select stat_time_day, campaign_name, 'tiktok', 'BRL', spend from {{ ref('stg_ads__tiktok_ads_daily') }}
    union all select date_range_start, campaign_name, 'linkedin', 'USD', cost_in_usd from {{ ref('stg_ads__linkedin_ads_daily') }}
    union all select paid_on, campaign_name, 'influencer', 'BRL', amount_brl from {{ ref('stg_ads__influencer_payments') }}
    union all select sale_date, campaign_name, 'affiliate', 'BRL', commission_brl
      from {{ ref('stg_ads__affiliate_commissions') }} where status = 'approved'
    union all select event_date, campaign_name, 'trade_show', 'BRL', cost_brl from {{ ref('stg_ads__trade_show_costs') }}
)
select
    r.spend_date, r.campaign_name, c.channel, c.business_line, r.platform, r.currency, r.amount as spend_original,
    round(r.amount * coalesce(fx.sell_rate, 1), 2) as spend_brl
from raw_spend r
left join {{ ref('stg_ads__campaigns') }} c using (campaign_name)
left join {{ ref('int_fx_rates') }} fx on fx.currency = r.currency and fx.day = r.spend_date
