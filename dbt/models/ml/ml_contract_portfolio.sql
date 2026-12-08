-- B2B portfolio still to be billed at the end of the data (step 2.4): contracts not canceled with months left.
with contracts as (
    select c.contract_id, c.is_legacy, c.account_state, c.lead_source, c.signed_on, c.start_month, c.term_months,
        greatest(0, least(c.term_months,
            (extract(year from age(date_trunc('month', date '{{ var("data_end") }}'), c.start_month)) * 12
             + extract(month from age(date_trunc('month', date '{{ var("data_end") }}'), c.start_month)))::int
            + case when c.start_month <= date '{{ var("data_end") }}' then 1 else 0 end)) as months_billed
    from {{ ref('int_deals_contracts') }} c
    where c.canceled_on is null
),
fees as (
    select contract_id, sum(monthly_amount) as monthly_amount, sum(quantity) as boxes
    from {{ ref('stg_billing__contract_items') }} group by 1
)
select
    c.contract_id, c.is_legacy, c.account_state, c.lead_source, c.signed_on, c.start_month, c.term_months,
    f.boxes, f.monthly_amount,
    c.months_billed,
    c.term_months - c.months_billed as months_remaining,
    (c.term_months - c.months_billed) * f.monthly_amount as remaining_value
from contracts c
join fees f using (contract_id)
where c.term_months > c.months_billed
