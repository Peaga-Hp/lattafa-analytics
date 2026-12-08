-- Reconciliations of step 2.2. Each row returned is a pair of totals that should be equal and is not.
with acq as (select * from {{ ref('mart_acquisition_monthly') }}),
adm as (select * from {{ ref('mart_admin_monthly') }}),
checks as (
    select 'new revenue = b2c sales + b2b contracts' as check_name,
        (select sum(new_revenue) from acq) as left_side,
        (select sum(net_revenue_brl) from {{ ref('fct_orders') }} where status = 'paid')
        + (select sum(total_value) from {{ ref('fct_contracts') }} where not is_legacy) as right_side
    union all select 'b2b new revenue = revenue step of the funnel',
        (select sum(new_revenue) from acq where business_line = 'b2b'),
        (select sum(deal_value) from {{ ref('mart_funnel_monthly') }} where stage = 'won')
    union all select 'b2b monthly revenue = invoices of ' || m.month, m.revenue_b2b,
        (select coalesce(sum(amount), 0) from {{ ref('stg_billing__invoices') }} v where v.competence_month = m.month)
        from adm m
    union all select 'b2c of the year is the same in both views',
        (select sum(revenue_b2c) from adm), (select sum(new_revenue) from acq where business_line = 'b2c')
    union all select 'contribution margin = gross profit - marketing - commercial',
        (select sum(contribution_margin) from adm), (select sum(gross_profit - marketing - commercial_team) from adm)
    union all select 'media of acquisition = every platform', (select sum(marketing) from acq),
        (select sum(spend_brl) from {{ ref('fct_marketing_spend') }})
    union all select 'media of admin = every platform', (select sum(marketing) from adm),
        (select sum(spend_brl) from {{ ref('fct_marketing_spend') }})
    union all select 'shipping of admin = carrier invoices', (select sum(shipping_cost) from adm),
        (select sum(freight_cost_brl) from {{ ref('stg_logistics__freight_charges') }})
    union all select 'shipping fee of the year is the same in both views',
        (select sum(shipping_fee_charged) from adm), (select sum(shipping_fee_charged) from acq)
    union all select 'transport line = carrier cost - fee charged',
        (select sum(shipping_net) from adm), (select sum(shipping_cost - shipping_fee_charged) from adm)
    union all select 'payroll of admin = payroll', (select sum(commercial_team + other_payroll) from adm),
        (select sum(total_cost) from {{ ref('fct_payroll') }})
    union all select 'commercial team of acquisition = payroll of the months with new contracts',
        (select sum(commercial_team) from acq),
        (select sum(total_cost) from {{ ref('fct_payroll') }} where area = 'commercial'
            and date_day in (select month from acq where business_line = 'b2b' and new_count > 0))
    union all select 'every new contract has a won deal',
        (select count(*) from {{ ref('fct_contracts') }} where not is_legacy),
        (select count(*) from {{ ref('fct_leads') }} where won_date is not null)
)
select * from checks
where left_side is null or right_side is null or abs(left_side - right_side) > 0.1
