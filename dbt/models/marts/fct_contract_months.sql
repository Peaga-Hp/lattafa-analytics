select
    m.contract_id, i.line_number,
    m.month as date_day,
    {{ dbt_utils.generate_surrogate_key(["coalesce(c.lead_source, 'nao_informado')"]) }} as channel_key,
    {{ dbt_utils.generate_surrogate_key(["'BR'", "coalesce(c.account_state, '--')"]) }} as geography_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(c.account_id, 0)"]) }} as account_key,
    {{ dbt_utils.generate_surrogate_key(["i.product_id"]) }} as product_key,
    m.is_active, i.quantity,
    case when m.billed_amount > 0 then i.monthly_amount else 0 end as billed_amount
from {{ ref('int_contracts_monthly') }} m
join {{ ref('int_deals_contracts') }} c using (contract_id)
join {{ ref('stg_billing__contract_items') }} i using (contract_id)
where m.is_active
