select {{ dbt_utils.generate_surrogate_key(["coalesce(user_id, 0)"]) }} as seller_key, user_id, employee_id, full_name, role, hired_on, terminated_on
from {{ ref('stg_crm__users') }}
union all
select {{ dbt_utils.generate_surrogate_key(["0"]) }}, 0, null, 'sem_vendedor', null, null, null
