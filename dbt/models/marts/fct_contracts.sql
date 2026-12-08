select
    c.contract_id, c.deal_id,
    c.signed_on as date_day,
    {{ dbt_utils.generate_surrogate_key(["coalesce(c.lead_source, 'nao_informado')"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["'BR'", "coalesce(c.account_state, '--')"]) }} as geography_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(c.account_id, 0)"]) }} as account_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(c.closer_user_id, 0)"]) }} as seller_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(l.utm_campaign, 'sem_campanha')"]) }} as campaign_key,
    c.is_legacy, c.start_month, c.term_months, c.discount_pct, c.total_value, c.canceled_on
from {{ ref('int_deals_contracts') }} c
left join {{ ref('stg_crm__leads') }} l using (lead_id)
