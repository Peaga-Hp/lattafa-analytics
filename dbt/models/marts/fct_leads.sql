select
    l.lead_id,
    (l.created_at at time zone 'America/Sao_Paulo')::date as date_day,
    {{ dbt_utils.generate_surrogate_key(["l.lead_source"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["'BR'", "coalesce(l.state, '--')"]) }} as geography_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(d.account_id, 0)"]) }} as account_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(l.owner_user_id, 0)"]) }} as seller_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(l.utm_campaign, 'sem_campanha')"]) }} as campaign_key,
    l.status, l.company_type, l.store_count,
    (l.mql_at at time zone 'America/Sao_Paulo')::date as mql_date,
    (l.sql_at at time zone 'America/Sao_Paulo')::date as sql_date,
    (l.converted_at at time zone 'America/Sao_Paulo')::date as converted_date,
    (l.disqualified_at at time zone 'America/Sao_Paulo')::date as disqualified_date,
    d.deal_id,
    (p.opportunity_at at time zone 'America/Sao_Paulo')::date as opportunity_date,
    (p.proposal_at at time zone 'America/Sao_Paulo')::date as proposal_date,
    (p.negotiation_at at time zone 'America/Sao_Paulo')::date as negotiation_date,
    (p.won_at at time zone 'America/Sao_Paulo')::date as won_date,
    (p.lost_at at time zone 'America/Sao_Paulo')::date as lost_date,
    p.deal_total_value
from {{ ref('stg_crm__leads') }} l
left join (select distinct on (lead_id) lead_id, deal_id, account_id from {{ ref('stg_crm__deals') }} order by lead_id, deal_id) d using (lead_id)
left join (select deal_id, max(deal_total_value) as deal_total_value,
        min(valid_from) filter (where stage = 'opportunity') as opportunity_at,
        min(valid_from) filter (where stage = 'proposal') as proposal_at,
        min(valid_from) filter (where stage = 'negotiation') as negotiation_at,
        min(valid_from) filter (where stage = 'won') as won_at,
        min(valid_from) filter (where stage = 'lost') as lost_at
    from {{ ref('int_deal_stage_periods') }} group by 1) p on p.deal_id = d.deal_id
