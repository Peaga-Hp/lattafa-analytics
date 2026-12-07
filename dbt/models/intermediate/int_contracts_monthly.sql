-- Contract x month of the period, from a date spine: active flag and billed amount.
with months as (
    {{ dbt_utils.date_spine(datepart="month", start_date="cast('2025-12-01' as date)", end_date="cast('2026-12-01' as date)") }}
),
spine as (select cast(date_month as date) as month from months),
invoices as (
    select contract_id, competence_month as month, sum(amount) as billed from {{ ref('stg_billing__invoices') }} group by 1, 2
)
select
    c.contract_id, s.month, c.cnpj, c.lead_source, c.is_legacy,
    (s.month >= c.start_month and s.month < (c.start_month + make_interval(months => c.term_months))::date
        and (c.canceled_on is null or s.month <= c.canceled_on)) as is_active,
    coalesce(i.billed, 0) as billed_amount
from {{ ref('int_deals_contracts') }} c
cross join spine s
left join invoices i on i.contract_id = c.contract_id and i.month = s.month
