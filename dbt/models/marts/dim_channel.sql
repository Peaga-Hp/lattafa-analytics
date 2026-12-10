with codes as (
    select channel as code from {{ ref('stg_ads__campaigns') }}
    union select lead_source from {{ ref('stg_crm__leads') }}
    union select channel from {{ ref('stg_finance__budget_monthly') }}
    union select 'pdv_fisico' union select 'nao_informado' union select 'all'
)
select
    {{ dbt_utils.generate_surrogate_key(["code"]) }} as channel_key,
    code as channel,
    code in (select channel from {{ ref('stg_ads__campaigns') }}) as is_paid
from codes where code is not null
