-- No lead feature may use anything after the score moment: the latest event used is not later than it, and the
-- activity count equals an independent recount of the touches up to that moment.
with recount as (
    select f.lead_id, count(a.activity_id) as activities
    from {{ ref('ml_lead_features') }} f
    left join {{ ref('stg_crm__activities') }} a on a.lead_id = f.lead_id and a.occurred_at <= f.scored_at
    group by 1
)
select f.lead_id
from {{ ref('ml_lead_features') }} f
join recount r using (lead_id)
where f.last_activity_used_at > f.scored_at
   or f.activities <> r.activities
   or f.first_response_hours > f.hours_to_mql
