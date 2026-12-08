-- Row counts and totals of the facts equal those of their sources: no join may drop or multiply rows. Returns the gaps.
with checks as (
    select 'orders' as check_name,
        (select count(*) from {{ ref('fct_orders') }})::numeric as mart, (select count(*) from {{ ref('stg_shop__orders') }})::numeric as source
    union all select 'order_items', (select count(*) from {{ ref('fct_order_items') }}), (select count(*) from {{ ref('stg_shop__order_items') }})
    union all select 'payments', (select count(*) from {{ ref('fct_payments') }}), (select count(*) from {{ ref('stg_shop__payments') }})
    union all select 'refunds', (select count(*) from {{ ref('fct_refunds') }}), (select count(*) from {{ ref('stg_shop__refunds') }})
    union all select 'refunded_amount', (select sum(amount) from {{ ref('fct_refunds') }}), (select sum(amount) from {{ ref('stg_shop__refunds') }})
    union all select 'reversed_revenue', (select sum(net_revenue_reversed_brl) from {{ ref('fct_refunds') }}),
        (select sum(net_revenue_brl) from {{ ref('fct_orders') }} where status = 'refunded')
    union all select 'leads', (select count(*) from {{ ref('fct_leads') }}), (select count(*) from {{ ref('stg_crm__leads') }})
    union all select 'lead_deals', (select count(deal_id) from {{ ref('fct_leads') }}), (select count(*) from {{ ref('stg_crm__deals') }})
    union all select 'won_value', (select sum(deal_total_value) from {{ ref('fct_leads') }} where won_date is not null),
        (select sum(total_value) from {{ ref('fct_contracts') }} where not is_legacy)
    union all select 'stage_changes', (select count(*) from {{ ref('fct_deal_stage_changes') }}), (select count(*) from {{ ref('stg_crm__deal_stage_changes') }})
    union all select 'activities', (select count(*) from {{ ref('fct_activities') }}), (select count(*) from {{ ref('stg_crm__activities') }})
    union all select 'contracts', (select count(*) from {{ ref('fct_contracts') }}), (select count(*) from {{ ref('stg_billing__contracts') }})
    union all select 'billed', (select sum(billed_amount) from {{ ref('fct_contract_months') }}), (select sum(amount) from {{ ref('stg_billing__invoices') }})
    union all select 'spend_brl', (select sum(spend_brl) from {{ ref('fct_marketing_spend') }}), (select sum(spend_brl) from {{ ref('int_marketing_spend_unified') }})
    union all select 'payroll', (select sum(total_cost) from {{ ref('fct_payroll') }}),
        (select sum(base_salary + commission + employer_charges) from {{ ref('stg_finance__payroll_monthly') }})
    union all select 'budget_rows', (select count(*) from {{ ref('fct_budget') }}),
        (select count(*) from {{ ref('stg_finance__budget_monthly') }}) + (select count(*) from {{ ref('stg_crm__sales_targets') }})
)
select * from checks where mart is distinct from source and abs(coalesce(mart, 0) - coalesce(source, 0)) > 0.01 or mart is null
