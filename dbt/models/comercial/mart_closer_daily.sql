-- Each closer per day (step 3.5): deals received (a deal opens after the SAL meeting) and the new contracts signed,
-- with their value over the whole term (LTV), their monthly value and their term, for the closer's commercial
-- conversion (contracts over deals) and the averages of the closer's sheet.
with deals as (
    select owner_user_id as user_id, (created_at at time zone 'America/Sao_Paulo')::date as date_day, count(*) as deals
    from {{ ref('stg_crm__deals') }} group by 1, 2
),
won as (
    select closer_user_id as user_id, signed_on as date_day, count(*) as contracts, sum(total_value) as ltv,
        sum(total_value / nullif(term_months, 0)) as monthly_value, sum(term_months) as term_months
    from {{ ref('int_deals_contracts') }}
    where not is_legacy
    group by 1, 2
)
select
    user_id, date_day,
    coalesce(d.deals, 0) as deals,
    coalesce(w.contracts, 0) as contracts,
    coalesce(w.ltv, 0) as ltv,
    coalesce(w.monthly_value, 0) as monthly_value,
    coalesce(w.term_months, 0) as term_months
from deals d
full join won w using (user_id, date_day)
