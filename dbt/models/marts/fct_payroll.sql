select
    area,
    payroll_month as date_day,
    count(*) as people,
    sum(base_salary) as base_salary,
    sum(commission) as commission,
    sum(employer_charges) as employer_charges,
    sum(base_salary + commission + employer_charges) as total_cost
from {{ ref('stg_finance__payroll_monthly') }}
group by 1, 2
