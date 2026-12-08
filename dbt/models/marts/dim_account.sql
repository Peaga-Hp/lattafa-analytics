select {{ dbt_utils.generate_surrogate_key(["account_id"]) }} as account_key, account_id, cnpj, account_type, state,
    (created_at at time zone 'America/Sao_Paulo')::date as created_date
from {{ ref('stg_crm__accounts') }}
union all
select {{ dbt_utils.generate_surrogate_key(["0"]) }}, 0, null, 'sem_conta', null, null
