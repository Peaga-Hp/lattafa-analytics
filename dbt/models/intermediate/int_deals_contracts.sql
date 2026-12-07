-- CRM deal <-> billing contract by deal_id (K3), with the account by CNPJ (K4). Legacy contracts have no deal.
select
    k.contract_id, k.deal_id, k.cnpj, k.signed_on, k.start_month, k.term_months, k.discount_pct, k.total_value, k.canceled_on,
    a.account_id, a.state as account_state,
    d.lead_id, d.owner_user_id as closer_user_id, d.created_at as deal_created_at, d.closed_at as deal_closed_at,
    l.lead_source, l.owner_user_id as sdr_user_id, l.created_at as lead_created_at,
    (k.deal_id is null) as is_legacy
from {{ ref('stg_billing__contracts') }} k
left join {{ ref('stg_crm__accounts') }} a on a.cnpj = k.cnpj
left join {{ ref('stg_crm__deals') }} d on d.deal_id = k.deal_id
left join {{ ref('stg_crm__leads') }} l on l.lead_id = d.lead_id
