select
    user_id,
    employee_id,
    {{ clean_name('full_name') }} as full_name,
    role,
    hired_on,
    terminated_on
from {{ source('raw_crm', 'users') }}
