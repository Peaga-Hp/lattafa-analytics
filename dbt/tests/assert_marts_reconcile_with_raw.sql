-- Base reconciliation: totals of the marts against the raw sources (orders, contracts, B2B billing, media).
with checks as (
    select 'orders' as check_name,
        (select count(*) from {{ ref('fct_orders') }})::numeric as mart,
        (select count(*) from {{ source('raw_shop', 'orders') }} o
          join {{ source('raw_shop', 'customers') }} c using (customer_id)
          where lower(btrim(c.email)) not like '%@teste.com')::numeric as raw
    union all select 'contracts', (select count(*) from {{ ref('fct_contracts') }}), (select count(*) from {{ source('raw_billing', 'contracts') }})
    union all select 'billed_brl', (select sum(billed_amount) from {{ ref('fct_contract_months') }}),
        (select sum({{ parse_brl('amount') }}) from {{ source('raw_billing', 'invoices') }})
    union all select 'meta_spend_original', (select sum(spend_original) from {{ ref('int_marketing_spend_unified') }} where platform = 'meta'),
        (select sum(spend) from {{ source('raw_ads', 'meta_ads_daily') }})
    union all select 'google_spend_original', (select sum(spend_original) from {{ ref('int_marketing_spend_unified') }} where platform = 'google'),
        (select sum({{ from_micros('metrics_cost_micros') }}) from {{ source('raw_ads', 'google_ads_daily') }})
    union all select 'trade_show_brl', (select sum(spend_brl) from {{ ref('fct_marketing_spend') }} where platform = 'trade_show'),
        (select sum(cost_brl) from {{ source('raw_ads', 'trade_show_costs') }})
)
select * from checks where mart is null or abs(mart - raw) > 0.01
