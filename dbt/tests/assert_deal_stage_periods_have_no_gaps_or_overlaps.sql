-- Step 2.1 done rule: the periods of each deal neither overlap nor leave holes. A hole shows up as a change whose
-- from_stage is not the previous stage, or as a history that does not start at the deal creation or end at its state.
with periods as (
    select *, lag(stage) over (partition by deal_id order by stage_order) as previous_stage,
        lag(valid_to) over (partition by deal_id order by stage_order) as previous_valid_to
    from {{ ref('int_deal_stage_periods') }}
),
deals as (select deal_id, created_at, stage, closed_at from {{ ref('stg_crm__deals') }})
select p.deal_id, 'broken chain, overlap or empty period' as problem
from periods p
where p.from_stage is distinct from p.previous_stage
   or (p.stage_order > 1 and p.valid_from is distinct from p.previous_valid_to)
   or (p.valid_to is not null and p.valid_to <= p.valid_from)
union all
select d.deal_id, 'history does not start at the deal creation'
from deals d
left join periods p on p.deal_id = d.deal_id and p.stage_order = 1
where p.valid_from is distinct from d.created_at
union all
select d.deal_id, 'current period differs from the deal'
from deals d
left join periods p on p.deal_id = d.deal_id and p.is_current
where p.stage is distinct from d.stage or (d.closed_at is not null and p.valid_from is distinct from d.closed_at)
