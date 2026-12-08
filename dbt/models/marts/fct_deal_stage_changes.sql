select
    s.change_id, s.deal_id,
    (s.changed_at at time zone 'America/Sao_Paulo')::date as date_day,
    {{ dbt_utils.generate_surrogate_key(["l.lead_source"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(d.account_id, 0)"]) }} as account_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(d.owner_user_id, 0)"]) }} as seller_key,
    s.from_stage, s.to_stage, s.changed_at
from {{ ref('stg_crm__deal_stage_changes') }} s
join {{ ref('stg_crm__deals') }} d using (deal_id)
join {{ ref('stg_crm__leads') }} l using (lead_id)
