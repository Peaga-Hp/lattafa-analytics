select
    a.activity_id, a.lead_id, a.deal_id,
    (a.occurred_at at time zone 'America/Sao_Paulo')::date as date_day,
    {{ dbt_utils.generate_surrogate_key(["l.lead_source"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(d.account_id, 0)"]) }} as account_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(a.user_id, 0)"]) }} as seller_key,
    a.activity_type, a.outcome, a.occurred_at
from {{ ref('stg_crm__activities') }} a
join {{ ref('stg_crm__leads') }} l using (lead_id)
left join {{ ref('stg_crm__deals') }} d on d.deal_id = a.deal_id
