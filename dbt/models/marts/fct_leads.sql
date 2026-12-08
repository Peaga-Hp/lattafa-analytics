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
    (l.disqualified_at at time zone 'America/Sao_Paulo')::date as disqualified_date
from {{ ref('stg_crm__leads') }} l
left join (select distinct on (lead_id) lead_id, account_id from {{ ref('stg_crm__deals') }} order by lead_id, deal_id) d using (lead_id)
