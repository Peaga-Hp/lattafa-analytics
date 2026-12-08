with places as (
    select country_code, state from {{ ref('stg_shop__customers') }}
    union select 'BR', state from {{ ref('stg_crm__leads') }}
    union select 'BR', state from {{ ref('stg_crm__accounts') }}
    union select 'BR', null
)
select distinct
    {{ dbt_utils.generate_surrogate_key(["p.country_code", "coalesce(p.state, '--')"]) }} as geography_key,
    p.country_code,
    p.state,
    u.nome as state_name,
    u.regiao as region
from places p
left join {{ ref('uf_regiao') }} u on u.uf = p.state and p.country_code = 'BR'
