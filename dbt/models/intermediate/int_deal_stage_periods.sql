-- SCD type 2 of the deals (step 2.1): one row per stage period, from the CRM change log, as [valid_from, valid_to).
-- The log records stage changes only, so the closer and the proposed value are the deal's own and do not vary by period.
-- dbt snapshot does not fit: it records changes between runs, and the load happens once.
with changes as (
    select
        change_id,
        deal_id,
        from_stage,
        to_stage as stage,
        changed_at as valid_from,
        lead(changed_at) over deal_history as valid_to,
        row_number() over deal_history as stage_order
    from {{ ref('stg_crm__deal_stage_changes') }}
    window deal_history as (partition by deal_id order by changed_at, change_id)
)
select
    c.deal_id,
    c.stage_order,
    c.change_id,
    c.from_stage,
    c.stage,
    c.valid_from,
    c.valid_to,
    c.valid_to is null as is_current,
    c.stage in ('won', 'lost') as is_closed,
    round((extract(epoch from c.valid_to - c.valid_from) / 86400)::numeric, 2) as days_in_stage,
    d.lead_id,
    d.owner_user_id as closer_user_id,
    d.monthly_amount,
    d.term_months,
    round(d.monthly_amount * d.term_months, 2) as deal_total_value
from changes c
join {{ ref('stg_crm__deals') }} d using (deal_id)
